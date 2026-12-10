from app.database import fetch_one


def test_trace_records_model_and_tool(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "deepseek-r1"},
    ).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    assert response.status_code == 200

    row = fetch_one(
        "SELECT model_code, tool_name, status_code FROM cs_traces "
        "WHERE session_id = %s ORDER BY id DESC LIMIT 1",
        (session_id,),
    )
    assert row is not None
    assert row["model_code"] == "deepseek-r1"
    assert row["tool_name"] == "get_order_status"
    assert row["status_code"] == "success"


def test_models_memory_rag_stream_end_to_end(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    models = client.get("/api/v1/chat/models", headers=headers).json()
    assert models["list"]

    session_id = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "deepseek-r1"},
    ).json()["sessionId"]

    remembered = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "记住我偏好靠窗座位"},
    )
    assert remembered.json()["intent"] == "long_memory_write"

    rag = client.get(
        "/api/v1/chat/rag/search",
        headers=headers,
        params={"q": "提前入住"},
    )
    assert rag.json()["hits"]

    stream = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "推荐酒店"},
    )
    assert "event: done" in stream.text
