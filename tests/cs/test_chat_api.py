def test_chat_api_order_status_flow(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    first = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "帮我查订单"},
    )
    assert first.status_code == 200
    assert "订单号" in first.json()["reply"]

    second = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    assert second.status_code == 200
    reply = second.json()["reply"]
    assert "已支付" in reply
    assert "豪华海景房" in reply
    assert "899.00" in reply

    state = client.get(f"/api/v1/chat/sessions/{session_id}/state", headers=headers)
    assert state.status_code == 200
    assert state.json()["activeFlow"] is None


def test_chat_api_business_object_order_fills_slot(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={
            "messageType": "business_object",
            "objectType": "order",
            "payload": {"orderNo": "ORD0000000001"},
        },
    )

    assert response.status_code == 200
    assert "已支付" in response.json()["reply"]


def test_chat_api_requires_user_header(client):
    response = client.post(
        "/api/v1/chat/sessions/1/messages",
        json={"messageType": "text", "content": "帮我查订单"},
    )

    assert response.status_code == 401
    assert response.json()["errorCode"] == "UNAUTHORIZED"


def test_chat_api_unknown_input_clarifies(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "随便聊聊"},
    )

    assert response.status_code == 200
    assert response.json()["reply"]


def test_chat_api_order_not_found_is_user_readable(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD9999999999"},
    )

    assert response.status_code == 200
    assert "未找到" in response.json()["reply"] or "不存在" in response.json()["reply"]
    assert "paid" not in response.json()["reply"]


def test_chat_api_cannot_use_another_users_session(client, user_id, other_user_id):
    headers = {"X-User-Id": str(user_id)}
    other_headers = {"X-User-Id": str(other_user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=other_headers,
        json={"messageType": "text", "content": "帮我查订单"},
    )

    assert response.status_code == 404
