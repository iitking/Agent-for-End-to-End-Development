import logging
from typing import Set
from backend.core.guardrails import GuardrailViolation, InputGuardrail

logger = logging.getLogger("orchestrator.policies")


class SecurityPolicy:
    """Enforces execution boundaries, approval gates, and guardrail policies."""

    ALLOWED_TEMPLATES: Set[str] = {"fastapi-starter"}
    MAX_PROMPT_LENGTH: int = 10_000
    MAX_REPAIR_LIMIT: int = 5

    @classmethod
    def validate_project_request(cls, name: str, prompt: str, template: str):
        InputGuardrail.validate_project_name(name)

        if len(prompt.strip()) < 10:
            raise GuardrailViolation(
                "Prompt must be at least 10 characters long to provide sufficient detail.",
                rule="prompt_too_short",
            )
        if len(prompt) > cls.MAX_PROMPT_LENGTH:
            raise GuardrailViolation(
                f"Prompt exceeds maximum allowable length of {cls.MAX_PROMPT_LENGTH} characters.",
                rule="prompt_too_long",
            )

        InputGuardrail.validate_prompt(prompt)

        if template not in cls.ALLOWED_TEMPLATES:
            raise GuardrailViolation(
                f"Template '{template}' is not supported. Permitted: {sorted(cls.ALLOWED_TEMPLATES)}",
                rule="unsupported_template",
            )

    @classmethod
    def validate_concurrency(cls, active_runs: int, max_concurrent: int) -> None:
        if active_runs >= max_concurrent:
            raise GuardrailViolation(
                f"Concurrency limit reached ({active_runs}/{max_concurrent} active runs). Retry once a run finishes.",
                rule="concurrency_limit",
            )

    @classmethod
    def requires_approval_for_deploy(cls, target_env: str) -> bool:
        """Production and staging releases mandate explicit human approval."""
        return target_env.lower() in ("production", "prod", "staging")
