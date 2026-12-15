"""Shared retry / exponential-backoff utilities for external API calls.

Handles:
- HTTP 429 (rate limited) and 403 (forbidden, often rate-limit adjacent)
- Transient network errors (httpx.ConnectTimeout, ReadTimeout, etc.)
- Respects GitHub's ``X-RateLimit-Reset`` header when available.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Set, Tuple, Type

import httpx

logger = logging.getLogger("magic_retry")


@dataclass
class RetryConfig:
    max_retries: int = 4
    base_delay: float = 1.0          # seconds
    max_delay: float = 60.0          # seconds cap
    backoff_factor: float = 2.0
    jitter: bool = True              # add ±25% jitter to avoid thundering herd
    # HTTP status codes that should trigger a retry
    retryable_statuses: Set[int] = field(default_factory=lambda: {429, 500, 502, 503, 504})
    # 403 is included only when we suspect rate limiting (checked inside caller)
    retryable_exceptions: Tuple[Type[Exception], ...] = field(
        default_factory=lambda: (
            httpx.ConnectTimeout,
            httpx.ReadTimeout,
            httpx.WriteTimeout,
            httpx.ConnectError,
            httpx.ReadError,
            httpx.WriteError,
            httpx.RemoteProtocolError,
        )
    )


def _sleep_with_jitter(delay: float, config: RetryConfig) -> None:
    if config.jitter:
        delay = delay * random.uniform(0.75, 1.25)
    time.sleep(min(delay, config.max_delay))


async def _async_sleep_with_jitter(delay: float, config: RetryConfig) -> None:
    if config.jitter:
        delay = delay * random.uniform(0.75, 1.25)
    await asyncio.sleep(min(delay, config.max_delay))


def _extract_reset_seconds(headers: httpx.Headers) -> Optional[float]:
    """Best-effort extraction of seconds until rate-limit reset from GitHub headers."""
    reset_header = headers.get("X-RateLimit-Reset") or headers.get("Retry-After")
    if not reset_header:
        return None
    try:
        reset_ts = float(reset_header)
        now = time.time()
        return max(0.0, reset_ts - now)
    except (ValueError, TypeError):
        return None


def _should_retry_on_status(status: int, config: RetryConfig) -> bool:
    return status in config.retryable_statuses


def _should_retry_on_exception(exc: Exception, config: RetryConfig) -> bool:
    return isinstance(exc, config.retryable_exceptions)


def retry_call(
    func: Callable[..., Any],
    *args,
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[int, float], None]] = None,
    **kwargs,
) -> Any:
    """Retry a synchronous callable with exponential backoff."""
    config = config or RetryConfig()
    last_exc: Optional[Exception] = None
    delay = config.base_delay

    for attempt in range(1, config.max_retries + 1):
        try:
            return func(*args, **kwargs)
        except httpx.HTTPStatusError as exc:
            last_exc = exc
            status = exc.response.status_code
            if not _should_retry_on_status(status, config):
                raise
            reset_secs = _extract_reset_seconds(exc.response.headers)
            wait = reset_secs if reset_secs and reset_secs > 0 else delay
            logger.warning(
                "Retry %d/%d after HTTP %s (waiting %.1fs)", attempt, config.max_retries, status, wait
            )
            if on_retry:
                on_retry(attempt, wait)
            _sleep_with_jitter(wait, config)
            delay = min(delay * config.backoff_factor, config.max_delay)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if not _should_retry_on_exception(exc, config):
                raise
            logger.warning(
                "Retry %d/%d after %s: %s", attempt, config.max_retries, type(exc).__name__, exc
            )
            if on_retry:
                on_retry(attempt, delay)
            _sleep_with_jitter(delay, config)
            delay = min(delay * config.backoff_factor, config.max_delay)

    raise last_exc if last_exc else RuntimeError("retry_call failed without exception")


# ──────────────────────────────────────────────────────────────────────────────
# Async version for httpx.AsyncClient usage.
# ──────────────────────────────────────────────────────────────────────────────


async def retry_async(
    func: Callable[..., Any],
    *args,
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[int, float], Any]] = None,
    **kwargs,
) -> Any:
    """Retry an async callable with exponential backoff."""
    config = config or RetryConfig()
    last_exc: Optional[Exception] = None
    delay = config.base_delay

    for attempt in range(1, config.max_retries + 1):
        try:
            return await func(*args, **kwargs)
        except httpx.HTTPStatusError as exc:
            last_exc = exc
            status = exc.response.status_code
            if not _should_retry_on_status(status, config):
                raise
            reset_secs = _extract_reset_seconds(exc.response.headers)
            wait = reset_secs if reset_secs and reset_secs > 0 else delay
            logger.warning(
                "Retry %d/%d after HTTP %s (waiting %.1fs)", attempt, config.max_retries, status, wait
            )
            if on_retry:
                result = on_retry(attempt, wait)
                if asyncio.iscoroutine(result):
                    await result
            await _async_sleep_with_jitter(wait, config)
            delay = min(delay * config.backoff_factor, config.max_delay)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if not _should_retry_on_exception(exc, config):
                raise
            logger.warning(
                "Retry %d/%d after %s: %s", attempt, config.max_retries, type(exc).__name__, exc
            )
            if on_retry:
                result = on_retry(attempt, delay)
                if asyncio.iscoroutine(result):
                    await result
            await _async_sleep_with_jitter(delay, config)
            delay = min(delay * config.backoff_factor, config.max_delay)

    raise last_exc if last_exc else RuntimeError("retry_async failed without exception")