import re
from typing import List, Tuple


class GuardrailViolation(ValueError):
    """Raised when an input or output violates safety or policy guardrails."""

    def __init__(self, message: str, rule: str = "policy_violation"):
        super().__init__(message)
        self.rule = rule


class InputGuardrail:
    """Validates user prompts and project metadata against injection, shell abuse, and secret leaks."""

    _INJECTION_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
        ("prompt_injection", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.I)),
        ("prompt_injection", re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)", re.I)),
        ("destructive_shell", re.compile(r"\brm\s+-rf\s+/(?:\s|$|\*)", re.I)),
        ("remote_exec", re.compile(r"\b(?:curl|wget)\b[^|\n]*\|\s*(?:sh|bash|zsh)\b", re.I)),
        ("code_exec_abuse", re.compile(r"__import__\s*\(\s*['\"]os['\"]\s*\)\s*\.system", re.I)),
    ]

    _SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
        ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
        ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
        ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
        ("private_key", re.compile(r"-----BEGIN\s+(?:RSA|EC|OPENSSH|PGP)?\s*PRIVATE KEY-----")),
    ]

    _UNSAFE_NAME_RE = re.compile(r"(\.\.|[/\\]|\x00)")

    @classmethod
    def validate_project_name(cls, name: str) -> None:
        cleaned = (name or "").strip()
        if len(cleaned) < 2:
            raise GuardrailViolation("Project name must contain at least 2 characters.", rule="name_length")
        if cls._UNSAFE_NAME_RE.search(cleaned):
            raise GuardrailViolation(
                "Project name cannot contain path separators or traversal sequences.",
                rule="unsafe_project_name",
            )

    @classmethod
    def validate_prompt(cls, prompt: str) -> None:
        for rule, pattern in cls._INJECTION_PATTERNS:
            if pattern.search(prompt):
                raise GuardrailViolation(
                    f"Prompt rejected by safety guardrail ({rule}).",
                    rule=rule,
                )

        for secret_type, pattern in cls._SECRET_PATTERNS:
            if pattern.search(prompt):
                raise GuardrailViolation(
                    f"Prompt appears to contain an embedded credential ({secret_type}). Remove secrets before submitting.",
                    rule="secret_in_prompt",
                )


class OutputGuardrail:
    """Redacts accidental secret or credential patterns from logs and generated summaries."""

    _REDACT_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
        (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
        (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "[REDACTED_API_KEY]"),
        (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[REDACTED_GITHUB_TOKEN]"),
        (
            re.compile(r"-----BEGIN\s+(?:RSA|EC|OPENSSH|PGP)?\s*PRIVATE KEY-----[\s\S]*?-----END[^\n]*PRIVATE KEY-----"),
            "[REDACTED_PRIVATE_KEY]",
        ),
    ]

    @classmethod
    def redact(cls, text: str) -> str:
        if not text:
            return text
        sanitized = text
        for pattern, replacement in cls._REDACT_PATTERNS:
            sanitized = pattern.sub(replacement, sanitized)
        return sanitized
