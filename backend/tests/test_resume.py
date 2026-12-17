import pytest
import os
from app.constants import API_V1_PREFIX

class TestGuestEndpoints:

    def test_guest_analyze_no_file(self, client):
        response = client.post(f"{API_V1_PREFIX}/guest/analyze")
        assert response.status_code == 422

    def test_guest_analyze_wrong_file_type(self, client):
        response = client.post(
            f"{API_V1_PREFIX}/guest/analyze",
            files={"file": ("test.txt", b"hello world", "text/plain")}
        )
        assert response.status_code == 400
        assert "PDF" in response.json()["detail"]

    def test_guest_chat(self, client):
        response = client.post(
            f"{API_V1_PREFIX}/chatbot/guest/chat",
            json={"message": "How can I improve my resume?"}
        )
        assert response.status_code == 200
        assert "message" in response.json()
        assert "note" in response.json()

class TestResumeEndpoints:

    def test_upload_without_auth(self, client):
        response = client.post(f"{API_V1_PREFIX}/resume/upload")
        assert response.status_code == 401

    def test_upload_wrong_file_type(self, client, auth_headers):
        response = client.post(
            f"{API_V1_PREFIX}/resume/upload",
            headers=auth_headers,
            files={"file": ("test.txt", b"hello world", "text/plain")}
        )
        assert response.status_code == 400

    def test_get_results_not_found(self, client, auth_headers):
        response = client.get(
            f"{API_V1_PREFIX}/resume/results/99999",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_critique_not_found(self, client, auth_headers):
        response = client.post(
            f"{API_V1_PREFIX}/resume/critique",
            headers=auth_headers,
            json={
                "result_id": 99999,
                "job_description": "Python developer needed"
            }
        )
        assert response.status_code == 404

    def test_recommend_not_found(self, client, auth_headers):
        response = client.post(
            f"{API_V1_PREFIX}/resume/recommend",
            headers=auth_headers,
            json={"result_id": 99999}
        )
        assert response.status_code == 404

    def test_my_resumes_pagination(self, client, auth_headers):
        response = client.get(
            f"{API_V1_PREFIX}/resume/my-resumes?page=1&page_size=5",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "page" in data
        assert "total" in data
        assert "total_pages" in data
        assert "resumes" in data
        assert data["page"] == 1
        assert data["page_size"] == 5

    def test_my_resumes_without_auth(self, client):
        response = client.get(f"{API_V1_PREFIX}/resume/my-resumes")
        assert response.status_code == 401

class TestHealthEndpoint:

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "ollama" in data

    def test_root_endpoint(self, client):
        response = client.get("/")
        assert response.status_code == 200
        # With a built frontend (frontend/dist) "/" is the app itself; without
        # one it is a small JSON pointer to the API docs.
        if response.headers["content-type"].startswith("text/html"):
            assert '<div id="root"' in response.text
        else:
            data = response.json()
            assert "version" in data
            assert "docs" in data

    def test_site_settings_are_public(self, client):
        response = client.get("/api/v1/site")
        assert response.status_code == 200
        data = response.json()
        assert {"show_team", "team_title", "team_subtitle", "team"} <= data.keys()

    def test_team_photo_rejects_non_images(self, client):
        response = client.post(
            "/api/v1/site/team/photo",
            files={"file": ("x.jpg", b"<?php echo 1;", "image/jpeg")},
        )
        assert response.status_code == 400
