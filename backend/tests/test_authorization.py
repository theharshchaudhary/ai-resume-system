import pytest
from app.constants import API_V1_PREFIX, MAX_LOGIN_ATTEMPTS

def _register_and_login(client, email: str, password: str = "test1234"):
    client.post(f"{API_V1_PREFIX}/auth/register", json={
        "full_name": "IDOR Test User",
        "email": email,
        "password": password
    })
    resp = client.post(f"{API_V1_PREFIX}/auth/login", json={"email": email, "password": password})
    return resp.json()

class TestCrossUserAuthorization:
    """A resume/result belonging to one user must never be reachable by another,
    even with a valid token — this is the IDOR fix under test."""

    @pytest.fixture(scope="class")
    def owner_result_id(self, client, sample_pdf_path):
        tokens = _register_and_login(client, "idor.owner@ncit.edu.np")
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        with open(sample_pdf_path, "rb") as f:
            response = client.post(
                f"{API_V1_PREFIX}/resume/upload",
                headers=headers,
                files={"file": ("cv.pdf", f, "application/pdf")}
            )
        assert response.status_code == 200
        return response.json()["result_id"], headers

    @pytest.fixture(scope="class")
    def intruder_headers(self, client):
        tokens = _register_and_login(client, "idor.intruder@ncit.edu.np")
        return {"Authorization": f"Bearer {tokens['access_token']}"}

    def test_owner_can_read_own_result(self, client, owner_result_id):
        result_id, owner_headers = owner_result_id
        response = client.get(f"{API_V1_PREFIX}/resume/results/{result_id}", headers=owner_headers)
        assert response.status_code == 200
        assert response.json()["result_id"] == result_id

    def test_intruder_cannot_read_others_result(self, client, owner_result_id, intruder_headers):
        result_id, _ = owner_result_id
        response = client.get(f"{API_V1_PREFIX}/resume/results/{result_id}", headers=intruder_headers)
        assert response.status_code == 404

    def test_intruder_cannot_critique_others_result(self, client, owner_result_id, intruder_headers):
        result_id, _ = owner_result_id
        response = client.post(
            f"{API_V1_PREFIX}/resume/critique",
            headers=intruder_headers,
            json={"result_id": result_id, "job_description": "Software Engineer"}
        )
        assert response.status_code == 404

    def test_intruder_cannot_recommend_for_others_result(self, client, owner_result_id, intruder_headers):
        result_id, _ = owner_result_id
        response = client.post(
            f"{API_V1_PREFIX}/resume/recommend",
            headers=intruder_headers,
            json={"result_id": result_id}
        )
        assert response.status_code == 404

    def test_intruder_cannot_chat_about_others_result(self, client, owner_result_id, intruder_headers):
        result_id, _ = owner_result_id
        response = client.post(
            f"{API_V1_PREFIX}/chatbot/chat",
            headers=intruder_headers,
            json={"result_id": result_id, "message": "What's my score?"}
        )
        assert response.status_code == 404

class TestRefreshTokenSecurity:

    def test_refresh_token_rejected_as_access_token(self, client):
        tokens = _register_and_login(client, "token.typecheck@ncit.edu.np")
        response = client.get(
            f"{API_V1_PREFIX}/resume/my-resumes",
            headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
        )
        assert response.status_code == 401

    def test_refresh_rotates_and_old_token_is_rejected(self, client):
        tokens = _register_and_login(client, "token.rotation@ncit.edu.np")
        old_refresh = tokens["refresh_token"]

        rotated = client.post(f"{API_V1_PREFIX}/auth/refresh", json={"refresh_token": old_refresh})
        assert rotated.status_code == 200
        new_refresh = rotated.json()["refresh_token"]
        assert new_refresh != old_refresh

        reuse = client.post(f"{API_V1_PREFIX}/auth/refresh", json={"refresh_token": old_refresh})
        assert reuse.status_code == 401

        still_valid = client.post(f"{API_V1_PREFIX}/auth/refresh", json={"refresh_token": new_refresh})
        assert still_valid.status_code == 200

    def test_logout_revokes_refresh_token(self, client):
        tokens = _register_and_login(client, "token.logout@ncit.edu.np")
        refresh_token = tokens["refresh_token"]

        logout = client.post(f"{API_V1_PREFIX}/auth/logout", json={"refresh_token": refresh_token})
        assert logout.status_code == 200

        reuse = client.post(f"{API_V1_PREFIX}/auth/refresh", json={"refresh_token": refresh_token})
        assert reuse.status_code == 401

class TestBruteForceLockout:

    def test_account_locks_after_max_failed_attempts(self, client):
        email = "lockout.victim@ncit.edu.np"
        client.post(f"{API_V1_PREFIX}/auth/register", json={
            "full_name": "Lockout Victim", "email": email, "password": "correctpass"
        })

        for _ in range(MAX_LOGIN_ATTEMPTS):
            resp = client.post(f"{API_V1_PREFIX}/auth/login", json={"email": email, "password": "wrongpass"})
            assert resp.status_code == 401

        # Even the correct password is now rejected while locked
        resp = client.post(f"{API_V1_PREFIX}/auth/login", json={"email": email, "password": "correctpass"})
        assert resp.status_code == 401

    def test_nonexistent_email_does_not_error(self, client):
        resp = client.post(f"{API_V1_PREFIX}/auth/login", json={
            "email": "definitely.not.registered@ncit.edu.np", "password": "whatever"
        })
        assert resp.status_code == 401
