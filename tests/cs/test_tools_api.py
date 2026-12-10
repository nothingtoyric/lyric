from app.database import execute


def test_list_tools_requires_auth_and_hides_inactive(client, user_id):
    assert client.get("/api/v1/chat/tools").status_code == 401

    headers = {"X-User-Id": str(user_id)}
    response = client.get("/api/v1/chat/tools", headers=headers)
    assert response.status_code == 200
    codes = {item["toolCode"] for item in response.json()["list"]}
    assert {"get_order_status", "get_weather", "search_faq"} <= codes

    execute(
        "UPDATE cs_tool_definitions SET status_code='inactive' "
        "WHERE tool_code='get_weather'"
    )
    active = {
        item["toolCode"]
        for item in client.get("/api/v1/chat/tools", headers=headers).json()["list"]
    }
    assert "get_weather" not in active
