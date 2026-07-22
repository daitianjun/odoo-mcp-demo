from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastmcp import FastMCP

from .config import settings
from .odoo_client import OdooClient


odoo = OdooClient()
mcp = FastMCP(settings.mcp_server_name)


@mcp.tool
async def odoo_healthcheck() -> dict[str, Any]:
    uid = await odoo.login()
    return {
        "ok": True,
        "server": settings.mcp_server_name,
        "version": settings.mcp_server_version,
        "odoo_uid": uid,
        "odoo_base_url": str(settings.odoo_base_url),
        "odoo_db": settings.odoo_db,
    }


@mcp.tool
async def search_customers(keyword: str, limit: int = 10) -> list[dict[str, Any]]:
    domain = ["|", "|", ["name", "ilike", keyword], ["email", "ilike", keyword], ["phone", "ilike", keyword]]
    return await odoo.search_read(
        "res.partner",
        domain=domain,
        fields=["id", "name", "email", "phone", "company_type"],
        limit=limit,
        order="id desc",
    )


@mcp.tool
async def get_customer_detail(partner_id: int) -> dict[str, Any]:
    rows = await odoo.read(
        "res.partner",
        ids=[partner_id],
        fields=[
            "id",
            "name",
            "email",
            "phone",
            "mobile",
            "company_type",
            "street",
            "city",
            "country_id",
            "customer_rank",
            "supplier_rank",
        ],
    )
    return rows[0] if rows else {}


@mcp.tool
async def list_sale_orders(customer_keyword: str = "", limit: int = 10) -> list[dict[str, Any]]:
    domain: list[Any] = []
    if customer_keyword:
        domain.append(["partner_id.name", "ilike", customer_keyword])

    return await odoo.search_read(
        "sale.order",
        domain=domain,
        fields=["id", "name", "partner_id", "state", "date_order", "amount_total", "currency_id"],
        limit=limit,
        order="date_order desc",
    )


def create_mcp_asgi_app() -> Any:
    """
    FastMCP's HTTP adapter naming differs by version.
    Keep version-sensitive wiring in one place.
    """

    candidates = [
        ("http_app", {"path": "/"}),
        ("streamable_http_app", {}),
        ("asgi_app", {}),
        ("http_app", {}),
        ("streamable_http_app", {"path": "/"}),
        ("asgi_app", {"path": "/"}),
        ("streamable_http_app", {"path": "/mcp"}),
        ("asgi_app", {"path": "/mcp"}),
    ]

    for method_name, kwargs in candidates:
        method = getattr(mcp, method_name, None)
        if callable(method):
            try:
                return method(**kwargs)
            except TypeError:
                try:
                    return method()
                except TypeError:
                    continue

    raise RuntimeError(
        "Unable to build an ASGI app from FastMCP. "
        "Update create_mcp_asgi_app() for the installed fastmcp version."
    )


def create_app(lifespan: Any | None = None) -> FastAPI:
    app = FastAPI(
        title="Odoo MCP Server",
        version=settings.mcp_server_version,
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "ok": True,
            "server": settings.mcp_server_name,
            "version": settings.mcp_server_version,
        }

    return app
