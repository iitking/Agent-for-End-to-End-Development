from pathlib import Path
from backend.agents.debugger_agent import DebuggerAgent
from backend.schemas.agent_contract import AgentInput
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager


def test_debugger_agent_applies_fix(tmp_path: Path):
    fm = FileManager(tmp_path)
    cr = CommandRunner(tmp_path)

    # 1. Create failing calculator code and test
    fm.write_file("app/__init__.py", "")
    fm.write_file("app/calculator.py", "def add(a, b):\n    return a - b\n")
    fm.write_file(
        "tests/test_calc.py",
        "from app.calculator import add\ndef test_add():\n    assert add(2, 3) == 5\n",
    )

    inp = AgentInput(
        task_id="DBG-01",
        project_id="p1",
        project_name="CalcApp",
        prompt="Fix calculator",
        workspace_path=str(tmp_path),
        task_title="Fix subtract error",
        task_description="Replace minus with plus",
        context={
            "failures": ["assert add(2, 3) == 5"],
            "raw_test_output": "AssertionError: assert -1 == 5",
            "max_repair_attempts": 2,
        },
    )

    # 2. Invoke DebuggerAgent to apply fix and re-run tests
    agent = DebuggerAgent()
    result = agent.execute(inp, fm, cr)

    assert result.status == "completed"
    assert "Repaired failure" in result.summary
    assert "return a + b" in fm.read_file("app/calculator.py")
