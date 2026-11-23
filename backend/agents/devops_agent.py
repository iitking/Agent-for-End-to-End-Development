import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.devops")


class DevOpsAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="devops_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Configuring DevOps & CI/CD deployment files for: %s", task_input.project_name)

        # 1. Write Dockerfile
        dockerfile = """FROM python:3.11-slim as base

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \\
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
        file_manager.write_file("Dockerfile", dockerfile)

        # 2. Write compose.yaml
        compose = """services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - PORT=8000
    restart: unless-stopped
"""
        file_manager.write_file("compose.yaml", compose)

        # 3. Write GitHub Actions CI workflow
        ci_yaml = """name: Continuous Integration

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      - name: Run test suite
        run: pytest -v tests/
"""
        file_manager.write_file(".github/workflows/ci.yml", ci_yaml)

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary="Created Dockerfile, compose.yaml, and GitHub Actions CI workflow.",
            files_changed=["Dockerfile", "compose.yaml", ".github/workflows/ci.yml"],
        )
