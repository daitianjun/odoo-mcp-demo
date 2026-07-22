from __future__ import annotations

from typing import Any

import httpx

from .config import settings


class OdooClient:
    def __init__(self) -> None:
        self.base_url = str(settings.odoo_base_url).rstrip("/")
        self.db = settings.odoo_db
        self.username = settings.odoo_username
        self.password = settings.odoo_password
        self._uid: int | None = None

    async def _rpc(self, service: str, method: str, *args: Any) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": service,
                "method": method,
                "args": list(args),
            },
            "id": 1,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{self.base_url}/jsonrpc", json=payload)
            response.raise_for_status()
            data = response.json()

        if data.get("error"):
            raise RuntimeError(f"Odoo RPC error: {data['error']}")

        return data.get("result")

    async def login(self) -> int:
        if self._uid is None:
            self._uid = await self._rpc(
                "common",
                "login",
                self.db,
                self.username,
                self.password,
            )
        return self._uid

    async def execute_kw(
        self,
        model: str,
        method: str,
        args: list[Any] | None = None,
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        uid = await self.login()
        return await self._rpc(
            "object",
            "execute_kw",
            self.db,
            uid,
            self.password,
            model,
            method,
            args or [],
            kwargs or {},
        )

    async def search_read(
        self,
        model: str,
        domain: list[Any],
        fields: list[str],
        limit: int = 20,
        order: str | None = None,
    ) -> list[dict[str, Any]]:
        kwargs: dict[str, Any] = {
            "domain": domain,
            "fields": fields,
            "limit": limit,
        }
        if order:
            kwargs["order"] = order

        return await self.execute_kw(model, "search_read", [], kwargs)

    async def read(
        self,
        model: str,
        ids: list[int],
        fields: list[str],
    ) -> list[dict[str, Any]]:
        return await self.execute_kw(
            model,
            "read",
            [ids],
            {"fields": fields},
        )
