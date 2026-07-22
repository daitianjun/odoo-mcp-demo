import secrets

from fastapi import Request
from fastapi.responses import JSONResponse

from .config import settings


async def secret_key_auth_middleware(request: Request, call_next):
    path = request.url.path.rstrip("/")

    if path == "/mcp" or path.startswith("/mcp/"):
        provided = request.headers.get("secret-key")
        if not provided or not secrets.compare_digest(provided, settings.mcp_secret_key):
            return JSONResponse(
                {"error": "unauthorized", "message": "Missing or invalid secret-key header."},
                status_code=401,
            )

    return await call_next(request)
