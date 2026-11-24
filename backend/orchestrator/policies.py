import logging
from pathlib import Path
from typing import List, Set

logger = logging.getLogger("orchestrator.policies")


class SecurityPolicy:
    """Enforces execution boundaries, approval gates, and guardrail policies."""

    ALLOWED_TEMPLATES: Set[str] = {"fastapi-starter"}
    MAX_PROMPT_LENGTH: int = 10_000
    MAX_REPAIR_LIMIT: int = 5

    @classmethod
    def validate_project_request(cls, name: str, prompt: str, template: str):
        if not name or len(name.strip()) < 2:
            raise ValueError("Project name must contain at least 2 characters.")
        if len(prompt.strip()) < 10:
            raise ValueError("Prompt must be at least 10 characters long to provide sufficient detail.")
        if len(prompt) > cls.MAX_PROMPT_LENGTH:
            raise ValueError(f"Prompt exceeds maximum allowable length of {cls.MAX_PROMPT_LENGTH} characters.")
        if template not in cls.ALLOWED_TEMPLATES:
            raise ValueError(f"Template '{template}' is not supported. Permitted: {sorted(cls.ALLOWED_TEMPLATES)}")

    @classmethod
    def requires_approval_for_deploy(cls, target_env: str) -> bool:
        """Production and staging releases mandate explicit human approval."""
        return target_env.lower() in ("production", "prod", "staging")
