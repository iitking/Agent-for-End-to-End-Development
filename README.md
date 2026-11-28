# Agent for End-to-End Development

An autonomous software engineering and delivery platform powered by multi-agent coordination. The system converts high-level natural language requirements into fully planned, architected, generated, tested, self-repaired, and packaged applications.

Instead of trusting natural language claims, the system executes real tests in isolated workspaces, captures actual exit codes and command outputs, applies bounded self-repair patches on failures, and enforces approval gates before releases.

---

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python: 3.11+](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-V2-E92063.svg)](https://docs.pydantic.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![pytest](https://img.shields.io/badge/pytest-8.x-0A9EDC.svg)](https://pytest.org/)
[![Tests](https://img.shields.io/badge/Tests-22%2F22%20Passing-brightgreen.svg)](#testing)
[![Agents](https://img.shields.io/badge/Agents-10%20Specialist-orange.svg)](#system-architecture--end-to-end-workflow)
[![LLM](https://img.shields.io/badge/LLM-OpenAI%20%7C%20Anthropic%20%7C%20Builtin-blueviolet.svg)](#quickstart)
[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF.svg)](.github/workflows/ci.yml)

---

## System Architecture & End-to-End Workflow

```mermaid
flowchart TD
    subgraph Client["1. Client Layer"]
        U["User Prompt"] --> UI["Web Dashboard Console"]
        U --> API_CLIENT["REST API Client / cURL"]
    end

    subgraph Backend["2. FastAPI Core Engine"]
        UI --> API["FastAPI Backend Server (:8000)"]
        API_CLIENT --> API
        API --> VAL["Pydantic V2 Request Validation"]
        VAL --> SM["Thread-Safe State Manager"]
    end

    subgraph Orchestration["3. Multi-Agent Orchestrator Pipeline"]
        SM --> REQ["Requirements Agent<br/>(requirements.json & requirements.md)"]
        REQ --> PLAN["Planner Agent<br/>(Dependency DAG in plan.json)"]
        PLAN --> ARCH["Architect Agent<br/>(architecture.md & api_contracts.json)"]
        ARCH --> ORCH["Workflow Orchestrator"]

        subgraph Generation["Code Generation Phase"]
            ORCH --> DB["Database Agent<br/>(Models & TaskStore)"]
            ORCH --> BE["Backend Agent<br/>(FastAPI CRUD Routes & Schemas)"]
            ORCH --> FE["Frontend Agent<br/>(Web Console in static/index.html)"]
        end

        DB --> WS["Project Workspace<br/>(generated_projects/proj_xxx/)"]
        BE --> WS
        FE --> WS

        subgraph Quality["Quality & Self-Repair Loop"]
            WS --> QA["QA Agent & Test Runner<br/>(python -m pytest tests/)"]
            QA -->|Tests Fail| DBG["Debugger Agent<br/>(Root-Cause Analysis & Atomic Patch)"]
            DBG -->|Apply Patch| WS
            DBG -->|Re-Test| QA
        end

        QA -->|Tests Pass or Budget Exhausted| DOC["Documentation Agent<br/>(Production README & API Reference)"]
        DOC --> OPS["DevOps Agent<br/>(Dockerfile, compose.yaml, CI/CD)"]
    end

    subgraph Delivery["4. Delivery & Quality Gates"]
        OPS --> REPORT["Release Verification Report<br/>(Real Pytest Evidence)"]
        REPORT --> GIT["Git Versioning & Commits"]
        GIT --> GATE{"Staging / Prod Deploy?"}
        GATE -->|Yes| APPROVAL["Human-in-the-Loop Approval"]
        GATE -->|No| DONE["Delivery Complete"]
        APPROVAL -->|Approved| PROD["Production Deployment"]
    end
```

---

## Key Features

- **End-to-End Pipeline**: Takes a prompt and coordinates 10 specialist agents through planning, architecture, implementation, testing, repair, and delivery.
- **Evidence-Based Quality Gates**: Does not guess or hallucinate test results; executes `pytest` directly in the generated workspace and parses return codes, failure tracebacks, and test durations.
- **Bounded Self-Repair Loop**: Automatically detects test failures, isolates root causes, synthesizes targeted code patches, applies them atomically, and verifies fixes up to the retry limit.
- **Strict Security Guardrails**:
  - `FileManager` prevents directory traversal (`../`) and enforces path containment.
  - `CommandRunner` permits only allowlisted binaries (`pytest`, `python`, `pip`, `ruff`, `git`).
  - Subprocess timeouts and stdout/stderr output caps prevent runaway resource consumption.
  - Staging/production releases mandate human approval.
- **Built-in Autonomous Code Engine**: Ships with a self-contained code generation engine — no paid API key required to run the full pipeline. Plug in OpenAI or Anthropic for LLM-enhanced output at any time.
- **Interactive Web Console**: Built-in dark dashboard with live status steppers, task graph viewer, log streaming, and manual approval triggers.

---

## Repository Structure

```text
.
├── backend/
│   ├── main.py                     # FastAPI application entrypoint & static mounting
│   ├── config.py                   # Pydantic Settings & environment configuration
│   ├── api/                        # REST endpoint routers (projects, tasks, runs)
│   ├── agents/                     # Specialist engineering agents
│   │   ├── base.py                 # Abstract base agent class
│   │   ├── requirements_agent.py   # Requirements engineering & acceptance criteria
│   │   ├── planner_agent.py        # Task decomposition & DAG scheduling
│   │   ├── architect_agent.py      # System architecture & API contracts
│   │   ├── database_agent.py       # Persistence models & store implementations
│   │   ├── backend_agent.py        # FastAPI routes, schemas & integration
│   │   ├── frontend_agent.py       # Web console generation
│   │   ├── qa_agent.py             # Test suite generation & pytest execution
│   │   ├── debugger_agent.py       # Failure analysis & bounded code repair
│   │   ├── documentation_agent.py  # Release README & documentation synthesis
│   │   └── devops_agent.py         # Dockerfile, Compose & CI workflow synthesis
│   ├── orchestrator/               # State machine, policies, and pipeline execution
│   ├── tools/                      # Secure file operations, command runner, test runner, git
│   ├── schemas/                    # Pydantic request/response & contract schemas
│   ├── services/                   # Project service & multi-provider LLM abstraction
│   └── tests/                      # Automated test suite (22 unit & integration tests)
├── frontend/                       # Interactive dashboard assets
│   └── static/index.html
├── templates/                      # Starter application skeletons
│   └── fastapi-starter/
├── generated_projects/             # Workspace output directory for generated applications
├── docs/                           # Architecture, workflow, and security specifications
│   ├── architecture.md
│   ├── workflow.md
│   └── security.md
├── scripts/                        # Utility scripts
│   ├── run_local.sh                # Local execution script
│   └── seed_demo.py                # Demonstration script
├── .github/workflows/ci.yml        # Continuous integration pipeline
├── .env.example                    # Environment variable template
├── Dockerfile                      # Engine container definition
├── compose.yaml                    # Docker Compose manifest
└── requirements.txt                # Pinned production dependencies
```

---

## Quickstart Guide

### 1. Prerequisites
- Python 3.11+ (tested on Python 3.12)
- Git

### 2. Installation
Clone the repository and set up a virtual environment:

```bash
git clone https://github.com/iitking/Agent-for-End-to-End-Development.git
cd Agent-for-End-to-End-Development

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configuration
Copy the sample environment file:

```bash
cp .env.example .env
```

The engine ships with a built-in autonomous code generation engine — no API key needed to run the full pipeline. To connect a real LLM, configure your provider in `.env`:

```ini
LLM_PROVIDER=openai     # or anthropic, builtin (default — no key required)
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

### 4. Running the Engine
Start the backend server using the run script:

```bash
./scripts/run_local.sh
```

Or run directly with uvicorn:

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser:
- **Interactive Web Dashboard**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive OpenAPI Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Engine health check and configuration status |
| `POST` | `/api/v1/projects` | Submit a prompt to start an end-to-end development run |
| `GET` | `/api/v1/projects` | List all active and completed projects |
| `GET` | `/api/v1/projects/{project_id}` | Retrieve project status, artifacts, and verification report |
| `GET` | `/api/v1/projects/{project_id}/tasks` | Retrieve task graph and execution statuses |
| `GET` | `/api/v1/projects/{project_id}/logs` | Stream project execution logs |
| `POST` | `/api/v1/projects/{project_id}/cancel` | Request cancellation of a running project |
| `POST` | `/api/v1/projects/{project_id}/approve` | Approve gated staging/production release |
| `GET` | `/api/v1/runs/metrics` | View system execution metrics and pass rates |

### Example Request

```bash
curl -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "TaskFlow Service",
    "prompt": "Build a task management service with user registration, task creation, editing, deletion, status filters, in-memory persistence, and automated tests.",
    "template": "fastapi-starter",
    "auto_repair": true
  }'
```

---

## Testing

Run the test suite with pytest:

```bash
pytest backend/tests/ -v
```

All 18 tests cover:
- Path traversal defense & security permissions
- Command allowlisting and timeout enforcement
- Requirements, Planner, Architect, and DevOps agent generation
- Self-repair loop and traceback patching
- End-to-end pipeline execution from scaffold to verified release
- FastAPI REST endpoints, status tracking, and metrics

---

## Docker Deployment

To build and run the engine in Docker:

```bash
docker compose up --build
```

---

## 👨💻 Author

<div align="center">

<a href="https://github.com/iitking">
  <img src="https://github.com/iitking.png" width="110" height="110" style="border-radius:50%" alt="Nivesh Kumar Meena" />
</a>

### **Nivesh Kumar Meena**

**AI Architect · MLOps Engineer** | B.Tech Electrical Engineering, **IIT Roorkee**

*Building agentic AI systems, RAG pipelines and production-ready ML.*

<a href="https://www.linkedin.com/in/nivesh-kumar-meena-a31465221/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn" /></a>
<a href="https://github.com/iitking"><img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" /></a>
<a href="mailto:niveshkr149@gmail.com"><img src="https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white" alt="Email" /></a>

<br/><br/>

⭐ **If you found this project useful, please give it a star!** ⭐

<sub>Open to AI/ML engineering opportunities and collaborations.</sub>

</div>

---

<div align="center">
  <sub>Made with ❤️ by <a href="https://github.com/iitking">Nivesh Kumar Meena</a> · © 2026 · MIT License</sub>
</div>

