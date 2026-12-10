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
    for query in ("机票退改规则是什么", "行李丢失怎么赔偿", "酒店停车"):
        search = client.get(
            "/api/v1/chat/rag/search",
            headers=headers,
            params={"q": query},
        )
        assert search.status_code == 200
        assert search.json()["hits"] == []

    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    for query in ("量子计算机怎么保修", "机票退改规则是什么", "行李丢失怎么赔偿"):
        response = client.post(
            f"/api/v1/chat/sessions/{session_id}/messages",
            headers=headers,
            json={"messageType": "text", "content": query},
        )
        body = response.json()
        assert body["ragResults"] == []
        assert "没有找到" in body["reply"] or "工单" in body["reply"]


def test_rag_top_k_is_bounded(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    response = client.get(
        "/api/v1/chat/rag/search",
        headers=headers,
        params={"q": "提前入住", "topK": 0},
    )
    assert response.status_code == 400
    assert response.json()["errorCode"] == "VALIDATION_ERROR"
