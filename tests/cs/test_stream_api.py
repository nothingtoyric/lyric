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
