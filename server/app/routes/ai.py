import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.magic import ai_providers as ai
from app.models import AIProvider, User

router = APIRouter(prefix="/api/ai", tags=["ai"])


class AIProviderUpdate(BaseModel):
    apiKey: str = ""  # empty keeps the stored key and just re-selects the model
    allowPaid: bool = False


def _describe(provider_id: str, row: AIProvider | None) -> dict:
    """Public view of a provider. The key itself is never sent back."""
    info = ai.PROVIDERS[provider_id]
    key = ai.decrypt_key(row.api_key_encrypted) if row else ""
    return {
        "id": provider_id,
        "name": info["name"],
        "iconUrl": ai.favicon(info["domain"]),
        "configured": bool(key),
        "keyHint": f"…{key[-4:]}" if key else "",
        "model": row.model if key else "",
        "modelIconUrl": ai.model_icon(row.model) if key else "",
        "fallbacks": [
            {"model": m, "iconUrl": ai.model_icon(m)} for m in json.loads(row.fallback_models or "[]")
        ] if key else [],
        "modelCount": row.model_count if key else 0,
        "allowPaid": bool(row and row.allow_paid),
    }


def _require_known(provider_id: str):
    if provider_id not in ai.PROVIDERS:
        raise HTTPException(status_code=404, detail="Unknown AI provider.")


@router.get("/providers")
def list_providers(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = {row.id: row for row in db.query(AIProvider)}
    return [_describe(pid, rows.get(pid)) for pid in ai.PROVIDERS]


@router.put("/providers/{provider_id}")
def save_provider(
    provider_id: str,
    data: AIProviderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stores the key only after a model has answered with it."""
    _require_known(provider_id)
    row = db.query(AIProvider).filter(AIProvider.id == provider_id).first()
    key = data.apiKey.strip() or (ai.decrypt_key(row.api_key_encrypted) if row else "")
    if not key:
        raise HTTPException(status_code=422, detail="Enter an API key.")

    try:
        model, fallbacks, count = ai.select_model(provider_id, key, data.allowPaid)
    except ai.ProviderError as e:
        raise HTTPException(status_code=422, detail=str(e))

    if not row:
        row = AIProvider(id=provider_id)
        db.add(row)
    row.api_key_encrypted = ai.encrypt_key(key)
    row.model = model
    row.fallback_models = json.dumps(fallbacks)
    row.model_count = count
    row.allow_paid = data.allowPaid
    db.commit()
    db.refresh(row)
    return _describe(provider_id, row)


@router.delete("/providers/{provider_id}", status_code=204)
def delete_provider(
    provider_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_known(provider_id)
    db.query(AIProvider).filter(AIProvider.id == provider_id).delete()
    db.commit()
