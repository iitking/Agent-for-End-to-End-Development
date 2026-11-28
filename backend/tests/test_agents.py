"""
Agent execution tests — all backend imports are deferred inside test bodies
so pytest collection does not block on heavy import chains.
"""
from pathlib import Path


def test_requirements_agent_execution(tmp_path: Path):
    from backend.agents.requirements_agent import RequirementsAgent
    from backend.schemas.agent_contract import AgentInput
    from backend.tools.command_runner import CommandRunner
    from backend.tools.file_manager import FileManager

    fm = FileManager(tmp_path)
    cr = CommandRunner(tmp_path)
    agent = RequirementsAgent()

    inp = AgentInput(
        task_id="REQ-01",
        project_id="p1",
        project_name="TestApp",
        prompt="Build a task manager with CRUD operations",
        workspace_path=str(tmp_path),
        task_title="Extract Requirements",
        task_description="Extract requirements",
    )
    res = agent.execute(inp, fm, cr)
    assert res.status == "completed"
    assert fm.file_exists("requirements.json")
    assert fm.file_exists("requirements.md")


def test_planner_and_architect_agents(tmp_path: Path):
    from backend.agents.architect_agent import ArchitectAgent
    from backend.agents.planner_agent import PlannerAgent
    from backend.schemas.agent_contract import AgentInput
    from backend.tools.command_runner import CommandRunner
    from backend.tools.file_manager import FileManager

    fm = FileManager(tmp_path)
    cr = CommandRunner(tmp_path)

    inp = AgentInput(
        task_id="T1",
        project_id="p1",
        project_name="TestApp",
        prompt="Build a task manager with CRUD operations",
        workspace_path=str(tmp_path),
        task_title="Plan and Architecture",
        task_description="Plan tasks and design architecture",
    )

    plan_res = PlannerAgent().execute(inp, fm, cr)
    assert plan_res.status == "completed"
    assert fm.file_exists("plan.json")

    arch_res = ArchitectAgent().execute(inp, fm, cr)
    assert arch_res.status == "completed"
    assert fm.file_exists("architecture.md")
    assert fm.file_exists("api_contracts.json")


def test_devops_and_documentation_agents(tmp_path: Path):
    from backend.agents.devops_agent import DevOpsAgent
    from backend.agents.documentation_agent import DocumentationAgent
    from backend.schemas.agent_contract import AgentInput
    from backend.tools.command_runner import CommandRunner
    from backend.tools.file_manager import FileManager

    fm = FileManager(tmp_path)
    cr = CommandRunner(tmp_path)

    inp = AgentInput(
        task_id="T2",
        project_id="p1",
        project_name="TestApp",
        prompt="Build a task manager with CRUD operations",
        workspace_path=str(tmp_path),
        task_title="DevOps & Docs",
        task_description="Generate Dockerfile and README",
    )

    doc_res = DocumentationAgent().execute(inp, fm, cr)
    assert doc_res.status == "completed"
    assert fm.file_exists("README.md")

    dev_res = DevOpsAgent().execute(inp, fm, cr)
    assert dev_res.status == "completed"
    assert fm.file_exists("Dockerfile")
    assert fm.file_exists("compose.yaml")
    assert fm.file_exists(".github/workflows/ci.yml")
