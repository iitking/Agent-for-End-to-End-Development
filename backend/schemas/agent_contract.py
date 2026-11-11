from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AgentInput(BaseModel):
    task_id: str
    project_id: str
    project_name: str
    prompt: str
    workspace_path: str
    task_title: str
    task_description: str
    context: Dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    task_id: str
    status: str = "completed"  # completed, failed, blocked
    summary: str
    files_changed: List[str] = Field(default_factory=list)
    checks_run: List[str] = Field(default_factory=list)
    blockers: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
