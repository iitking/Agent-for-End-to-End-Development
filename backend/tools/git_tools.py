import logging
from pathlib import Path
from typing import Optional
from backend.tools.command_runner import CommandResult, CommandRunner

logger = logging.getLogger("tools.git_tools")


class GitTools:
    """Provides controlled Git operations inside the project workspace."""

    def __init__(self, workspace_root: Path, command_runner: Optional[CommandRunner] = None):
        self.workspace_root = workspace_root.resolve()
        self.runner = command_runner or CommandRunner(self.workspace_root)

    def init_repo(self) -> CommandResult:
        res = self.runner.run("git init")
        if res.passed:
            # Set local committer identity so commits don't fail in fresh/CI environments
            self.runner.run("git config user.name 'DevAgent'")
            self.runner.run("git config user.email 'devagent@local.internal'")
        return res

    def commit_all(self, message: str) -> CommandResult:
        add_res = self.runner.run("git add .")
        if not add_res.passed:
            return add_res
        
        # Escape quotes in message
        safe_msg = message.replace('"', '\\"')
        return self.runner.run(f'git commit -m "{safe_msg}"')

    def create_branch(self, branch_name: str) -> CommandResult:
        clean_branch = branch_name.replace(" ", "-").replace("'", "").replace('"', "")
        return self.runner.run(f"git checkout -b {clean_branch}")

    def get_diff(self) -> str:
        res = self.runner.run("git diff")
        return res.stdout

    def get_status(self) -> str:
        res = self.runner.run("git status --short")
        return res.stdout
