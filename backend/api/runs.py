from typing import Dict
from fastapi import APIRouter
from backend.core.cache import llm_cache
from backend.orchestrator.state import state_manager

router = APIRouter(prefix="/api/v1/runs", tags=["Runs"])


@router.get("/metrics")
def get_system_metrics() -> Dict:
    projects = state_manager.list_projects()
    total = len(projects)
    completed = sum(1 for p in projects if p.status.value == "COMPLETED")
    failed = sum(1 for p in projects if p.status.value == "FAILED")
    running = sum(1 for p in projects if p.status.value in ("PLANNING", "GENERATING", "TESTING", "REPAIRING"))

    return {
        "total_projects": total,
        "completed": completed,
        "failed": failed,
        "running": running,
        "success_rate": round((completed / total * 100), 1) if total > 0 else 0.0,
        "cache": llm_cache.stats(),
    }


@router.post("/cache/clear")
def clear_llm_cache() -> Dict:
    cleared = llm_cache.clear()
    return {"cleared_entries": cleared, "cache": llm_cache.stats()}
