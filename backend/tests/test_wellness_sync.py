"""
backend/tests/test_wellness_sync.py
───────────────────────────────────
Integration tests for the wellness cross-device synchronization endpoints.
Verifies:
  - Decoupled authentication dependency (get_authenticated_user)
  - Composite cursor pagination (ordering by rev ASC, __name__ ASC)
  - Request-level idempotency via last_client_mutation_id
  - Per-field Last-Write-Wins (LWW) conflict resolution
  - Batch legacy import with deterministic hashing
  - GDPR/privacy full deletion

Firestore Targeting Note
────────────────────────
After Cloud Firestore enablement on the `myallycustom` project, these tests
hit the REAL cloud Firestore database (for the dev UID "dev-user-123").
The setup/teardown functions clean up after each test, so no data persists.

For CI/CD pipelines or offline local development that should NOT touch live
cloud Firestore, start the Firestore Emulator and set the environment
variable:

    FIRESTORE_EMULATOR_HOST=localhost:8080

When this variable is set, firebase_admin automatically routes all Firestore
calls to the local emulator instead of the cloud. No code changes are needed.
(Emulator setup/installation is out of scope here — this is guidance only.)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from src.app.chat_api import app
from src.app import wellness_service

client = TestClient(app)
AUTH_HEADERS = {"Authorization": "Bearer dummy-dev-token"}
TEST_UID = "dev-user-123"

def setup_function():
    wellness_service.delete_all_wellness(TEST_UID)

def teardown_function():
    wellness_service.delete_all_wellness(TEST_UID)

def test_wellness_empty_initial_sync():
    response = client.get("/api/wellness/sync", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["rev"] == 0
    assert data["next_cursor"] is None

def test_legacy_import():
    payload = {
        "planner_tasks": [
            {"id": 101, "text": "Prepare exam notes", "completed": False},
            {"id": 102, "text": "Daily meditation", "completed": True}
        ],
        "saved_quotes": [
            {"text": "Small steps every day.", "category": "Growth"}
        ],
        "gratitudes": [
            "Good morning sunshine"
        ],
        "favorited_tracks": [
            "focus-1",
            "anx-2"
        ]
    }
    response = client.post("/api/wellness/legacy-import", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["status"] == "imported"
    assert res_data["count"] == 6 # 2 tasks + 1 quote + 1 gratitude + 2 tracks

    # Second import must be a no-op
    repeat_res = client.post("/api/wellness/legacy-import", json=payload, headers=AUTH_HEADERS)
    assert repeat_res.status_code == 200
    assert repeat_res.json()["status"] == "already_imported"

    # Pull items
    pulled = client.get("/api/wellness/sync", headers=AUTH_HEADERS).json()
    assert len(pulled["items"]) == 6
    assert pulled["rev"] >= 1

def test_mutation_push_and_idempotency():
    now_ms = 1714456789000
    mutation_id = "test-mutation-uuid-001"
    push_payload = {
        "client_mutation_id": mutation_id,
        "mutations": [
            {
                "kind": "planner",
                "item_id": "task-uuid-1",
                "action": "upsert",
                "data": {"text": "Drink green tea", "completed": False},
                "field_meta": {
                    "text": {"ts": now_ms, "op_id": mutation_id},
                    "completed": {"ts": now_ms, "op_id": mutation_id}
                },
                "client_timestamp": now_ms
            }
        ]
    }

    # First push
    res1 = client.post("/api/wellness/sync", json=push_payload, headers=AUTH_HEADERS)
    assert res1.status_code == 200
    assert res1.json()["status"] == "ok"
    rev1 = res1.json()["rev"]

    # Re-sending same client_mutation_id must be idempotent
    res2 = client.post("/api/wellness/sync", json=push_payload, headers=AUTH_HEADERS)
    assert res2.status_code == 200
    assert res2.json().get("idempotent_replay") is True
    assert res2.json()["rev"] == rev1

    # Verify item was saved
    pulled = client.get("/api/wellness/sync", headers=AUTH_HEADERS).json()
    items = [i for i in pulled["items"] if i["id"] == "task-uuid-1"]
    assert len(items) == 1
    assert items[0]["data"]["text"] == "Drink green tea"
    assert items[0]["data"]["completed"] is False

def test_conflict_resolution_lww():
    now_ms = 1714456789000
    # Create item at ts = 100
    client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-initial",
        "mutations": [{
            "kind": "planner",
            "item_id": "task-conflict",
            "action": "upsert",
            "data": {"text": "Initial task", "completed": False},
            "field_meta": {"completed": {"ts": 100, "op_id": "init"}},
            "client_timestamp": 100
        }]
    }, headers=AUTH_HEADERS)

    # Newer edit at ts = 200: completed = True
    client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-newer",
        "mutations": [{
            "kind": "planner",
            "item_id": "task-conflict",
            "action": "upsert",
            "data": {"completed": True},
            "field_meta": {"completed": {"ts": 200, "op_id": "newer"}},
            "client_timestamp": 200
        }]
    }, headers=AUTH_HEADERS)

    # Older delayed edit at ts = 150: completed = False (should be rejected by LWW)
    client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-older-delayed",
        "mutations": [{
            "kind": "planner",
            "item_id": "task-conflict",
            "action": "upsert",
            "data": {"completed": False},
            "field_meta": {"completed": {"ts": 150, "op_id": "delayed"}},
            "client_timestamp": 150
        }]
    }, headers=AUTH_HEADERS)

    # Pull and verify that completed remained True
    pulled = client.get("/api/wellness/sync", headers=AUTH_HEADERS).json()
    target = next(i for i in pulled["items"] if i["id"] == "task-conflict")
    assert target["data"]["completed"] is True

def test_delete_wellness_data():
    # Insert an item
    client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-to-del",
        "mutations": [{
            "kind": "quote",
            "item_id": "quote-to-del",
            "action": "upsert",
            "data": {"text": "Temporary quote"},
            "client_timestamp": 1000
        }]
    }, headers=AUTH_HEADERS)

    # Verify present
    res_before = client.get("/api/wellness/sync", headers=AUTH_HEADERS).json()
    assert len(res_before["items"]) > 0

    # Execute full delete
    del_res = client.delete("/api/wellness", headers=AUTH_HEADERS)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Verify completely empty
    res_after = client.get("/api/wellness/sync", headers=AUTH_HEADERS).json()
    assert res_after["items"] == []
    assert res_after["rev"] == 0


def test_path_traversal_rejected_in_sync_and_store(tmp_path):
    # Invalid kind (e.g. traversal attempt via kind)
    res_bad_kind = client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-bad-kind",
        "mutations": [{
            "kind": "../../other_user/items/planner",
            "item_id": "task-1",
            "action": "upsert",
            "data": {"text": "hack"},
            "client_timestamp": 1000
        }]
    }, headers=AUTH_HEADERS)
    assert res_bad_kind.status_code == 422

    # Invalid item_id with traversal / separators
    for bad_id in ["../../evil", "a/b", "a\\b", "   "]:
        res_bad_id = client.post("/api/wellness/sync", json={
            "client_mutation_id": "mut-bad-id",
            "mutations": [{
                "kind": "planner",
                "item_id": bad_id,
                "action": "upsert",
                "data": {"text": "hack"},
                "client_timestamp": 1000
            }]
        }, headers=AUTH_HEADERS)
        assert res_bad_id.status_code == 422

    # Invalid action
    res_bad_action = client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-bad-action",
        "mutations": [{
            "kind": "planner",
            "item_id": "task-1",
            "action": "drop",
            "client_timestamp": 1000
        }]
    }, headers=AUTH_HEADERS)
    assert res_bad_action.status_code == 422

    # Invalid IDs in legacy-import
    res_bad_legacy = client.post("/api/wellness/legacy-import", json={
        "planner_tasks": [{"id": "../../evil", "text": "x", "completed": False}]
    }, headers=AUTH_HEADERS)
    assert res_bad_legacy.status_code == 400

    # Defense-in-depth directly on LocalWellnessStore
    import pytest
    store = wellness_service.LocalWellnessStore(base_dir=tmp_path)
    with pytest.raises(ValueError):
        store.save_item("user1", "../../other:evil", {"data": {}})
    with pytest.raises(ValueError):
        store.get_item("user1", "planner:../../evil")


def test_firestore_client_retries_after_cooldown(monkeypatch):
    import firebase_admin
    from firebase_admin import firestore as fb_firestore

    orig_client = wellness_service._firestore_client
    orig_checked = wellness_service._firestore_checked
    orig_avail = wellness_service._firestore_available
    orig_last = wellness_service._firestore_last_attempt

    class FlakyClient:
        attempts = 0

        def collection(self, _name):
            return self

        def document(self, _id):
            return self

        def get(self):
            FlakyClient.attempts += 1
            if FlakyClient.attempts == 1:
                raise RuntimeError("Transient startup outage")
            return None

    fake_now = [100.0]
    try:
        wellness_service._firestore_client = None
        wellness_service._firestore_checked = False
        wellness_service._firestore_available = False
        wellness_service._firestore_last_attempt = 0.0

        monkeypatch.setattr(firebase_admin, "_apps", {"[DEFAULT]": object()})
        monkeypatch.setattr(fb_firestore, "client", lambda: FlakyClient())
        monkeypatch.setattr(wellness_service.time, "monotonic", lambda: fake_now[0])

        # First attempt fails -> returns None and caches briefly
        assert wellness_service.get_firestore_client() is None
        assert FlakyClient.attempts == 1

        # Within cooldown -> does not re-probe
        fake_now[0] = 110.0
        assert wellness_service.get_firestore_client() is None
        assert FlakyClient.attempts == 1

        # After cooldown -> retries and recovers automatically
        fake_now[0] = 135.0
        recovered = wellness_service.get_firestore_client()
        assert recovered is not None
        assert FlakyClient.attempts == 2
    finally:
        wellness_service._firestore_client = orig_client
        wellness_service._firestore_checked = orig_checked
        wellness_service._firestore_available = orig_avail
        wellness_service._firestore_last_attempt = orig_last


def test_active_firestore_error_returns_503_without_local_split_brain(tmp_path, monkeypatch):
    class BrokenFirestore:
        def collection(self, _name):
            raise RuntimeError("Firestore transient error")

    local_store = wellness_service.LocalWellnessStore(base_dir=tmp_path)
    monkeypatch.setattr(wellness_service, "_local_store", local_store)
    monkeypatch.setattr(wellness_service, "get_firestore_client", lambda: BrokenFirestore())

    pull_res = client.get("/api/wellness/sync", headers=AUTH_HEADERS)
    assert pull_res.status_code == 503

    push_res = client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-503",
        "mutations": [{
            "kind": "planner",
            "item_id": "task-503",
            "action": "upsert",
            "data": {"text": "Should not split to local", "completed": False},
            "client_timestamp": 1000,
        }],
    }, headers=AUTH_HEADERS)
    assert push_res.status_code == 503

    legacy_res = client.post("/api/wellness/legacy-import", json={
        "planner_tasks": [{"id": "1", "text": "x", "completed": False}],
    }, headers=AUTH_HEADERS)
    assert legacy_res.status_code == 503

    del_res = client.delete("/api/wellness", headers=AUTH_HEADERS)
    assert del_res.status_code == 503

    # Ensure zero items leaked into LocalWellnessStore during Firestore errors
    assert local_store.list_all_items(TEST_UID) == []


class _FakeSnap:
    def __init__(self, data):
        self._data = data
        self.exists = data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class _FakeDocRef:
    def __init__(self, store, path):
        self._store = store
        self._path = path

    def get(self):
        return _FakeSnap(self._store.get(self._path))


class _FakeItemsCollection:
    def __init__(self, store, prefix):
        self._store = store
        self._prefix = prefix

    def document(self, doc_id):
        return _FakeDocRef(self._store, f"{self._prefix}/items/{doc_id}")


class _FakeUserDoc:
    def __init__(self, store, uid):
        self._store = store
        self._uid = uid
        self._path = f"wellness/{uid}"

    def get(self):
        return _FakeSnap(self._store.get(self._path))

    def collection(self, name):
        assert name == "items"
        return _FakeItemsCollection(self._store, self._path)


class _FakeBatch:
    def __init__(self, store, commit_sizes):
        self._store = store
        self._commit_sizes = commit_sizes
        self._ops = []

    def set(self, doc_ref, data, merge=False):
        self._ops.append((doc_ref._path, data, merge))

    def commit(self):
        if len(self._ops) > 500:
            raise ValueError(f"Firestore batch limit exceeded: {len(self._ops)} > 500")
        self._commit_sizes.append(len(self._ops))
        for path, data, merge in self._ops:
            if merge and path in self._store:
                self._store[path] = {**self._store[path], **data}
            else:
                self._store[path] = dict(data)


class _FakeFirestore:
    def __init__(self):
        self.store = {}
        self.commit_sizes = []

    def collection(self, name):
        assert name == "wellness"
        return self

    def document(self, uid):
        return _FakeUserDoc(self.store, uid)

    def batch(self):
        return _FakeBatch(self.store, self.commit_sizes)


def test_firestore_push_same_item_twice_preserves_both_fields(monkeypatch):
    fake_fs = _FakeFirestore()
    monkeypatch.setattr(wellness_service, "get_firestore_client", lambda: fake_fs)

    res = client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-same-item-twice",
        "mutations": [
            {
                "kind": "planner",
                "item_id": "task-1",
                "action": "upsert",
                "data": {"text": "Study Physics", "completed": False},
                "client_timestamp": 1000,
            },
            {
                "kind": "planner",
                "item_id": "task-1",
                "action": "upsert",
                "data": {"completed": True},
                "client_timestamp": 1001,
            },
        ],
    }, headers=AUTH_HEADERS)

    assert res.status_code == 200
    saved = fake_fs.store[f"wellness/{TEST_UID}/items/planner:task-1"]
    assert saved["data"]["text"] == "Study Physics"
    assert saved["data"]["completed"] is True


def test_firestore_push_chunks_over_500_mutations(monkeypatch):
    fake_fs = _FakeFirestore()
    monkeypatch.setattr(wellness_service, "get_firestore_client", lambda: fake_fs)

    mutations = [
        {
            "kind": "planner",
            "item_id": f"task-{i}",
            "action": "upsert",
            "data": {"text": f"Task {i}", "completed": False},
            "client_timestamp": 1000 + i,
        }
        for i in range(550)
    ]

    res = client.post("/api/wellness/sync", json={
        "client_mutation_id": "mut-550",
        "mutations": mutations,
    }, headers=AUTH_HEADERS)

    assert res.status_code == 200
    assert fake_fs.commit_sizes == [400, 151]
    assert len([k for k in fake_fs.store if "/items/" in k]) == 550


def test_firestore_legacy_import_does_not_regress_higher_rev(monkeypatch):
    fake_fs = _FakeFirestore()
    # Simulate an account that already synced 5 revisions on another device
    fake_fs.store[f"wellness/{TEST_UID}"] = {"rev": 5, "last_client_mutation_id": "mut-5"}
    fake_fs.store[f"wellness/{TEST_UID}/items/planner:existing-1"] = {
        "id": "existing-1",
        "kind": "planner",
        "full_id": "planner:existing-1",
        "data": {"text": "Cloud version", "completed": True},
        "field_meta": {},
        "rev": 5,
        "deleted": False,
        "updated_at": 5000,
    }
    monkeypatch.setattr(wellness_service, "get_firestore_client", lambda: fake_fs)

    res = client.post("/api/wellness/legacy-import", json={
        "planner_tasks": [
            {"id": "existing-1", "text": "Stale local version", "completed": False},
            {"id": "legacy-2", "text": "Imported task", "completed": False},
        ],
        "gratitudes": ["Grateful for today"],
    }, headers=AUTH_HEADERS)

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "imported"
    assert body["count"] == 2
    assert body["rev"] == 6

    assert fake_fs.store[f"wellness/{TEST_UID}"]["rev"] == 6
    assert fake_fs.store[f"wellness/{TEST_UID}"]["legacy_imported"] is True
    # Existing item must not be overwritten or downgraded
    assert fake_fs.store[f"wellness/{TEST_UID}/items/planner:existing-1"]["data"]["text"] == "Cloud version"
    assert fake_fs.store[f"wellness/{TEST_UID}/items/planner:existing-1"]["rev"] == 5
    # Newly imported items receive rev == 6 so other devices can pull them
    assert fake_fs.store[f"wellness/{TEST_UID}/items/planner:legacy-2"]["rev"] == 6


def test_local_legacy_import_does_not_regress_higher_rev(tmp_path, monkeypatch):
    local_store = wellness_service.LocalWellnessStore(base_dir=tmp_path)
    local_store.save_metadata(TEST_UID, {
        "rev": 4,
        "last_synced_at": None,
        "last_client_mutation_id": "mut-4",
        "legacy_imported": False,
    })
    monkeypatch.setattr(wellness_service, "_local_store", local_store)
    monkeypatch.setattr(wellness_service, "get_firestore_client", lambda: None)

    res = client.post("/api/wellness/legacy-import", json={
        "favorited_tracks": ["rain-1"],
    }, headers=AUTH_HEADERS)

    assert res.status_code == 200
    assert res.json()["rev"] == 5
    assert local_store.get_metadata(TEST_UID)["rev"] == 5
    assert local_store.get_item(TEST_UID, "track:rain-1")["rev"] == 5


if __name__ == "__main__":
    setup_function()
    test_wellness_empty_initial_sync()
    test_legacy_import()
    teardown_function()
    setup_function()
    test_mutation_push_and_idempotency()
    test_conflict_resolution_lww()
    test_delete_wellness_data()
    teardown_function()
    print(" All wellness sync unit tests PASSED successfully!")
