from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProjectStatus(str, Enum):
    CREATED = "CREATED"
    PLANNING = "PLANNING"
    GENERATING = "GENERATING"
    TESTING = "TESTING"
    REPAIRING = "REPAIRING"
    REVIEW = "REVIEW"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="Project name")
    prompt: str = Field(..., min_length=10, description="Natural language specification")
    template: str = Field("fastapi-starter", description="Template starter name")
    auto_repair: bool = Field(True, description="Enable automatic debugger loop on test failures")


class ProjectCreateResponse(BaseModel):
    project_id: str
    status: ProjectStatus
    message: str


class RequirementFeature(BaseModel):
    name: str
    description: str
    acceptance_criteria: List[str] = Field(default_factory=list)


class RequirementsDocument(BaseModel):
    project_name: str
    purpose: str
    features: List[RequirementFeature] = Field(default_factory=list)
    functional_requirements: List[str] = Field(default_factory=list)
    non_functional_requirements: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    clarifying_questions: List[str] = Field(default_factory=list)


class ArchitectureSpecification(BaseModel):
    tech_stack: Dict[str, str] = Field(default_factory=dict)
    folder_structure: List[str] = Field(default_factory=list)
    data_models: List[Dict[str, Any]] = Field(default_factory=list)
    api_endpoints: List[Dict[str, Any]] = Field(default_factory=list)
    auth_strategy: str = "token-based"
    testing_strategy: str = "pytest unit & API tests"
    deployment_target: str = "Docker / Uvicorn"


class QualityCheckResult(BaseModel):
    check_name: str
    passed: bool
    command: str
    exit_code: int
    duration_seconds: float
    output: str = ""
    error: str = ""


class FinalReport(BaseModel):
    project_name: str
    status: ProjectStatus
    requirements_verified: List[str] = Field(default_factory=list)
    quality_checks: List[QualityCheckResult] = Field(default_factory=list)
    artifacts: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    repair_summary: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=utc_now)


class ProjectDetail(BaseModel):
    project_id: str
    name: str
    prompt: str
    status: ProjectStatus
    template: str
    workspace_dir: str
    created_at: datetime
    updated_at: datetime
    active_task_id: Optional[str] = None
    repair_attempts: int = 0
    max_repair_attempts: int = 3
    requirements: Optional[RequirementsDocument] = None
    architecture: Optional[ArchitectureSpecification] = None
    final_report: Optional[FinalReport] = None
    error: Optional[str] = None
