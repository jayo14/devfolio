# Deployment

## Topology

- Frontend (Vite/React) on Vercel, served from both
  `https://www.codegallantx.tech` and `https://samueljohn.vercel.app`.
  `VITE_API_URL=https://api.codegallantx.tech` is baked in at build time.
- API (FastAPI, `server/`) on Render at `https://api.codegallantx.tech`.

Because the API is cross-origin, the API must allow both frontend origins
(see CORS below). As a safety net, `vercel.json` also rewrites `/api/*`,
`/static/*`, and `/health` to the API host, and the frontend retries blocked
reads same-origin, so a CORS misconfiguration no longer blanks the site.

## CORS

Allowed origins are defined in `server/main.py` and always include
`codegallantx.tech`, `www.codegallantx.tech`, `api.codegallantx.tech`,
`samueljohn.vercel.app`, and `localhost:5173`. The `CORS_ORIGINS` env var
(comma-separated) only adds extra origins; it cannot remove the defaults.

Verify preflight for each frontend origin:

```bash
curl -i -X OPTIONS https://api.codegallantx.tech/api/projects/ \
  -H 'Origin: https://samueljohn.vercel.app' \
  -H 'Access-Control-Request-Method: GET' \
  -H 'Access-Control-Request-Headers: content-type'
# expect: 200 and access-control-allow-origin: https://samueljohn.vercel.app
```

## "No Access-Control-Allow-Origin header" in the browser

That error does not always mean CORS is misconfigured. It also appears when
the API never answers at all, because the error page carries no CORS headers.
Check the API directly first:

```bash
curl -i https://api.codegallantx.tech/health
```

- `503` with `x-render-routing: suspend` and a "Service Suspended" page:
  the Render service is suspended (billing, exhausted free hours, or a
  manual suspend). No code change fixes this; resume the service in the
  Render dashboard, then redeploy so the latest `main` is running.
- `200 {"status":"ok"}` but preflight fails: a real CORS problem; check the
  origin list above and redeploy the API.
- Slow first response (~30s) then `200`: free-tier cold start; expected.

After resuming/redeploying, re-run the preflight check for both
`https://www.codegallantx.tech` and `https://samueljohn.vercel.app`, then
hard-refresh the site and confirm `/api/projects/` returns `200`.
