import logging
import os
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set

logger = logging.getLogger("tools.command_runner")


@dataclass
class CommandResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False

    @property
    def passed(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


class CommandRunnerError(Exception):
    pass


class CommandRunner:
    """
    Executes allowed commands within an isolated workspace.
    Enforces binary allowlists, timeouts, and output limits.
    Resolves python and pytest to the active environment interpreter.
    """

    ALLOWED_BINARIES: Set[str] = {
        "pytest",
        "python",
        "python3",
        "pip",
        "ruff",
        "git",
    }

    def __init__(
        self,
        workspace_root: Path,
        default_timeout_seconds: int = 60,
        max_output_chars: int = 50_000,
        custom_env: Optional[Dict[str, str]] = None,
    ):
        self.workspace_root = workspace_root.resolve()
        self.default_timeout_seconds = default_timeout_seconds
        self.max_output_chars = max_output_chars
        self.custom_env = custom_env or {}

    def _resolve_executable_args(self, cmd_args: List[str]) -> List[str]:
        if not cmd_args:
            raise CommandRunnerError("Cannot execute empty command")

        raw_binary = Path(cmd_args[0]).name
        if raw_binary not in self.ALLOWED_BINARIES:
            raise CommandRunnerError(
                f"Execution rejected: Binary '{raw_binary}' is not permitted in allowlist: {sorted(self.ALLOWED_BINARIES)}"
            )

        # Normalize python / python3 / pytest to use active sys.executable
        if raw_binary in ("python", "python3"):
            return [sys.executable] + cmd_args[1:]
        elif raw_binary == "pytest":
            return [sys.executable, "-m", "pytest"] + cmd_args[1:]

        return cmd_args

    def run(
        self,
        command: str,
        timeout_seconds: Optional[int] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> CommandResult:
        """
        Executes a command safely inside the workspace directory.
        """
        timeout = timeout_seconds or self.default_timeout_seconds
        raw_args = shlex.split(command)
        resolved_args = self._resolve_executable_args(raw_args)

        # Build clean environment with current virtualenv PATH prioritized
        env = os.environ.copy()
        if self.custom_env:
            env.update(self.custom_env)
        if env_vars:
            env.update(env_vars)

        # Ensure workspace is in PYTHONPATH so local packages import cleanly
        existing_pythonpath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{self.workspace_root}:{existing_pythonpath}" if existing_pythonpath else str(self.workspace_root)

        start_time = time.monotonic()
        try:
            logger.info("Executing [%s] in %s (timeout=%ds)", command, self.workspace_root, timeout)
            proc = subprocess.run(
                resolved_args,
                cwd=str(self.workspace_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            duration = round(time.monotonic() - start_time, 3)

            stdout = proc.stdout[: self.max_output_chars]
            stderr = proc.stderr[: self.max_output_chars]

            return CommandResult(
                command=command,
                exit_code=proc.returncode,
                stdout=stdout,
                stderr=stderr,
                duration_seconds=duration,
                timed_out=False,
            )

        except subprocess.TimeoutExpired as exc:
            duration = round(time.monotonic() - start_time, 3)
            logger.warning("Command timed out after %ds: %s", timeout, command)
            stdout = (exc.stdout or "")[: self.max_output_chars]
            stderr = f"Command timed out after {timeout} seconds.\n" + (exc.stderr or "")[: self.max_output_chars]
            return CommandResult(
                command=command,
                exit_code=124,
                stdout=stdout,
                stderr=stderr,
                duration_seconds=duration,
                timed_out=True,
            )
        except Exception as exc:
            duration = round(time.monotonic() - start_time, 3)
            logger.exception("Failed to execute command: %s", command)
            return CommandResult(
                command=command,
                exit_code=1,
                stdout="",
                stderr=str(exc),
                duration_seconds=duration,
                timed_out=False,
            )
