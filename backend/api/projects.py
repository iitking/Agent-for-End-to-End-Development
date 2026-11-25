from typing import List
from fastapi import APIRouter, HTTPException, status
from backend.schemas.project import (
    ProjectCreateRequest,
    ProjectCreateResponse,
    ProjectDetail,
)
from backend.schemas.task import TaskListResponse
from backend.services.project_service import project_service

router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])


@router.post("", response_model=ProjectCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def create_project(payload: ProjectCreateRequest):
    try:
        return project_service.create_and_start_project(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("", response_model=List[ProjectDetail])
def list_projects():
    return project_service.list_all_projects()


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: str):
    detail = project_service.get_project_detail(project_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return detail


@router.get("/{project_id}/tasks", response_model=TaskListResponse)
def get_project_tasks(project_id: str):
    detail = project_service.get_project_detail(project_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return project_service.get_project_tasks(project_id)


@router.get("/{project_id}/logs")
def get_project_logs(project_id: str):
    detail = project_service.get_project_detail(project_id)
    if not detail:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return {"project_id": project_id, "logs": project_service.get_project_logs(project_id)}


@router.post("/{project_id}/cancel")
def cancel_project(project_id: str):
    success = project_service.cancel_project(project_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return {"status": "cancelled", "message": f"Project '{project_id}' cancellation requested."}


@router.post("/{project_id}/approve")
def approve_project(project_id: str):
    success = project_service.approve_project(project_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
    return {"status": "approved", "message": f"Project '{project_id}' deployment approved."}
