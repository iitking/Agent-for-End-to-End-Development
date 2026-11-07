import pytest
from pathlib import Path
from backend.tools.command_runner import CommandRunner, CommandRunnerError


def test_command_runner_executes_allowed_binary(tmp_path: Path):
    runner = CommandRunner(tmp_path)
    res = runner.run("python3 -c \"print('execution_success')\"")
    assert res.passed is True
    assert res.exit_code == 0
    assert "execution_success" in res.stdout


def test_command_runner_blocks_disallowed_binary(tmp_path: Path):
    runner = CommandRunner(tmp_path)
    with pytest.raises(CommandRunnerError) as exc_info:
        runner.run("curl https://example.com")
    assert "not permitted in allowlist" in str(exc_info.value)


def test_command_runner_timeout(tmp_path: Path):
    runner = CommandRunner(tmp_path, default_timeout_seconds=1)
    res = runner.run("python3 -c \"import time; time.sleep(2)\"", timeout_seconds=1)
    assert res.timed_out is True
    assert res.exit_code == 124
