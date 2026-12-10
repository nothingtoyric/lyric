def test_memory_crud_and_user_isolation(client, user_id, other_user_id):
    headers = {"X-User-Id": str(user_id)}
    other = {"X-User-Id": str(other_user_id)}

    created = client.post(
        "/api/v1/chat/memories",
        headers=headers,
        json={
            "memoryType": "preference",
            "memoryKey": "preference",
            "memoryValue": "靠窗座位",
        },
    )
    assert created.status_code == 200
    memory_id = created.json()["memoryId"]

    mine = client.get("/api/v1/chat/memories", headers=headers)
    assert [item["memoryValue"] for item in mine.json()["list"]] == ["靠窗座位"]
    assert client.get("/api/v1/chat/memories", headers=other).json()["list"] == []

    assert (
        client.delete(
            f"/api/v1/chat/memories/{memory_id}", headers=other
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/chat/memories/{memory_id}", headers=headers
        ).status_code
        == 204
    )
    assert client.get("/api/v1/chat/memories", headers=headers).json()["list"] == []


def test_chat_remembers_and_uses_long_term_memory(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    remembered = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "记住我偏好靠窗座位"},
    )
    assert remembered.status_code == 200
    assert remembered.json()["intent"] == "long_memory_write"
    assert "记住了" in remembered.json()["reply"]

    recommendation = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "推荐酒店"},
    )
    assert recommendation.status_code == 200
    body = recommendation.json()
    assert body["intent"] == "product_inquiry"
    assert any(
        item["memoryValue"] == "靠窗座位" for item in body["memoriesUsed"]
    )
    assert "靠窗座位" in body["reply"]
