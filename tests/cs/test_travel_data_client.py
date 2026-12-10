import asyncio

import httpx
import pytest

from customer_service.tools.travel_data import TravelDataClient, TravelDataError

ORDERS = {
    "list": [{"orderId": 7, "orderNo": "ORD0000000001", "statusCode": "paid"}],
    "pageNo": 1,
    "pageSize": 100,
    "total": 1,
}
DETAIL = {
    "orderId": 7,
    "orderNo": "ORD0000000001",
    "statusCode": "paid",
    "payableAmount": 899.0,
    "items": [],
}


def handler(request: httpx.Request) -> httpx.Response:
    assert request.headers["X-User-Id"] == "10001"
    if request.url.path.endswith("/orders"):
        return httpx.Response(200, json=ORDERS)
    if request.url.path.endswith("/orders/7"):
        return httpx.Response(200, json=DETAIL)
    return httpx.Response(404, json={"detail": "not found"})


def test_find_order_by_no_and_get_detail():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(handler),
    )
    found = asyncio.run(client.find_order_by_no(10001, "ORD0000000001"))
    detail = asyncio.run(client.get_order_detail(10001, 7))

    assert found["orderId"] == 7
    assert detail["statusCode"] == "paid"


def test_find_order_by_no_is_case_insensitive():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(handler),
    )
    found = asyncio.run(client.find_order_by_no(10001, "ord0000000001"))

    assert found["orderId"] == 7


def test_missing_order_returns_none():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"list": [], "total": 0})
        ),
    )
    assert asyncio.run(client.find_order_by_no(10001, "NOPE")) is None


def test_get_order_detail_404_maps_to_not_found():
    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(404, json={"detail": "not found"})
        ),
    )

    with pytest.raises(TravelDataError) as exc_info:
        asyncio.run(client.get_order_detail(10001, 999))

    assert exc_info.value.code == "NOT_FOUND"


def test_transport_error_maps_to_unavailable():
    def raise_connect_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    client = TravelDataClient(
        "http://travel-data/api/v1",
        transport=httpx.MockTransport(raise_connect_error),
    )

    with pytest.raises(TravelDataError) as exc_info:
        asyncio.run(client.find_order_by_no(10001, "ORD0000000001"))

    assert exc_info.value.code == "TRAVEL_DATA_UNAVAILABLE"
