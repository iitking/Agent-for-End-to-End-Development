from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.orchestrator.state import state_manager
from backend.orchestrator.workflow import WorkflowOrchestrator
from backend.schemas.agent_contract import AgentResult
from backend.schemas.project import ProjectStatus


def _make_agent_result(task_id: str, status: str = "completed") -> AgentResult:
    return AgentResult(
        task_id=task_id,
        status=status,
        summary=f"Agent completed work for task {task_id}",
        files_changed=[],
        checks_run=[],
        blockers=[],
        metadata={
            "plan": {"tasks": []},
            "test_report": {"passed": True, "passed_tests": 3, "failed_tests": 0,
                            "skipped_tests": 0, "exit_code": 0, "duration_seconds": 0.5,
                            "command": "pytest tests/", "failure_details": []},
        },
    )


def test_state_manager_create_and_retrieve():
    """StateManager creates projects and returns them by ID."""
    record = state_manager.create_project(
        project_id="sm-test-01",
        name="State Test",
        prompt="Check state manager CRUD",
        template="fastapi-starter",
        workspace_dir="/tmp/sm-test-01",
    )
    assert record.project_id == "sm-test-01"
    assert record.status == ProjectStatus.CREATED

    fetched = state_manager.get_project("sm-test-01")
    assert fetched is not None
    assert fetched.name == "State Test"


def test_state_manager_list_projects():
    """List returns all previously created projects."""
    state_manager.create_project(
        project_id="sm-list-01",
        name="List Test A",
        prompt="...",
        template="fastapi-starter",
        workspace_dir="/tmp/sm-list-01",
    )
    state_manager.create_project(
        project_id="sm-list-02",
        name="List Test B",
        prompt="...",
        template="fastapi-starter",
        workspace_dir="/tmp/sm-list-02",
    )
    projects = state_manager.list_projects()
    ids = [p.project_id for p in projects]
    assert "sm-list-01" in ids
    assert "sm-list-02" in ids


def test_orchestrator_init():
    """WorkflowOrchestrator instantiates all agents without error."""
    orch = WorkflowOrchestrator()
    assert orch.req_agent is not None
    assert orch.planner_agent is not None
    assert orch.arch_agent is not None
    assert orch.db_agent is not None
    assert orch.be_agent is not None
    assert orch.fe_agent is not None
    assert orch.qa_agent is not None
    assert orch.debugger_agent is not None
    assert orch.doc_agent is not None
    assert orch.devops_agent is not None


def test_pipeline_runs_to_completion_with_stubbed_agents(tmp_path: Path):
    """Full pipeline executes all stages and completes when all agents succeed."""
    workspace = tmp_path / "stub_proj"
    workspace.mkdir()

    record = state_manager.create_project(
        project_id="pipeline-integration-01",
        name="Integration Pipeline Project",
        prompt="Build a task manager",
        template="fastapi-starter",
        workspace_dir=str(workspace),
        max_repair_attempts=1,
    )

    orch = WorkflowOrchestrator()

    agent_names = [
        "req_agent", "planner_agent", "arch_agent", "db_agent",
        "be_agent", "fe_agent", "qa_agent", "doc_agent", "devops_agent",
    ]

    patched_agents = {}
    for name in agent_names:
        m = MagicMock()
        m.execute.return_value = _make_agent_result(name)
        patched_agents[name] = m

    with patch.object(orch, "req_agent", patched_agents["req_agent"]), \
         patch.object(orch, "planner_agent", patched_agents["planner_agent"]), \
         patch.object(orch, "arch_agent", patched_agents["arch_agent"]), \
         patch.object(orch, "db_agent", patched_agents["db_agent"]), \
         patch.object(orch, "be_agent", patched_agents["be_agent"]), \
         patch.object(orch, "fe_agent", patched_agents["fe_agent"]), \
         patch.object(orch, "qa_agent", patched_agents["qa_agent"]), \
         patch.object(orch, "doc_agent", patched_agents["doc_agent"]), \
         patch.object(orch, "devops_agent", patched_agents["devops_agent"]), \
         patch.object(orch, "_scaffold_template", return_value=None):

        # Write a fake test_report.json so final assembly succeeds
        (workspace / "test_report.json").write_text(
            '{"passed": true, "passed_tests": 3, "failed_tests": 0, '
            '"skipped_tests": 0, "exit_code": 0, "duration_seconds": 0.4, '
            '"command": "pytest tests/", "failure_details": []}'
        )

        orch.execute_pipeline(record)

    assert record.status == ProjectStatus.COMPLETED
    assert record.final_report is not None
    assert record.final_report.status == ProjectStatus.COMPLETED
    assert len(record.final_report.quality_checks) > 0
    assert record.final_report.quality_checks[0].passed is True


def test_pipeline_cancelled_before_start(tmp_path: Path):
    """If a project is cancelled before pipeline starts, it exits gracefully."""
    workspace = tmp_path / "cancelled_proj"
    workspace.mkdir()

    record = state_manager.create_project(
        project_id="cancel-01",
        name="Cancelled Project",
        prompt="...",
        template="fastapi-starter",
        workspace_dir=str(workspace),
    )
    record.cancelled = True

    orch = WorkflowOrchestrator()
    with patch.object(orch, "_scaffold_template", return_value=None):
        orch.execute_pipeline(record)

    assert record.status == ProjectStatus.CANCELLED
