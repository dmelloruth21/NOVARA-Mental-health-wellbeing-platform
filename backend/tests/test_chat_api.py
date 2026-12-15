"""
tests/test_chat_api.py
──────────────────────
Unit tests for POST /chat error handling and transactional message persistence.
"""

from fastapi.testclient import TestClient

from src.app import chat_api
from src.app.auth import get_current_user

client = TestClient(chat_api.app)


def _fake_user():
    return {"uid": "test-uid-123", "email": "test@example.com", "name": "Tester"}


def test_chat_missing_session_returns_404(monkeypatch):
    chat_api.app.dependency_overrides[get_current_user] = _fake_user
    try:
        monkeypatch.setattr(chat_api.vector_db, "get_session", lambda sid, uid: None)
        res = client.post("/chat", json={"message": "hi", "session_id": "nonexistent-id"})
        assert res.status_code == 404
        assert res.json() == {"detail": "Session not found"}
    finally:
        chat_api.app.dependency_overrides.clear()


def test_chat_logic_failure_leaves_no_orphan_session_or_message(monkeypatch):
    chat_api.app.dependency_overrides[get_current_user] = _fake_user
    created_sessions = []
    added_messages = []

    try:
        monkeypatch.setattr(
            chat_api.vector_db,
            "create_chat_session",
            lambda uid, title: created_sessions.append((uid, title)) or {"id": "sess-1"},
        )
        monkeypatch.setattr(
            chat_api.vector_db,
            "add_chat_message",
            lambda sid, role, content: added_messages.append((sid, role, content)),
        )

        def boom(*args, **kwargs):
            raise RuntimeError("LLM pipeline crashed")

        monkeypatch.setattr(chat_api, "chat_logic", boom)

        res = client.post("/chat", json={"message": "hello"})
        assert res.status_code == 500
        assert res.json() == {"error": "LLM pipeline crashed"}
        assert created_sessions == []
        assert added_messages == []
    finally:
        chat_api.app.dependency_overrides.clear()


def test_chat_success_persists_session_and_both_messages_in_order(monkeypatch):
    chat_api.app.dependency_overrides[get_current_user] = _fake_user
    created_sessions = []
    added_messages = []

    try:
        monkeypatch.setattr(
            chat_api.vector_db,
            "create_chat_session",
            lambda uid, title: created_sessions.append((uid, title)) or {"id": "sess-new"},
        )
        monkeypatch.setattr(
            chat_api.vector_db,
            "add_chat_message",
            lambda sid, role, content: added_messages.append((sid, role, content)),
        )
        monkeypatch.setattr(chat_api, "chat_logic", lambda msg, hist, **kw: f"echo:{msg}")

        res = client.post("/chat", json={"message": "hello"})
        assert res.status_code == 200
        assert res.json() == {"reply": "echo:hello", "session_id": "sess-new"}
        assert len(created_sessions) == 1
        assert added_messages == [
            ("sess-new", "user", "hello"),
            ("sess-new", "bot", "echo:hello"),
        ]
    finally:
        chat_api.app.dependency_overrides.clear()


def test_onboarding_rejects_empty_or_null_compulsory_fields(monkeypatch):
    chat_api.app.dependency_overrides[get_current_user] = _fake_user
    try:
        for bad_payload in [
            {"nickname": "", "gender": "Female"},
            {"nickname": "   ", "gender": "Female"},
            {"nickname": None, "gender": "Female"},
            {"nickname": "Sky", "gender": ""},
            {"nickname": "Sky", "gender": None},
            {"nickname": "Sky"},
        ]:
            res = client.post("/api/user/onboarding", json=bad_payload)
            assert res.status_code == 422, f"Expected 422 for {bad_payload}, got {res.status_code}"
    finally:
        chat_api.app.dependency_overrides.clear()


def test_onboarding_accepts_literal_null_text_and_strips_none_optional_fields(monkeypatch):
    chat_api.app.dependency_overrides[get_current_user] = _fake_user
    saved_profiles = []

    try:
        def fake_save(uid, profile_data):
            saved_profiles.append((uid, profile_data))
            return {"uid": uid, **profile_data}

        monkeypatch.setattr(chat_api.vector_db, "save_user_profile", fake_save)

        # Literal "null" text in nickname + explicit JSON null on optional fields
        res = client.post("/api/user/onboarding", json={
            "nickname": "null",
            "gender": "Female",
            "preferred_tone": None,
            "support_style": None,
            "answers": {"1": {"choice": "Yes", "bother": "Slightly"}},
            "onboarding_completed": True,
        })
        assert res.status_code == 200
        assert len(saved_profiles) == 1
        uid, stored = saved_profiles[0]
        assert uid == "test-uid-123"
        assert stored["nickname"] == "null"
        assert stored["gender"] == "Female"
        assert stored["onboarding_completed"] == "true"
        assert "preferred_tone" not in stored
        assert "support_style" not in stored
        assert all(v is not None for v in stored.values())
    finally:
        chat_api.app.dependency_overrides.clear()


def test_unknown_api_routes_return_404_json_instead_of_html():
    for path in ["/api", "/api/nonexistent", "/api/admin/alerts"]:
        res = client.get(path)
        assert res.status_code == 404, f"Expected 404 for {path}, got {res.status_code}"
        assert res.json() == {"detail": "API endpoint not found"}

    # Normal SPA route still falls back to index.html
    spa_res = client.get("/chat")
    assert spa_res.status_code == 200
    assert "<html" in spa_res.text.lower() or "<!doctype html>" in spa_res.text.lower()
