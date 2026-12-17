"""
Real, live performance benchmark against a running instance of this backend
(no mocking) — measures the "Performance" row of README.md's Evaluation
Metrics section: API response time, pipeline execution time, and LLM
inference speed, on this machine's actual hardware.

This is a single-machine, low-concurrency local measurement, not a load
test — see tests/locustfile.py (run via `locust -f tests/locustfile.py`,
separately, not part of this script or the pytest suite) for concurrent-user
load testing.

Requires the backend already running at BASE_URL (see DEPLOYMENT/README).

Run: venv\\Scripts\\python.exe scripts\\benchmark_performance.py
"""
import time
import statistics
import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"
RESUME_PATH = "uploads/1_cv.pdf"

def timed(fn, reps=1):
    durations = []
    result = None
    for _ in range(reps):
        t0 = time.perf_counter()
        result = fn()
        durations.append(time.perf_counter() - t0)
    return result, durations

def report(name, durations):
    if len(durations) == 1:
        print(f"{name:32s} n=1    {durations[0]:6.2f}s")
    else:
        print(f"{name:32s} n={len(durations)}  mean={statistics.mean(durations):6.2f}s  "
              f"median={statistics.median(durations):6.2f}s  "
              f"min={min(durations):6.2f}s  max={max(durations):6.2f}s")

def main():
    email = f"benchmark_{int(time.time())}@ncit.edu.np"
    session = requests.Session()

    print("=" * 78)
    print(f"PERFORMANCE BENCHMARK — {BASE_URL}")
    print("=" * 78)

    # ── Fast baseline endpoints (no LLM, no agent pipeline) ──────────────
    _, health_durations = timed(lambda: session.get(f"{BASE_URL.replace('/api/v1', '')}/health"), reps=5)
    report("GET /health", health_durations)

    session.post(f"{BASE_URL}/auth/register", json={
        "full_name": "Benchmark User", "email": email, "password": "benchmark1234"
    })
    login_resp, login_durations = timed(lambda: session.post(f"{BASE_URL}/auth/login", json={
        "email": email, "password": "benchmark1234"
    }), reps=3)
    report("POST /auth/login", login_durations)
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    _, myresumes_durations = timed(lambda: session.get(f"{BASE_URL}/resume/my-resumes", headers=headers), reps=5)
    report("GET /resume/my-resumes", myresumes_durations)

    # ── Full pipeline: parse + profile (real LLM narrative generation) ───
    def upload():
        with open(RESUME_PATH, "rb") as f:
            return session.post(f"{BASE_URL}/resume/upload", headers=headers,
                                 files={"file": ("resume.pdf", f, "application/pdf")})
    upload_resp, upload_durations = timed(upload, reps=3)
    report("POST /resume/upload (full pipeline)", upload_durations)
    result_id = upload_resp.json()["result_id"]

    # ── Downstream agent endpoints (n=1 each — real LLM calls, kept to
    #    one rep to bound total benchmark time; still real, executed timing) ──
    _, critique_durations = timed(lambda: session.post(f"{BASE_URL}/resume/critique", headers=headers,
        json={"result_id": result_id, "job_description": ""}), reps=1)
    report("POST /resume/critique", critique_durations)

    _, recommend_durations = timed(lambda: session.post(f"{BASE_URL}/resume/recommend", headers=headers,
        json={"result_id": result_id}), reps=1)
    report("POST /resume/recommend", recommend_durations)

    _, prep_durations = timed(lambda: session.post(f"{BASE_URL}/resume/interview-prep", headers=headers,
        json={"result_id": result_id, "job_description": ""}), reps=1)
    report("POST /resume/interview-prep", prep_durations)

    _, chat_durations = timed(lambda: session.post(f"{BASE_URL}/chatbot/chat", headers=headers,
        json={"result_id": result_id, "message": "What's my strongest skill?", "history": []}), reps=1)
    report("POST /chatbot/chat (LLM inference)", chat_durations)

    print("\nAll timings are wall-clock, single-machine, single-request-at-a-time.")

if __name__ == "__main__":
    main()
