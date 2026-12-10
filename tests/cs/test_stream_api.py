from app.database import execute


def _parse_sse(text: str):
    events = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        lines = dict(
            line.split(": ", 1)
            for line in block.splitlines()
            if ": " in line
        )
        events.append((lines.get("event"), lines.get("data")))
    return events


def test_stream_emits_session_intent_flow_delta_done(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "帮我查订单"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    names = [name for name, _ in _parse_sse(response.text)]
    assert names[0] == "session"
    assert "intent" in names
    assert "flow" in names
    assert "delta" in names
    assert names[-1] == "done"


def test_stream_tool_success_and_failure(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    ok = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    ok_names = [name for name, _ in _parse_sse(ok.text)]
    assert "tool_call" in ok_names
    assert "tool_result" in ok_names
    assert ok_names[-1] == "done"

    failed = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "ORD9999999999"},
    )
    failed_names = [name for name, _ in _parse_sse(failed.text)]
    assert "error" in failed_names
    assert "delta" not in failed_names


def test_stream_returns_http_errors_before_starting_stream(
    client, user_id, other_user_id
):
    headers = {"X-User-Id": str(user_id)}
    other_headers = {"X-User-Id": str(other_user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers
    ).json()["sessionId"]

    missing = client.post(
        "/api/v1/chat/sessions/999999/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "你好"},
    )
    assert missing.status_code == 404
    assert missing.json()["errorCode"] == "NOT_FOUND"

    foreign = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=other_headers,
        json={"messageType": "text", "content": "你好"},
    )
    assert foreign.status_code == 404

    empty = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": ""},
    )
    assert empty.status_code == 400
    assert empty.json()["errorCode"] == "VALIDATION_ERROR"

    invalid_object = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "business_object", "objectType": "refund"},
    )
    assert invalid_object.status_code == 400


def test_stream_inactive_model_returns_409(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "mock-fast"},
    ).json()["sessionId"]
    execute(
        "UPDATE cs_models SET status_code='inactive' WHERE model_code='mock-fast'"
    )

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "你好"},
    )

    assert response.status_code == 409
    assert response.json()["errorCode"] == "MODEL_INACTIVE"
