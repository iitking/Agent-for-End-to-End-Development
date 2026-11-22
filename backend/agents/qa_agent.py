import json
import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager
from backend.tools.test_runner import TestRunner

logger = logging.getLogger("agents.qa")


class QAAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="qa_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Executing Quality Assurance & Test suite for: %s", task_input.project_name)

        # 1. Ensure comprehensive tests exist
        if not file_manager.file_exists("tests/test_tasks.py"):
            test_code = '''import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.task_store import task_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_store():
    task_store.clear()
    yield
    task_store.clear()


def test_create_task_success():
    payload = {"title": "Ship MVP", "description": "Deliver agent system", "status": "in_progress"}
    response = client.post("/api/v1/tasks", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Ship MVP"
    assert data["status"] == "in_progress"
    assert "id" in data


def test_list_tasks_and_filtering():
    client.post("/api/v1/tasks", json={"title": "Task A", "status": "pending"})
    client.post("/api/v1/tasks", json={"title": "Task B", "status": "completed"})

    # Fetch all
    all_res = client.get("/api/v1/tasks")
    assert all_res.status_code == 200
    assert len(all_res.json()) == 2

    # Filter completed
    filtered = client.get("/api/v1/tasks?status=completed")
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["title"] == "Task B"


def test_get_and_delete_task():
    create_res = client.post("/api/v1/tasks", json={"title": "Temporary Task"})
    task_id = create_res.json()["id"]

    get_res = client.get(f"/api/v1/tasks/{task_id}")
    assert get_res.status_code == 200

    del_res = client.delete(f"/api/v1/tasks/{task_id}")
    assert del_res.status_code == 204

    # Verify 404
    post_del = client.get(f"/api/v1/tasks/{task_id}")
    assert post_del.status_code == 404
'''
            file_manager.write_file("tests/test_tasks.py", test_code)

        # 2. Run test runner
        test_runner = TestRunner(file_manager.workspace_root, command_runner)
        report = test_runner.run_tests()

        # Write test report artifact
        file_manager.write_file("test_report.json", json.dumps(report.to_dict(), indent=2))

        status_str = "completed" if report.passed else "failed"
        blockers = report.failure_details if not report.passed else []

        summary = (
            f"Executed test suite: {report.passed_tests} passed, {report.failed_tests} failed, "
            f"{report.skipped_tests} skipped (Duration: {report.duration_seconds}s)."
        )

        return AgentResult(
            task_id=task_input.task_id,
            status=status_str,
            summary=summary,
            files_changed=["test_report.json", "tests/test_tasks.py"],
            checks_run=[report.command],
            blockers=blockers,
            metadata={"test_report": report.to_dict()},
        )
