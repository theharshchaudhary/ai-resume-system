from locust import HttpUser, task, between
import random
import string

class ResumeSystemUser(HttpUser):
    wait_time = between(1, 3)
    token = None

    def on_start(self):
        # Generate unique email
        random_str = ''.join(random.choices(string.ascii_lowercase, k=8))
        self.email = f"loadtest_{random_str}@ncit.edu.np"

        # Register
        self.client.post("/api/v1/auth/register", json={
            "full_name": "Load Test User",
            "email": self.email,
            "password": "test1234"
        })

        # Login
        response = self.client.post("/api/v1/auth/login", json={
            "email": self.email,
            "password": "test1234"
        })
        if response.status_code == 200:
            self.token = response.json()["access_token"]

    def get_headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def health_check(self):
        self.client.get("/health")

    @task(2)
    def root_check(self):
        self.client.get("/")

    @task(2)
    def get_profile(self):
        if self.token:
            self.client.get(
                "/api/v1/auth/profile",
                headers=self.get_headers()
            )

    @task(1)
    def get_my_resumes(self):
        if self.token:
            self.client.get(
                "/api/v1/resume/my-resumes",
                headers=self.get_headers()
            )

    @task(1)
    def guest_chat(self):
        self.client.post(
            "/api/v1/chatbot/guest/chat",
            json={"message": "How can I improve my resume?"}
        )