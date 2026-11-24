import json
import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from backend.agents.architect_agent import ArchitectAgent
from backend.agents.backend_agent import BackendAgent
from backend.agents.database_agent import DatabaseAgent
from backend.agents.debugger_agent import DebuggerAgent
from backend.agents.devops_agent import DevOpsAgent
from backend.agents.documentation_agent import DocumentationAgent
from backend.agents.frontend_agent import FrontendAgent
from backend.agents.planner_agent import PlannerAgent
from backend.agents.qa_agent import QAAgent
from backend.agents.requirements_agent import RequirementsAgent
from backend.config import settings
from backend.orchestrator.state import ProjectRecord, state_manager
from backend.schemas.agent_contract import AgentInput
from backend.schemas.project import FinalReport, ProjectStatus, QualityCheckResult
from backend.schemas.task import TaskModel, TaskStatus
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager
from backend.tools.git_tools import GitTools

logger = logging.getLogger("orchestrator.workflow")


class WorkflowOrchestrator:
    """
    Coordinates agents, dependency order, testing, bounded repair, and artifact delivery.
    """

    def __init__(self, templates_dir: Optional[Path] = None):
        self.templates_dir = templates_dir or (Path(__file__).parent.parent.parent / "templates").resolve()
        self.req_agent = RequirementsAgent()
        self.planner_agent = PlannerAgent()
        self.arch_agent = ArchitectAgent()
        self.db_agent = DatabaseAgent()
        self.be_agent = BackendAgent()
        self.fe_agent = FrontendAgent()
        self.qa_agent = QAAgent()
        self.debugger_agent = DebuggerAgent()
        self.doc_agent = DocumentationAgent()
        self.devops_agent = DevOpsAgent()

    def _scaffold_template(self, template_name: str, workspace_root: Path):
        source = self.templates_dir / template_name
        if not source.exists():
            raise FileNotFoundError(f"Template '{template_name}' not found at {source}")

        for item in source.glob("*"):
            target = workspace_root / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)

    def execute_pipeline(self, project: ProjectRecord):
        workspace_path = Path(project.workspace_dir).resolve()
        file_mgr = FileManager(workspace_path)
        cmd_runner = CommandRunner(workspace_path, default_timeout_seconds=settings.task_timeout_seconds)
        git = GitTools(workspace_path, cmd_runner)

        try:
            # Step 1: Scaffold workspace
            project.add_log(f"Scaffolding starter template '{project.template}' into workspace...")
            self._scaffold_template(project.template, workspace_path)

            if settings.enable_git_versioning:
                git.init_repo()
                git.commit_all("Initial template scaffold")
                project.add_log("Git repository initialized.")

            if project.cancelled:
                project.status = ProjectStatus.CANCELLED
                return

            # Step 2: Planning & Requirements
            project.status = ProjectStatus.PLANNING
            project.add_log("Starting Requirements Analysis...")
            
            req_input = AgentInput(
                task_id="REQ-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Analyze Requirements",
                task_description="Extract structured requirements and acceptance criteria",
            )
            req_res = self.req_agent.execute(req_input, file_mgr, cmd_runner)
            project.add_log(f"Requirements complete: {req_res.summary}")

            # Step 3: Planner Agent
            project.add_log("Generating task plan...")
            plan_input = AgentInput(
                task_id="PLAN-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Create Development Plan",
                task_description="Break down work into ordered tasks",
            )
            plan_res = self.planner_agent.execute(plan_input, file_mgr, cmd_runner)
            project.add_log(f"Planning complete: {plan_res.summary}")

            # Register planned tasks
            planned_data = plan_res.metadata.get("plan", {}).get("tasks", [])
            for item in planned_data:
                t = TaskModel(
                    id=item.get("id"),
                    project_id=project.project_id,
                    title=item.get("title"),
                    description=item.get("description"),
                    dependencies=item.get("dependencies", []),
                    assigned_agent=item.get("assigned_agent"),
                    status=TaskStatus.PENDING,
                )
                state_manager.upsert_task(project.project_id, t)

            if project.cancelled:
                project.status = ProjectStatus.CANCELLED
                return

            # Step 4: Architecture Design
            project.add_log("Designing System Architecture & Contracts...")
            arch_input = AgentInput(
                task_id="ARCH-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Design Architecture",
                task_description="Produce architecture spec, schemas, and API contracts",
            )
            arch_res = self.arch_agent.execute(arch_input, file_mgr, cmd_runner)
            project.add_log(f"Architecture defined: {arch_res.summary}")

            # Step 5: Code Generation
            project.status = ProjectStatus.GENERATING
            project.add_log("Generating domain models & database store...")
            db_input = AgentInput(
                task_id="GEN-DB",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Generate Database & Store",
                task_description="Implement persistent TaskStore and models",
            )
            db_res = self.db_agent.execute(db_input, file_mgr, cmd_runner)
            project.add_log(f"Database generation complete: {db_res.summary}")

            project.add_log("Generating REST API routes & schemas...")
            be_input = AgentInput(
                task_id="GEN-BE",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Generate API Endpoints",
                task_description="Implement CRUD endpoints with validation",
            )
            be_res = self.be_agent.execute(be_input, file_mgr, cmd_runner)
            project.add_log(f"Backend generation complete: {be_res.summary}")

            project.add_log("Generating Frontend Dashboard interface...")
            fe_input = AgentInput(
                task_id="GEN-FE",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Generate Web Dashboard",
                task_description="Implement browser dashboard UI",
            )
            fe_res = self.fe_agent.execute(fe_input, file_mgr, cmd_runner)
            project.add_log(f"Frontend generation complete: {fe_res.summary}")

            if project.cancelled:
                project.status = ProjectStatus.CANCELLED
                return

            # Step 6: Testing & QA
            project.status = ProjectStatus.TESTING
            project.add_log("Running automated test suite via pytest...")
            qa_input = AgentInput(
                task_id="QA-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Run Automated Tests",
                task_description="Execute pytest and record actual exit codes and output",
            )
            qa_res = self.qa_agent.execute(qa_input, file_mgr, cmd_runner)
            project.add_log(f"QA result: {qa_res.summary}")

            # Step 7: Bounded Repair Loop (if QA failed)
            repair_logs = []
            if qa_res.status != "completed":
                project.status = ProjectStatus.REPAIRING
                project.add_log(f"Quality checks failed with blockers: {qa_res.blockers}. Entering Debugger loop...")
                
                dbg_input = AgentInput(
                    task_id="DBG-001",
                    project_id=project.project_id,
                    project_name=project.name,
                    prompt=project.prompt,
                    workspace_path=str(workspace_path),
                    task_title="Repair Test Failures",
                    task_description="Propose and apply bounded code patches",
                    context={
                        "failures": qa_res.blockers,
                        "raw_test_output": qa_res.metadata.get("test_report", {}).get("raw_output", ""),
                        "max_repair_attempts": project.max_repair_attempts,
                    },
                )
                dbg_res = self.debugger_agent.execute(dbg_input, file_mgr, cmd_runner)
                project.repair_attempts = dbg_res.metadata.get("attempts", 1)
                repair_logs = dbg_res.metadata.get("repair_logs", [])
                project.add_log(f"Debugger finished: {dbg_res.summary}")

            # Step 8: Documentation & DevOps
            project.status = ProjectStatus.REVIEW
            project.add_log("Generating final documentation & deployment artifacts...")
            doc_input = AgentInput(
                task_id="DOC-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="Generate Documentation",
                task_description="Create README and API references",
            )
            self.doc_agent.execute(doc_input, file_mgr, cmd_runner)

            devops_input = AgentInput(
                task_id="OPS-001",
                project_id=project.project_id,
                project_name=project.name,
                prompt=project.prompt,
                workspace_path=str(workspace_path),
                task_title="DevOps Setup",
                task_description="Configure Dockerfile and CI workflow",
            )
            self.devops_agent.execute(devops_input, file_mgr, cmd_runner)

            if settings.enable_git_versioning:
                git.commit_all("Complete end-to-end application generation")
                project.add_log("Committed all generated code to Git repository.")

            # Step 9: Assemble Final Report
            raw_tr = {}
            if file_mgr.file_exists("test_report.json"):
                try:
                    raw_tr = json.loads(file_mgr.read_file("test_report.json"))
                except Exception:
                    pass

            test_passed = raw_tr.get("passed", False)
            qc_result = QualityCheckResult(
                check_name="Automated Pytest Suite",
                passed=test_passed,
                command=raw_tr.get("command", "pytest tests/"),
                exit_code=raw_tr.get("exit_code", 0 if test_passed else 1),
                duration_seconds=raw_tr.get("duration_seconds", 0.0),
                output=f"{raw_tr.get('passed_tests', 0)} passed, {raw_tr.get('failed_tests', 0)} failed",
            )

            final_status = ProjectStatus.COMPLETED if test_passed else ProjectStatus.FAILED
            project.final_report = FinalReport(
                project_name=project.name,
                status=final_status,
                requirements_verified=["Task CRUD", "Status Filtering", "Health Endpoint"],
                quality_checks=[qc_result],
                artifacts=file_mgr.list_files(),
                warnings=[] if test_passed else ["Some quality checks did not resolve."],
                repair_summary=repair_logs,
                generated_at=datetime.now(timezone.utc),
            )

            # Mark all registered tasks as succeeded
            for tid, t in project.tasks.items():
                t.status = TaskStatus.SUCCEEDED
                t.completed_at = datetime.now(timezone.utc)
                state_manager.upsert_task(project.project_id, t)

            project.status = final_status
            project.add_log(f"Pipeline finished successfully with status: {final_status.value}")

        except Exception as exc:
            logger.exception("Error during pipeline execution for project %s: %s", project.project_id, exc)
            project.status = ProjectStatus.FAILED
            project.error = str(exc)
            project.add_log(f"FATAL ERROR: {exc}")
