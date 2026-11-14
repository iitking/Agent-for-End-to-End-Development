import json
import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.schemas.project import RequirementsDocument
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.requirements")


class RequirementsAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="requirement_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Extracting requirements for: %s", task_input.project_name)

        system_prompt = (
            "You are a Senior Product Manager and Requirements Engineer. "
            "Convert the user's software idea into a structured requirements document with explicit features, "
            "functional and non-functional requirements, constraints, and verifiable acceptance criteria."
        )

        user_prompt = f"Project Name: {task_input.project_name}\nUser Prompt: {task_input.prompt}"

        try:
            req_doc = self.llm.generate_structured(system_prompt, user_prompt, RequirementsDocument)
        except Exception as exc:
            logger.warning("Falling back to standard requirements document due to: %s", exc)
            req_doc = RequirementsDocument(
                project_name=task_input.project_name,
                purpose=f"Automated service built from prompt: {task_input.prompt}",
                functional_requirements=["Provide REST API endpoints", "Validate request data"],
                non_functional_requirements=["High reliability", "Automated test coverage"],
            )

        # Write artifacts to workspace
        json_content = req_doc.model_dump_json(indent=2)
        file_manager.write_file("requirements.json", json_content)

        # Generate markdown version
        md_lines = [
            f"# Requirements Document: {req_doc.project_name}",
            f"\n## Purpose\n{req_doc.purpose}",
            "\n## Features",
        ]
        for f in req_doc.features:
            md_lines.append(f"### {f.name}\n{f.description}")
            if f.acceptance_criteria:
                md_lines.append("**Acceptance Criteria:**")
                for ac in f.acceptance_criteria:
                    md_lines.append(f"- [ ] {ac}")

        md_lines.append("\n## Functional Requirements")
        for fr in req_doc.functional_requirements:
            md_lines.append(f"- {fr}")

        md_lines.append("\n## Non-Functional Requirements")
        for nfr in req_doc.non_functional_requirements:
            md_lines.append(f"- {nfr}")

        file_manager.write_file("requirements.md", "\n".join(md_lines))

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary=f"Extracted requirements with {len(req_doc.features)} features and acceptance criteria.",
            files_changed=["requirements.json", "requirements.md"],
            metadata={"requirements": req_doc.model_dump()},
        )
