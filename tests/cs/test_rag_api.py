def test_rag_search_and_chat_citation(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    search = client.get(
        "/api/v1/chat/rag/search",
        headers=headers,
        params={"q": "提前入住", "topK": 3},
    )
    assert search.status_code == 200
    assert search.json()["hits"][0]["title"] == "酒店可以提前入住吗？"
    assert search.json()["hits"][0]["sourceType"] == "faq"

    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]
    chat = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "酒店可以提前入住吗"},
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["intent"] == "faq_query"
    assert body["ragResults"]
    assert "来源" in body["reply"]


def test_rag_no_match_does_not_fabricate(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "量子计算机怎么保修"},
    )
    body = response.json()
    assert body["ragResults"] == []
    assert "没有找到" in body["reply"] or "工单" in body["reply"]
