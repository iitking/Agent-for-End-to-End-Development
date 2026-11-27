# Architecture Documentation

## Overview

The **Agent for End-to-End Development** coordinates specialized AI agents across discrete software lifecycle stages: requirement analysis, task planning, architecture design, code generation, quality assurance, bounded debugging, and delivery packaging.

## Core Architectural Layers

### 1. Presentation & API Layer (`backend/api/`)
- Built with **FastAPI** providing high-throughput async REST endpoints.
- Validates all request inputs via **Pydantic V2** models.
- Serves an interactive dark-mode dashboard at `/` for monitoring runs, inspecting task graphs, viewing streaming execution logs, and approving gated actions.

### 2. Orchestration Layer (`backend/orchestrator/`)
- **State Machine (`state.py`)**: Strict lifecycle transitions:
  `CREATED -> PLANNING -> GENERATING -> TESTING -> REPAIRING -> REVIEW -> WAITING_FOR_APPROVAL -> COMPLETED / FAILED`
- **Dependency Execution Graph (`workflow.py`)**: Schedules tasks based on topological dependency resolution, dispatches to specialist agents, and aggregates results.
- **Guardrails & Security Policies (`policies.py`)**: Enforces input limits, allowlisted templates, timeout budgets, and deployment approval checks.

### 3. Agent Workforce Layer (`backend/agents/`)
Specialized role agents inheriting from `BaseAgent`:
- `RequirementsAgent`: Transforms free-form natural language into structured requirements with functional/non-functional criteria and acceptance checklists.
- `PlannerAgent`: Decomposes requirements into ordered, verifiable DAG tasks.
- `ArchitectAgent`: Formulates technical stack choices, folder trees, data schemas, and API contracts.
- `DatabaseAgent`: Generates persistent models and thread-safe data stores.
- `BackendAgent`: Implements validated FastAPI route handlers and connects them to main routers.
- `FrontendAgent`: Constructs responsive single-page management interfaces.
- `QAAgent`: Executes pytest suites and records real command output, duration, and test counts.
- `DebuggerAgent`: Performs root-cause analysis on failing test runs and applies bounded, reviewable code patches up to the configured retry budget.
- `DocumentationAgent`: Generates release README, API specifications, and usage instructions.
- `DevOpsAgent`: Generates production Dockerfile, Compose manifests, and GitHub Actions CI pipelines.

### 4. Sandboxed Tooling Layer (`backend/tools/`)
- `FileManager`: Provides atomic file creation, reading, and patching with strict path containment checks to prevent directory traversal (`../`).
- `CommandRunner`: Restricts subprocess execution to a strict binary allowlist (`pytest`, `python`, `pip`, `git`, `ruff`), enforces timeouts, and truncates output buffers.
- `TestRunner`: Parses pytest output and produces structured summaries.
- `GitTools`: Automates local Git repository initialization, staging, branch isolation, and commits.
