import json
import logging
from typing import Any, Dict, List
from pydantic import BaseModel, Field
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.planner")


class PlannedTask(BaseModel):
    id: str
    title: str
    description: str
    dependencies: List[str] = Field(default_factory=list)
    assigned_agent: str
    expected_files: List[str] = Field(default_factory=list)


class PlanDocument(BaseModel):
    tasks: List[PlannedTask]


class PlannerAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="planner_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Generating project execution plan for: %s", task_input.project_name)

        system_prompt = (
            "You are a Lead Software Engineering Planner. Break down the project requirements into ordered, "
            "verifiable implementation tasks. Each task must declare explicit dependencies, assigned agent "
            "(backend_agent, database_agent, frontend_agent, qa_agent, documentation_agent), and expected files."
        )

        user_prompt = f"Project: {task_input.project_name}\nRequirements: {task_input.prompt}"

        try:
            plan = self.llm.generate_structured(system_prompt, user_prompt, PlanDocument)
        except Exception as exc:
            logger.warning("Falling back to default deterministic task plan: %s", exc)
            plan = PlanDocument(
                tasks=[
                    PlannedTask(
                        id="TASK-001",
                        title="Architecture & Contracts",
                        description="Define API endpoints, schema types, and models.",
                        dependencies=[],
                        assigned_agent="architect_agent",
                        expected_files=["architecture.md", "app/schemas/task.py"],
                    ),
                    PlannedTask(
                        id="TASK-002",
                        title="Database / Store Implementation",
                        description="Implement persistence repository and memory/sqlite store.",
                        dependencies=["TASK-001"],
                        assigned_agent="database_agent",
                        expected_files=["app/services/task_store.py"],
                    ),
                    PlannedTask(
                        id="TASK-003",
                        title="REST API Endpoints",
                        description="Implement validated CRUD routes and connect to main app router.",
                        dependencies=["TASK-002"],
                        assigned_agent="backend_agent",
                        expected_files=["app/routes/tasks.py"],
                    ),
                    PlannedTask(
                        id="TASK-004",
                        title="Automated Test Suite",
                        description="Implement pytest integration tests for CRUD and edge cases.",
                        dependencies=["TASK-003"],
                        assigned_agent="qa_agent",
                        expected_files=["tests/test_tasks.py"],
                    ),
                    PlannedTask(
                        id="TASK-005",
                        title="Documentation & Release",
                        description="Generate user documentation, OpenAPI summary, and deployment manifests.",
                        dependencies=["TASK-004"],
                        assigned_agent="documentation_agent",
                        expected_files=["README.md"],
                    ),
                ]
            )

        file_manager.write_file("plan.json", plan.model_dump_json(indent=2))

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary=f"Generated execution plan containing {len(plan.tasks)} sequential tasks.",
            files_changed=["plan.json"],
            metadata={"plan": plan.model_dump()},
        )
