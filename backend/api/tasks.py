from fastapi import APIRouter, HTTPException, status
from backend.schemas.task import TaskListResponse
from backend.services.project_service import project_service

router = APIRouter(prefix="/api/v1/tasks", tags=["Tasks"])


@router.get("/{project_id}", response_model=TaskListResponse)
def list_tasks_for_project(project_id: str):
    detail = project_service.get_project_detail(project_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return project_service.get_project_tasks(project_id)
