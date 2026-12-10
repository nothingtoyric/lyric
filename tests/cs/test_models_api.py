from app.database import execute, fetch_one


def test_list_models_requires_auth_and_returns_only_active(client, user_id):
    assert client.get("/api/v1/chat/models").status_code == 401

    headers = {"X-User-Id": str(user_id)}
    response = client.get("/api/v1/chat/models", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["defaultModelCode"] == "deepseek-v3"
    assert {item["modelCode"] for item in body["list"]} >= {
        "deepseek-v3",
        "deepseek-r1",
        "claude-opus",
        "mock-fast",
    }


def test_create_session_binds_selected_or_default_model(client, user_id):
    headers = {"X-User-Id": str(user_id)}

    default = client.post("/api/v1/chat/sessions", headers=headers)
    assert default.status_code == 200
    assert default.json()["modelCode"] == "deepseek-v3"

    selected = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "deepseek-r1"},
    )
    assert selected.status_code == 200
    assert selected.json()["modelCode"] == "deepseek-r1"


def test_create_session_rejects_unknown_or_inactive_model(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    before = fetch_one("SELECT COUNT(*) AS total FROM cs_sessions")["total"]

    unknown = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "not-configured"},
    )
    assert unknown.status_code == 400
    assert unknown.json()["errorCode"] == "VALIDATION_ERROR"

    empty = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": ""},
    )
    assert empty.status_code == 400

    execute("UPDATE cs_models SET status_code = 'inactive' WHERE model_code = 'mock-fast'")
    inactive = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "mock-fast"},
    )
    assert inactive.status_code == 400
    assert fetch_one("SELECT COUNT(*) AS total FROM cs_sessions")["total"] == before


def test_inactive_session_model_blocks_new_messages(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"modelCode": "mock-fast"},
    ).json()["sessionId"]
    execute("UPDATE cs_models SET status_code = 'inactive' WHERE model_code = 'mock-fast'")

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "你好"},
    )

    assert response.status_code == 409
    assert response.json()["errorCode"] == "MODEL_INACTIVE"
