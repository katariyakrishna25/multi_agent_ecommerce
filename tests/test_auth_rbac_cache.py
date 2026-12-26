from fastapi.testclient import TestClient
from main import app
import backend.cache as cache_mod

client = TestClient(app)


def _login(email: str, password: str):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )


def test_bad_login_returns_401():
    res = _login("admin@store.local", "wrong-password")
    assert res.status_code == 401


def test_customer_cannot_access_admin_audit_logs():
    login_res = _login("customer@store.local", "Customer@123")
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    res = client.get(
        "/api/admin/audit-logs?limit=3",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403


def test_admin_can_access_audit_logs():
    login_res = _login("admin@store.local", "Admin@123")
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    res = client.get(
        "/api/admin/audit-logs?limit=3",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200


def test_query_cache_invalidate_all(monkeypatch):
    monkeypatch.setattr(cache_mod, "is_cacheable_question", lambda q, r: True)
    cache = cache_mod.get_cache()
    question = "what is the return policy for trousers"
    role = "customer"

    cache.set(question, role, "7-day return available", "support_agent")
    cached = cache.get(question, role)
    assert cached is not None
    assert cached["cache_hit"] is True

    cache.invalidate_all()
    assert cache.get(question, role) is None
