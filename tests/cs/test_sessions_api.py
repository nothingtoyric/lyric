def test_create_list_and_get_session(client, user_id):
    headers = {"X-User-Id": str(user_id)}

    created = client.post("/api/v1/chat/sessions", headers=headers)
    assert created.status_code == 200
    session_id = created.json()["sessionId"]

    listed = client.get("/api/v1/chat/sessions", headers=headers)
    assert listed.status_code == 200
    assert any(item["sessionId"] == session_id for item in listed.json()["list"])

    detail = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["sessionId"] == session_id


def test_new_session_has_empty_messages_and_state(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    messages = client.get(
        f"/api/v1/chat/sessions/{session_id}/messages", headers=headers
    )
    assert messages.status_code == 200
    assert messages.json()["list"] == []

    state = client.get(f"/api/v1/chat/sessions/{session_id}/state", headers=headers)
    assert state.status_code == 200
    assert state.json()["activeFlow"] is None
    assert state.json()["suspendedFlows"] == []
    assert "lastActivityAt" in state.json()


def test_nonexistent_or_non_numeric_user_returns_401(client):
    for value in ("0", "999999", "abc"):
        response = client.post(
            "/api/v1/chat/sessions", headers={"X-User-Id": value}
        )

        assert response.status_code == 401
        assert response.json()["errorCode"] == "UNAUTHORIZED"


def test_invalid_session_path_uses_error_envelope(client, user_id):
    response = client.get(
        "/api/v1/chat/sessions/abc/state",
        headers={"X-User-Id": str(user_id)},
    )

    assert response.status_code == 400
    assert response.json()["errorCode"] == "VALIDATION_ERROR"


def test_missing_user_header_returns_401(client):
    response = client.post("/api/v1/chat/sessions")

    assert response.status_code == 401
    assert response.json()["errorCode"] == "UNAUTHORIZED"


def test_cannot_read_another_users_session(client, user_id, other_user_id):
    headers = {"X-User-Id": str(user_id)}
    other_headers = {"X-User-Id": str(other_user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.get(f"/api/v1/chat/sessions/{session_id}", headers=other_headers)

    assert response.status_code == 404
