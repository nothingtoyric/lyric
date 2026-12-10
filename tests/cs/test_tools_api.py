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


def test_weather_tool_is_reachable_from_chat(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "上海天气怎么样"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["toolResults"][0]["tool"] == "get_weather"
    assert body["toolResults"][0]["status"] == "success"
    assert body["flow"]["status"] == "completed"
    assert "晴" in body["reply"] and "上海" in body["reply"]


def test_weather_flow_collects_city_and_ignores_time_words(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    ask = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "天气怎么样"},
    )
    assert "请提供" in ask.json()["reply"]
    assert ask.json()["toolResults"] == []

    answer = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "上海"},
    )
    assert answer.json()["toolResults"][0]["tool"] == "get_weather"
    assert "上海当前天气" in answer.json()["reply"]

    time_only_session = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]
    time_only = client.post(
        f"/api/v1/chat/sessions/{time_only_session}/messages",
        headers=headers,
        json={"messageType": "text", "content": "今天天气怎么样"},
    )
    assert "请提供" in time_only.json()["reply"]
    assert "今天当前天气" not in time_only.json()["reply"]
    assert time_only.json()["toolResults"] == []

    city_with_time = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]
    response = client.post(
        f"/api/v1/chat/sessions/{city_with_time}/messages",
        headers=headers,
        json={"messageType": "text", "content": "上海今天天气怎么样"},
    )
    assert "上海当前天气" in response.json()["reply"]
    assert "上海今天" not in response.json()["reply"]


def test_weather_tool_failure_uses_weather_wording(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]
    execute(
        "UPDATE cs_tool_definitions SET status_code='inactive' "
        "WHERE tool_code='get_weather'"
    )

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "上海天气怎么样"},
    )

    assert response.status_code == 200
    assert "查询天气时出现问题" in response.json()["reply"]
    assert "订单" not in response.json()["reply"]
