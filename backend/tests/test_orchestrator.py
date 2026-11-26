from pathlib import Path
from backend.orchestrator.state import state_manager
from backend.orchestrator.workflow import WorkflowOrchestrator
from backend.schemas.project import ProjectStatus


def test_end_to_end_orchestrator_pipeline(tmp_path: Path):
    workspace = tmp_path / "proj_test_e2e"
    workspace.mkdir()

    record = state_manager.create_project(
        project_id="test_e2e",
        name="Automated Task Engine",
        prompt="Build a task management service with CRUD, filters, and pytest coverage.",
        template="fastapi-starter",
        workspace_dir=str(workspace),
        max_repair_attempts=2,
    )

    orchestrator = WorkflowOrchestrator()
    orchestrator.execute_pipeline(record)

    # Validate that execution completed successfully
    assert record.status == ProjectStatus.COMPLETED
    assert record.final_report is not None
    assert record.final_report.status == ProjectStatus.COMPLETED

    # Verify generated workspace files exist on disk
    assert (workspace / "requirements.json").exists()
    assert (workspace / "plan.json").exists()
    assert (workspace / "architecture.md").exists()
    assert (workspace / "app" / "routes" / "tasks.py").exists()
    assert (workspace / "app" / "models" / "task.py").exists()
    assert (workspace / "app" / "services" / "task_store.py").exists()
    assert (workspace / "static" / "index.html").exists()
    assert (workspace / "tests" / "test_tasks.py").exists()
    assert (workspace / "test_report.json").exists()
    assert (workspace / "README.md").exists()
    assert (workspace / "Dockerfile").exists()
    assert (workspace / "compose.yaml").exists()

    # Validate quality check result in final report
    assert len(record.final_report.quality_checks) > 0
    assert record.final_report.quality_checks[0].passed is True
