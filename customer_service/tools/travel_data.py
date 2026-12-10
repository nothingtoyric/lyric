from __future__ import annotations

from typing import Any

import httpx


class TravelDataError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class TravelDataClient:
    def __init__(
        self,
        base_url: str,
        timeout: float = 3.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.transport = transport

    def _client(self, user_id: int) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            transport=self.transport,
            headers={"X-User-Id": str(user_id)},
        )

    async def _get(
        self, user_id: int, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        try:
            async with self._client(user_id) as client:
                response = await client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise TravelDataError(
                "TRAVEL_DATA_UNAVAILABLE", f"travel-data 请求失败: {exc}"
            ) from exc

        if response.status_code == 404:
            raise TravelDataError("NOT_FOUND", self._detail(response))
        if response.status_code >= 400:
            raise TravelDataError("TRAVEL_DATA_ERROR", self._detail(response))
        return response.json()

    @staticmethod
    def _detail(response: httpx.Response) -> str:
        try:
            detail = response.json().get("detail")
            if detail:
                return str(detail)
        except ValueError:
            pass
        return response.text

    async def get_me(self, user_id: int) -> dict[str, Any]:
        return await self._get(user_id, "me")

    async def list_orders(
        self, user_id: int, page_no: int = 1, page_size: int = 100
    ) -> dict[str, Any]:
        return await self._get(
            user_id,
            "orders",
            {"pageNo": page_no, "pageSize": page_size},
        )

    async def find_order_by_no(
        self, user_id: int, order_no: str
    ) -> dict[str, Any] | None:
        needle = order_no.strip().upper()
        for page_no in range(1, 11):
            page = await self.list_orders(user_id, page_no=page_no, page_size=100)
            items = page.get("list", [])
            for item in items:
                if str(item.get("orderNo", "")).strip().upper() == needle:
                    return item
            total = int(page.get("total", 0))
            if not items or len(items) < 100 or page_no * 100 >= total:
                break
        return None

    async def get_order_detail(self, user_id: int, order_id: int) -> dict[str, Any]:
        return await self._get(user_id, f"orders/{order_id}")
