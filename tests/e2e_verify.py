#!/usr/bin/env python3
"""
End-to-end verification script for CS2 AI Coach backend.

Starts the FastAPI server, uploads a test demo, calls the analyze endpoint,
and verifies the response structure. Outputs PASS/FAIL report.

Usage:
    python3 tests/e2e_verify.py [--port 8765] [--demo-path /path/to/test.dem]

Requirements:
    - FastAPI and uvicorn installed
    - Optionally a real .dem file for full integration test
"""

import argparse
import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "cs2-ai-coach"))

DEFAULT_PORT = 8765
STARTUP_TIMEOUT = 15  # seconds


class E2EResult:
    """Single test result."""
    def __init__(self, name: str, passed: bool, detail: str = ""):
        self.name = name
        self.passed = passed
        self.detail = detail


def run_tests(port: int, demo_path: str | None) -> list[E2EResult]:
    """Run all E2E tests against the running server."""
    results = []
    base = f"http://127.0.0.1:{port}"

    with httpx.Client(timeout=30.0) as client:
        # 1. Health check
        try:
            resp = client.get(f"{base}/api/health")
            passed = resp.status_code == 200 and resp.json().get("status") == "ok"
            results.append(E2EResult("GET /api/health", passed,
                                     f"status={resp.status_code} body={resp.text[:100]}"))
        except Exception as e:
            results.append(E2EResult("GET /api/health", False, str(e)))

        # 2. Config save
        try:
            resp = client.post(f"{base}/api/config", json={
                "apiKey": "sk-test-e2e",
                "baseUrl": "http://fake.test/v1",
                "modelId": "test-model",
            })
            passed = resp.status_code == 200 and resp.json().get("success") is True
            results.append(E2EResult("POST /api/config", passed,
                                     f"status={resp.status_code}"))
        except Exception as e:
            results.append(E2EResult("POST /api/config", False, str(e)))

        # 3. Config load
        try:
            resp = client.get(f"{base}/api/config")
            body = resp.json()
            passed = (resp.status_code == 200
                      and body.get("apiKey") == "***"
                      and body.get("modelId") == "test-model")
            results.append(E2EResult("GET /api/config", passed,
                                     f"status={resp.status_code}"))
        except Exception as e:
            results.append(E2EResult("GET /api/config", False, str(e)))

        # 4. Config save without API key (should fail)
        try:
            resp = client.post(f"{base}/api/config", json={
                "apiKey": "", "baseUrl": "http://x", "modelId": "m",
            })
            passed = resp.status_code == 400
            results.append(E2EResult("POST /api/config (no key → 400)", passed,
                                     f"status={resp.status_code}"))
        except Exception as e:
            results.append(E2EResult("POST /api/config (no key → 400)", False, str(e)))

        # 5. Upload non-.dem file (should fail)
        try:
            resp = client.post(f"{base}/api/upload",
                               files={"file": ("test.txt", b"hello", "text/plain")})
            passed = resp.status_code == 400
            results.append(E2EResult("POST /api/upload (bad ext → 400)", passed,
                                     f"status={resp.status_code}"))
        except Exception as e:
            results.append(E2EResult("POST /api/upload (bad ext → 400)", False, str(e)))

        # 6. Analyze without upload (should fail)
        try:
            resp = client.post(f"{base}/api/analyze",
                               json={"file_id": "nonexistent"})
            passed = resp.status_code == 400
            results.append(E2EResult("POST /api/analyze (bad file_id → 400)", passed,
                                     f"status={resp.status_code}"))
        except Exception as e:
            results.append(E2EResult("POST /api/analyze (bad file_id → 400)", False, str(e)))

        # 7. Upload a .dem file (if path provided)
        file_id = None
        if demo_path and Path(demo_path).exists():
            try:
                with open(demo_path, "rb") as f:
                    dem_bytes = f.read()
                resp = client.post(
                    f"{base}/api/upload",
                    files={"file": (Path(demo_path).name, dem_bytes, "application/octet-stream")},
                )
                passed = resp.status_code == 200 and "file_id" in resp.json()
                if passed:
                    file_id = resp.json()["file_id"]
                results.append(E2EResult("POST /api/upload (real .dem)", passed,
                                         f"status={resp.status_code} file_id={file_id}"))
            except Exception as e:
                results.append(E2EResult("POST /api/upload (real .dem)", False, str(e)))
        else:
            results.append(E2EResult("POST /api/upload (real .dem)", True,
                                     "SKIPPED — no --demo-path provided"))

        # 8. Analyze (will fail at LLM call, but tests the flow)
        if file_id:
            try:
                resp = client.post(f"{base}/api/analyze",
                                   json={"file_id": file_id})
                # We expect 500 because the LLM API is fake
                # But the flow should get past file_id validation
                passed = resp.status_code == 500 and "failed" in resp.json().get("detail", "").lower()
                results.append(E2EResult("POST /api/analyze (flow test)", passed,
                                         f"status={resp.status_code}"))
            except Exception as e:
                results.append(E2EResult("POST /api/analyze (flow test)", False, str(e)))

    return results


def main():
    parser = argparse.ArgumentParser(description="E2E verification for CS2 AI Coach")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Server port")
    parser.add_argument("--demo-path", type=str, default=None, help="Path to a .dem file for upload test")
    args = parser.parse_args()

    print(f"=== CS2 AI Coach E2E Verification (port {args.port}) ===\n")

    # Start the server
    server_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "127.0.0.1", "--port", str(args.port)],
        cwd=str(PROJECT_ROOT / "cs2-ai-coach"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "PYTHONPATH": f"{PROJECT_ROOT}:{PROJECT_ROOT / 'cs2-ai-coach'}"},
    )

    # Wait for server to be ready
    print("Starting server...")
    ready = False
    deadline = time.time() + STARTUP_TIMEOUT
    while time.time() < deadline:
        try:
            with httpx.Client(timeout=2.0) as c:
                r = c.get(f"http://127.0.0.1:{args.port}/api/health")
                if r.status_code == 200:
                    ready = True
                    break
        except Exception:
            pass
        time.sleep(0.5)

    if not ready:
        print("ERROR: Server failed to start within timeout")
        server_proc.kill()
        sys.exit(1)

    print("Server ready.\n")

    # Run tests
    results = run_tests(args.port, args.demo_path)

    # Shutdown server
    server_proc.send_signal(signal.SIGTERM)
    server_proc.wait(timeout=5)

    # Report
    print("=" * 60)
    print("TEST RESULTS")
    print("=" * 60)
    passed = 0
    failed = 0
    for r in results:
        status = "PASS ✓" if r.passed else "FAIL ✗"
        print(f"  [{status}] {r.name}")
        if r.detail:
            print(f"         {r.detail}")
        if r.passed:
            passed += 1
        else:
            failed += 1

    print("=" * 60)
    total = passed + failed
    print(f"Total: {total}  Passed: {passed}  Failed: {failed}")
    print("=" * 60)

    if failed > 0:
        print("\nOVERALL: FAIL")
        sys.exit(1)
    else:
        print("\nOVERALL: PASS")
        sys.exit(0)


if __name__ == "__main__":
    main()
