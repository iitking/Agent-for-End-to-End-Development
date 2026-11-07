import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
from backend.tools.command_runner import CommandResult, CommandRunner

logger = logging.getLogger("tools.test_runner")


@dataclass
class TestRunReport:
    command: str
    passed: bool
    exit_code: int
    duration_seconds: float
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    raw_output: str
    failure_details: List[str]

    def to_dict(self) -> Dict:
        return {
            "command": self.command,
            "passed": self.passed,
            "exit_code": self.exit_code,
            "duration_seconds": self.duration_seconds,
            "total_tests": self.total_tests,
            "passed_tests": self.passed_tests,
            "failed_tests": self.failed_tests,
            "skipped_tests": self.skipped_tests,
            "failure_details": self.failure_details,
        }


class TestRunner:
    """Runs automated tests in the workspace and parses actual output."""

    def __init__(self, workspace_root: Path, command_runner: Optional[CommandRunner] = None):
        self.workspace_root = workspace_root.resolve()
        self.runner = command_runner or CommandRunner(self.workspace_root)

    def run_tests(self, test_path: str = "tests", extra_args: str = "-v --tb=short") -> TestRunReport:
        cmd = f"python -m pytest {test_path} {extra_args}"
        result: CommandResult = self.runner.run(cmd, timeout_seconds=90)

        combined_output = f"{result.stdout}\n{result.stderr}".strip()
        passed_count, failed_count, skipped_count = self._parse_pytest_summary(combined_output)
        failures = self._extract_failure_blocks(combined_output)

        total = passed_count + failed_count + skipped_count

        return TestRunReport(
            command=cmd,
            passed=result.passed,
            exit_code=result.exit_code,
            duration_seconds=result.duration_seconds,
            total_tests=total,
            passed_tests=passed_count,
            failed_tests=failed_count,
            skipped_tests=skipped_count,
            raw_output=combined_output,
            failure_details=failures,
        )

    def _parse_pytest_summary(self, output: str) -> tuple[int, int, int]:
        passed = 0
        failed = 0
        skipped = 0

        # Look for pytest summary line like: "=== 5 passed, 1 failed in 0.23s ==="
        match_passed = re.search(r"(\d+)\s+passed", output)
        if match_passed:
            passed = int(match_passed.group(1))

        match_failed = re.search(r"(\d+)\s+(?:failed|error)", output)
        if match_failed:
            failed = int(match_failed.group(1))

        match_skipped = re.search(r"(\d+)\s+skipped", output)
        if match_skipped:
            skipped = int(match_skipped.group(1))

        return passed, failed, skipped

    def _extract_failure_blocks(self, output: str) -> List[str]:
        failures: List[str] = []
        # Extract blocks starting with FAILURES or ERRORS
        if "=== FAILURES ===" in output or "=== ERRORS ===" in output:
            lines = output.splitlines()
            capture = False
            current_block: List[str] = []

            for line in lines:
                if line.startswith("___") and line.endswith("___"):
                    if current_block:
                        failures.append("\n".join(current_block))
                        current_block = []
                    capture = True
                elif line.startswith("=== short test summary info ===") or line.startswith("=== 1 failed"):
                    capture = False
                    if current_block:
                        failures.append("\n".join(current_block))
                        current_block = []
                
                if capture:
                    current_block.append(line)

            if current_block:
                failures.append("\n".join(current_block))

        if not failures and ("FAILED" in output or "ERROR" in output):
            # Fallback: grab lines containing FAILED or Traceback
            failures = [line for line in output.splitlines() if "FAILED" in line or "Error" in line][:10]

        return failures
