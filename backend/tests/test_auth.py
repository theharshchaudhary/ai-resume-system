import pytest
from app.constants import API_V1_PREFIX

class TestAuth:

    def test_register_success(self, client):
        response = client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Harsh Chaudhary",
            "email": "harsh.test@ncit.edu.np",
            "password": "test1234"
        })
        assert response.status_code == 200
        data = response.json()
        assert "user_id" in data
        assert data["message"] == "User registered successfully"

    def test_register_duplicate_email(self, client):
        # Register first time
        client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Test User",
            "email": "duplicate@ncit.edu.np",
            "password": "test1234"
        })
        # Register again with same email
        response = client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Test User 2",
            "email": "duplicate@ncit.edu.np",
            "password": "test1234"
        })
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_register_short_password(self, client):
        response = client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Test User",
            "email": "shortpass@ncit.edu.np",
            "password": "123"
        })
        assert response.status_code == 400

    def test_login_success(self, client):
        client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Login Test",
            "email": "login@ncit.edu.np",
            "password": "test1234"
        })
        response = client.post(f"{API_V1_PREFIX}/auth/login", json={
            "email": "login@ncit.edu.np",
            "password": "test1234"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        response = client.post(f"{API_V1_PREFIX}/auth/login", json={
            "email": "login@ncit.edu.np",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        assert "Invalid" in response.json()["detail"]

    def test_login_nonexistent_email(self, client):
        response = client.post(f"{API_V1_PREFIX}/auth/login", json={
            "email": "nobody@ncit.edu.np",
            "password": "test1234"
        })
        assert response.status_code == 401

    def test_get_profile(self, client, auth_headers):
        response = client.get(
            f"{API_V1_PREFIX}/auth/profile",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "email" in data
        assert "full_name" in data

    def test_update_profile(self, client, auth_headers):
        response = client.put(
            f"{API_V1_PREFIX}/auth/profile",
            headers=auth_headers,
            json={
                "full_name": "Updated Name",
                "bio": "Software Engineering student at NCIT",
                "target_job": "AI Engineer",
                "location": "Kathmandu, Nepal"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["profile"]["full_name"] == "Updated Name"
        assert data["profile"]["target_job"] == "AI Engineer"

    def test_refresh_token(self, client):
        # Login to get refresh token
        client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Refresh Test",
            "email": "refresh@ncit.edu.np",
            "password": "test1234"
        })
        login_response = client.post(f"{API_V1_PREFIX}/auth/login", json={
            "email": "refresh@ncit.edu.np",
            "password": "test1234"
        })
        refresh_token = login_response.json()["refresh_token"]

        # Use refresh token
        response = client.post(f"{API_V1_PREFIX}/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_invalid_token(self, client):
        response = client.get(
            f"{API_V1_PREFIX}/auth/profile",
            headers={"Authorization": "Bearer invalidtoken123"}
        )
        assert response.status_code == 401

    def test_missing_token(self, client):
        response = client.get(f"{API_V1_PREFIX}/auth/profile")
        assert response.status_code == 401