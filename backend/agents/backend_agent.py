import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.backend")


class BackendAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="backend_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Implementing backend API endpoints for: %s", task_input.project_name)

        # 1. Pydantic request/response schemas
        schemas_code = '''from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.task import TaskStatus


class TaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = Field(None, max_length=1000)
    status: TaskStatus = Field(default=TaskStatus.PENDING)


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[TaskStatus] = None


class TaskResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
'''
        file_manager.write_file("app/schemas/task.py", schemas_code)

        # 2. FastAPI Route Handlers
        routes_code = '''import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from app.models.task import Task, TaskStatus
from app.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest
from app.services.task_store import task_store

router = APIRouter(prefix="/api/v1/tasks", tags=["Tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreateRequest):
    new_task = Task(
        id=str(uuid.uuid4())[:8],
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    task_store.create(new_task)
    return new_task


@router.get("", response_model=List[TaskResponse])
def list_tasks(status: Optional[TaskStatus] = Query(None, description="Filter by status")):
    return task_store.list_all(status=status)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: str):
    task = task_store.get_by_id(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: str, payload: TaskUpdateRequest):
    updated = task_store.update(
        task_id=task_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found")
    return updated


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str):
    success = task_store.delete(task_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found")
    return None
'''
        file_manager.write_file("app/routes/tasks.py", routes_code)

        # 3. Update app/main.py to register tasks router cleanly
        main_code = '''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routes.health import router as health_router
from app.routes.tasks import router as tasks_router

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Generated API for " + settings.app_name,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(tasks_router)


@app.get("/")
def root():
    return {
        "service": settings.app_name,
        "status": "online",
        "docs": "/docs",
        "endpoints": ["/health", "/api/v1/tasks"]
    }
'''
        file_manager.write_file("app/main.py", main_code)

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary="Implemented Task schemas, CRUD endpoints, and wired routers in app/main.py.",
            files_changed=["app/schemas/task.py", "app/routes/tasks.py", "app/main.py"],
        )
