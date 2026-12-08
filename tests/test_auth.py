import pytest

class TestAuth:
    """Test home page and authentication routes."""
    
    def test_index_loads(self, client):
        """Test home page loads."""
        res = client.get("/")
        assert res.status_code == 200
        assert b"Staff Login" in res.data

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