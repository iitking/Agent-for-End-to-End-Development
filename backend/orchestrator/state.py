import logging
import threading
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from backend.core.guardrails import OutputGuardrail
from backend.schemas.project import (
    ArchitectureSpecification,
    FinalReport,
    ProjectDetail,
    ProjectStatus,
    RequirementsDocument,
)
from backend.schemas.task import TaskModel, TaskStatus

logger = logging.getLogger("orchestrator.state")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProjectRecord(BaseModel):
    project_id: str
    name: str
    prompt: str
    status: ProjectStatus = ProjectStatus.CREATED
    template: str = "fastapi-starter"
    workspace_dir: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    active_task_id: Optional[str] = None
    repair_attempts: int = 0
    max_repair_attempts: int = 3
    tasks: Dict[str, TaskModel] = Field(default_factory=dict)
    logs: List[str] = Field(default_factory=list)
    requirements: Optional[RequirementsDocument] = None
    architecture: Optional[ArchitectureSpecification] = None
    final_report: Optional[FinalReport] = None
    approved_for_deployment: bool = False
    cancelled: bool = False
    error: Optional[str] = None

    def add_log(self, message: str):
        timestamp = utc_now().strftime("%H:%M:%S")
        safe_message = OutputGuardrail.redact(message)
        entry = f"[{timestamp}] {safe_message}"
        self.logs.append(entry)
        self.updated_at = utc_now()
        logger.info("[Project %s] %s", self.project_id, safe_message)

    def to_detail(self) -> ProjectDetail:
        return ProjectDetail(
            project_id=self.project_id,
            name=self.name,
            prompt=self.prompt,
            status=self.status,
            template=self.template,
            workspace_dir=self.workspace_dir,
            created_at=self.created_at,
            updated_at=self.updated_at,
            active_task_id=self.active_task_id,
            repair_attempts=self.repair_attempts,
            max_repair_attempts=self.max_repair_attempts,
            requirements=self.requirements,
            architecture=self.architecture,
            final_report=self.final_report,
            error=self.error,
        )


class StateManager:
    """Thread-safe state manager for active and historical projects."""

    def __init__(self):
        self._projects: Dict[str, ProjectRecord] = {}
        self._lock = threading.Lock()

    def create_project(
        self,
        project_id: str,
        name: str,
        prompt: str,
        template: str,
        workspace_dir: str,
        max_repair_attempts: int = 3,
    ) -> ProjectRecord:
        with self._lock:
            record = ProjectRecord(
                project_id=project_id,
                name=name,
                prompt=prompt,
                template=template,
                workspace_dir=workspace_dir,
                max_repair_attempts=max_repair_attempts,
            )
            self._projects[project_id] = record
            record.add_log(f"Project '{name}' created. Workspace: {workspace_dir}")
            return record

    def get_project(self, project_id: str) -> Optional[ProjectRecord]:
        with self._lock:
            return self._projects.get(project_id)

    def list_projects(self) -> List[ProjectRecord]:
        with self._lock:
            return list(self._projects.values())

    def update_project_status(self, project_id: str, status: ProjectStatus, error: Optional[str] = None):
        with self._lock:
            p = self._projects.get(project_id)
            if p:
                p.status = status
                if error:
                    p.error = error
                p.updated_at = utc_now()
                p.add_log(f"Status changed to {status.value}")

    def upsert_task(self, project_id: str, task: TaskModel):
        with self._lock:
            p = self._projects.get(project_id)
            if p:
                p.tasks[task.id] = task
                p.updated_at = utc_now()

    def get_tasks(self, project_id: str) -> List[TaskModel]:
        with self._lock:
            p = self._projects.get(project_id)
            if not p:
                return []
            return list(p.tasks.values())


# Global state manager instance
state_manager = StateManager()
