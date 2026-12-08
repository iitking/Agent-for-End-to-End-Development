import logging
import threading
import uuid
from pathlib import Path
from typing import List, Optional
from backend.config import settings
from backend.orchestrator.policies import SecurityPolicy
from backend.orchestrator.state import ProjectRecord, state_manager
from backend.orchestrator.workflow import WorkflowOrchestrator
from backend.schemas.project import (
    ProjectCreateRequest,
    ProjectCreateResponse,
    ProjectDetail,
    ProjectStatus,
)
from backend.schemas.task import TaskListResponse

logger = logging.getLogger("services.project_service")


class ProjectService:
    def __init__(self):
        self.orchestrator = WorkflowOrchestrator()

    def create_and_start_project(self, request: ProjectCreateRequest) -> ProjectCreateResponse:
        SecurityPolicy.validate_project_request(request.name, request.prompt, request.template)

        active_statuses = {
            ProjectStatus.CREATED,
            ProjectStatus.PLANNING,
            ProjectStatus.GENERATING,
            ProjectStatus.TESTING,
            ProjectStatus.REPAIRING,
        }
        active_runs = sum(1 for p in state_manager.list_projects() if p.status in active_statuses)
        SecurityPolicy.validate_concurrency(active_runs, settings.max_concurrent_runs)

        project_id = f"proj_{uuid.uuid4().hex[:8]}"
        workspace_dir = (settings.workspace_base_path / project_id).resolve()
        workspace_dir.mkdir(parents=True, exist_ok=True)

        record = state_manager.create_project(
            project_id=project_id,
            name=request.name,
            prompt=request.prompt,
            template=request.template,
            workspace_dir=str(workspace_dir),
            max_repair_attempts=settings.max_repair_attempts,
        )

        # Launch generation pipeline in background thread
        thread = threading.Thread(
            target=self.orchestrator.execute_pipeline,
            args=(record,),
            daemon=True,
            name=f"Worker-{project_id}",
        )
        thread.start()

        return ProjectCreateResponse(
            project_id=project_id,
            status=ProjectStatus.CREATED,
            message="Project accepted and development pipeline initiated.",
        )

    def get_project_detail(self, project_id: str) -> Optional[ProjectDetail]:
        record = state_manager.get_project(project_id)
        if not record:
            return None
        return record.to_detail()

    def list_all_projects(self) -> List[ProjectDetail]:
        return [p.to_detail() for p in state_manager.list_projects()]

    def get_project_tasks(self, project_id: str) -> TaskListResponse:
        tasks = state_manager.get_tasks(project_id)
        return TaskListResponse(
            project_id=project_id,
            total_tasks=len(tasks),
            tasks=tasks,
        )

    def get_project_logs(self, project_id: str) -> List[str]:
        record = state_manager.get_project(project_id)
        if not record:
            return []
        return record.logs

    def cancel_project(self, project_id: str) -> bool:
        record = state_manager.get_project(project_id)
        if not record:
            return False
        record.cancelled = True
        record.status = ProjectStatus.CANCELLED
        record.add_log("Cancellation requested by user.")
        return True

    def approve_project(self, project_id: str) -> bool:
        record = state_manager.get_project(project_id)
        if not record:
            return False
        record.approved_for_deployment = True
        record.add_log("Manual approval granted for deployment.")
        return True


project_service = ProjectService()
