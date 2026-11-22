import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.database")


class DatabaseAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="database_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Implementing database models and store for: %s", task_input.project_name)

        # 1. Write task domain model
        model_code = '''from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Task(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
'''
        file_manager.write_file("app/models/task.py", model_code)

        # 2. Write persistent storage service with filtering
        store_code = '''import threading
from datetime import datetime
from typing import Dict, List, Optional
from app.models.task import Task, TaskStatus


class TaskStore:
    """Thread-safe storage repository for Task entities."""

    def __init__(self):
        self._tasks: Dict[str, Task] = {}
        self._lock = threading.Lock()

    def create(self, task: Task) -> Task:
        with self._lock:
            self._tasks[task.id] = task
            return task

    def get_by_id(self, task_id: str) -> Optional[Task]:
        with self._lock:
            return self._tasks.get(task_id)

    def list_all(self, status: Optional[TaskStatus] = None) -> List[Task]:
        with self._lock:
            items = list(self._tasks.values())
            if status:
                items = [t for t in items if t.status == status]
            return sorted(items, key=lambda x: x.created_at, reverse=True)

    def update(self, task_id: str, title: Optional[str] = None, description: Optional[str] = None, status: Optional[TaskStatus] = None) -> Optional[Task]:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            if title is not None:
                task.title = title
            if description is not None:
                task.description = description
            if status is not None:
                task.status = status
            task.updated_at = datetime.utcnow()
            self._tasks[task_id] = task
            return task

    def delete(self, task_id: str) -> bool:
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                return True
            return False

    def clear(self):
        with self._lock:
            self._tasks.clear()


# Global singleton instance for application lifetime
task_store = TaskStore()
'''
        file_manager.write_file("app/services/task_store.py", store_code)

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary="Created Task domain model and thread-safe persistent TaskStore repository.",
            files_changed=["app/models/task.py", "app/services/task_store.py"],
        )
