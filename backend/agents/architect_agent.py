import json
import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.schemas.project import ArchitectureSpecification
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.architect")


class ArchitectAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="architect_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Designing system architecture for: %s", task_input.project_name)

        system_prompt = (
            "You are a Principal Software Architect. Design the architecture, tech stack, data models, "
            "and API contracts for the requested application. Adhere to modular FastAPI standards."
        )

        user_prompt = f"Project: {task_input.project_name}\nPrompt: {task_input.prompt}"

        try:
            arch = self.llm.generate_structured(system_prompt, user_prompt, ArchitectureSpecification)
        except Exception as exc:
            logger.warning("Falling back to standard architecture spec: %s", exc)
            arch = ArchitectureSpecification(
                tech_stack={"framework": "FastAPI", "language": "Python 3.11+", "testing": "pytest"},
                folder_structure=["app/main.py", "app/routes/", "app/models/", "app/schemas/", "tests/"],
                data_models=[{"name": "Task", "fields": {"id": "str", "title": "str", "status": "str"}}],
                api_endpoints=[
                    {"method": "GET", "path": "/health"},
                    {"method": "GET", "path": "/api/v1/tasks"},
                    {"method": "POST", "path": "/api/v1/tasks"},
                ],
            )

        # Write API contracts and architecture document
        file_manager.write_file("api_contracts.json", arch.model_dump_json(indent=2))

        md_lines = [
            f"# Architecture Specification: {task_input.project_name}",
            "\n## Tech Stack",
        ]
        for k, v in arch.tech_stack.items():
            md_lines.append(f"- **{k.title()}**: {v}")

        md_lines.append("\n## Data Models")
        for dm in arch.data_models:
            md_lines.append(f"### {dm.get('name', 'Model')}")
            for fname, ftype in dm.get("fields", {}).items():
                md_lines.append(f"- `{fname}`: {ftype}")

        md_lines.append("\n## API Endpoints")
        for ep in arch.api_endpoints:
            md_lines.append(f"- **{ep.get('method', 'GET')}** `{ep.get('path', '')}`: {ep.get('description', '')}")

        md_lines.append(f"\n## Testing Strategy\n{arch.testing_strategy}")
        md_lines.append(f"\n## Deployment Target\n{arch.deployment_target}")

        file_manager.write_file("architecture.md", "\n".join(md_lines))

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary=f"Designed architecture with {len(arch.api_endpoints)} endpoints and {len(arch.data_models)} data models.",
            files_changed=["architecture.md", "api_contracts.json"],
            metadata={"architecture": arch.model_dump()},
        )
