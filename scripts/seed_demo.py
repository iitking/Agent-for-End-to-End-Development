#!/usr/bin/env python3
import time
import httpx

API_BASE = "http://127.0.0.1:8000"


def run_demo():
    print(f"Connecting to Agent Platform at {API_BASE}...")
    with httpx.Client(base_url=API_BASE, timeout=30.0) as client:
        # Check health
        try:
            h = client.get("/health").json()
            print(f"Health check: {h}")
        except Exception as e:
            print(f"Could not connect to {API_BASE}: {e}")
            print("Please ensure the backend is running (`./scripts/run_local.sh`).")
            return

        # Create project
        payload = {
            "name": "TaskFlow Demo Service",
            "prompt": "Build a task management service with user registration, task creation, editing, deletion, status filters, in-memory persistence, and automated tests.",
            "template": "fastapi-starter",
            "auto_repair": True,
        }

        print("\nSubmitting project generation request...")
        resp = client.post("/api/v1/projects", json=payload)
        resp.raise_for_status()
        data = resp.json()
        project_id = data["project_id"]
        print(f"Project accepted! ID: {project_id}")

        # Poll status
        print("Polling execution pipeline progress...")
        last_status = None
        for _ in range(60):
            p = client.get(f"/api/v1/projects/{project_id}").json()
            status = p["status"]
            if status != last_status:
                print(f"  -> State transition: {status}")
                last_status = status

            if status in ("COMPLETED", "FAILED", "CANCELLED"):
                print(f"\nPipeline finished with status: {status}")
                if p.get("final_report"):
                    qc = p["final_report"]["quality_checks"]
                    print(f"Quality checks: {qc}")
                    print(f"Artifacts: {len(p['final_report']['artifacts'])} files created")
                break
            time.sleep(1.5)


if __name__ == "__main__":
    run_demo()
