from fastapi import FastAPI

from .auth import secret_key_auth_middleware
from .server import create_app, create_mcp_asgi_app


mcp_app = create_mcp_asgi_app()

app: FastAPI = create_app(lifespan=getattr(mcp_app, "lifespan", None))
app.middleware("http")(secret_key_auth_middleware)
app.mount("/mcp", mcp_app)
