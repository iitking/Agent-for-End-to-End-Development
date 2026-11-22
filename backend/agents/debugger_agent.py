import json
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager
from backend.tools.test_runner import TestRunner

logger = logging.getLogger("agents.debugger")


class DebuggerPatch(BaseModel):
    target_file: str = Field(..., description="Workspace relative path of file to patch")
    explanation: str = Field(..., description="Root cause analysis and fix explanation")
    search_block: str = Field(..., description="Exact code block to replace")
    replace_block: str = Field(..., description="Replacement code block")


class DebuggerAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="debugger_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Executing Debugger Agent for: %s", task_input.project_name)

        failures = task_input.context.get("failures", [])
        raw_test_output = task_input.context.get("raw_test_output", "")
        max_attempts = int(task_input.context.get("max_repair_attempts", 3))

        test_runner = TestRunner(file_manager.workspace_root, command_runner)
        attempts = 0
        repaired = False
        repair_logs: List[str] = []

        while attempts < max_attempts and not repaired:
            attempts += 1
            logger.info("Debugger attempt %d of %d", attempts, max_attempts)

            # 1. Ask LLM or heuristic for targeted patch
            system_prompt = (
                "You are an Expert Automated Code Debugger. Analyze the failure output and stack trace. "
                "Produce a minimal, safe patch (target_file, search_block, replace_block) to resolve the issue."
            )
            user_prompt = (
                f"Failures:\n{chr(10).join(failures)}\n\n"
                f"Test Output:\n{raw_test_output}\n\n"
                f"Workspace Files:\n{list(file_manager.list_files())}"
            )

            try:
                patch: DebuggerPatch = self.llm.generate_structured(system_prompt, user_prompt, DebuggerPatch)
                success, msg = file_manager.apply_patch(
                    patch.target_file, patch.search_block, patch.replace_block
                )
                repair_logs.append(f"Attempt {attempts}: {msg} - {patch.explanation}")
                logger.info("Patch application: %s", msg)
            except Exception as exc:
                logger.warning("Automated patch generation failed on attempt %d: %s", attempts, exc)
                repair_logs.append(f"Attempt {attempts} error: {exc}")

            # 2. Re-test immediately to verify fix
            recheck = test_runner.run_tests()
            if recheck.passed:
                repaired = True
                repair_logs.append(f"Verification passed: All {recheck.passed_tests} tests succeeded.")
                break
            else:
                failures = recheck.failure_details
                raw_test_output = recheck.raw_output

        # Update test_report.json
        final_check = test_runner.run_tests()
        file_manager.write_file("test_report.json", json.dumps(final_check.to_dict(), indent=2))

        if repaired:
            return AgentResult(
                task_id=task_input.task_id,
                status="completed",
                summary=f"Repaired failure on attempt {attempts}/{max_attempts}. All tests passed.",
                files_changed=["test_report.json"],
                checks_run=[final_check.command],
                metadata={"repair_logs": repair_logs, "attempts": attempts},
            )
        else:
            return AgentResult(
                task_id=task_input.task_id,
                status="failed",
                summary=f"Repair budget exhausted ({attempts}/{max_attempts} attempts). Tests still failing.",
                files_changed=["test_report.json"],
                checks_run=[final_check.command],
                blockers=final_check.failure_details,
                metadata={"repair_logs": repair_logs, "attempts": attempts},
            )
