from collections import defaultdict, deque

import pytest

class TestAuth:
    """Test home page and authentication routes."""
    
    def test_index_loads(self, client):
        """Test home page loads."""
        res = client.get("/")
        assert res.status_code == 200
        assert b"Staff Login" in res.data

    def test_password_autocomplete_is_off(self, client):
        """Login must not offer to store the staff password in the browser."""
        res = client.get("/")
        assert res.status_code == 200
        assert b'<form method="POST" action="/login" autocomplete="off">' in res.data
        assert (
            b'<input type="password" name="password" placeholder="Enter password" autocomplete="off" required>'
            in res.data
        )

    @pytest.mark.parametrize("password, expected_redirect, expect_error", [
        ("test-password", "/dashboard", False),
        ("wrong-password", "/", True),
        ("", "/", True),
    ])
    def test_login(self, client, password, expected_redirect, expect_error):
        """Test moderator login with various inputs."""
        res = client.post("/login", data={"password": password})
        assert res.status_code == 302
        assert res.location == expected_redirect
        if expect_error:
            res = client.get(res.location)
            assert res.status_code == 200
            assert b"Invalid password" in res.data
            assert b"Invalid password" not in client.get("/").data

    def test_login_success_grants_access(self, client):
        """Test successful login allows dashboard access."""
        res = client.post("/login", data={"password": "test-password"})
        assert res.status_code == 302
        assert res.location.endswith("/dashboard")
        
        # Follow-up: Session should persist
        res = client.get("/dashboard")
        assert res.status_code == 200
        assert b"Moderator Dashboard" in res.data  # Adjust to actual content

    def test_dashboard_requires_auth(self, client):
        """Test dashboard redirects unauthorized users."""
        res = client.get("/dashboard")
        assert res.status_code == 302
        assert res.location.endswith("/")  # Redirect to index/login

    def test_invalid_post_data(self, client):
        """Test login with missing or malformed data."""
        res = client.post("/login", data={})  # No password
        assert res.status_code == 302
        assert res.location == "/"
        res = client.get(res.location)
        assert res.status_code == 200
        assert b"Invalid password" in res.data

    @pytest.mark.parametrize("role,password", [
        ("moderator", "test-password"),
        ("auditor", "test-auditor-password"),
    ])
    def test_rate_limited_login_displays_error(self, monkeypatch, role, password):
        import app as app_module

        monkeypatch.setattr(app_module, "IS_TESTING", False)
        monkeypatch.setattr(app_module, "_rate_hits", defaultdict(deque))
        monkeypatch.setitem(app_module.app.config, "TESTING", True)
        monkeypatch.setitem(app_module.app.config, "SECRET_KEY", "test-secret-key")
        with app_module.app.test_client() as client:
            for attempt in range(app_module.LOGIN_RATE_LIMIT):
                res = client.post("/login", data={"role": role, "password": "wrong"})
                assert res.status_code == 302
                if attempt < app_module.LOGIN_RATE_LIMIT - 1:
                    client.get(res.location)

            res = client.post("/login", data={"role": role, "password": password})
            assert res.status_code == 429
            assert "Location" not in res.headers
            assert b"Too many login attempts" in res.data
            assert b"Invalid password" not in res.data
            assert f'<option value="{role}" selected>'.encode() in res.data
            assert b"Invalid password" not in client.get("/").data