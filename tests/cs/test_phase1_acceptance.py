def test_phase1_full_order_query_flow(client, user_id, fake_travel_data):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    ask = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "我要查订单"},
    )
    assert ask.status_code == 200
    assert "订单号" in ask.json()["reply"]

    done = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    assert done.status_code == 200
    assert "已支付" in done.json()["reply"]

    state = client.get(
        f"/api/v1/chat/sessions/{session_id}/state", headers=headers
    )
    assert state.status_code == 200
    assert state.json()["activeFlow"] is None
