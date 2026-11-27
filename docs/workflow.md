# End-to-End Workflow & Lifecycle

This document describes the execution lifecycle from user prompt submission to release verification.

```
+-----------------------------------------------------------------------------------+
|                                  USER PROMPT                                      |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 1. WORKSPACE INITIALIZATION                                                       |
|    - Create dedicated workspace directory in generated_projects/<project_id>       |
|    - Scaffold starter template (fastapi-starter)                                   |
|    - Initialize Git repository and commit baseline skeleton                      |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 2. REQUIREMENT ENGINEERING (RequirementsAgent)                                   |
|    - Extract functional & non-functional requirements                             |
|    - Formulate explicit acceptance criteria checklist                             |
|    - Generate requirements.json & requirements.md                                 |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 3. TASK PLANNING & DEPENDENCY GRAPH (PlannerAgent)                                |
|    - Break work into DAG tasks (TASK-001, TASK-002, ...)                         |
|    - Define assigned specialist agent, expected artifacts, completion criteria    |
|    - Generate plan.json                                                           |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 4. SYSTEM ARCHITECTURE & CONTRACTS (ArchitectAgent)                               |
|    - Define data models, REST endpoints, and schema boundaries                    |
|    - Generate architecture.md & api_contracts.json                                |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 5. CODE GENERATION                                                                |
|    - DatabaseAgent: app/models/task.py, app/services/task_store.py                |
|    - BackendAgent: app/schemas/task.py, app/routes/tasks.py, app/main.py           |
|    - FrontendAgent: static/index.html web console                                 |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 6. QUALITY ASSURANCE (QAAgent)                                                    |
|    - Author comprehensive pytest integration suite (tests/test_tasks.py)          |
|    - Execute python -m pytest tests -v                                            |
|    - Capture real exit codes, standard output, duration, and test counts          |
|    - Generate test_report.json                                                    |
+-----------------------------------------------------------------------------------+
                                          |
                       +------------------+------------------+
                       |                                     |
                [Checks Pass]                          [Checks Fail]
                       |                                     |
                       |                                     v
                       |                   +------------------------------------+
                       |                   | 7. BOUNDED REPAIR (DebuggerAgent)  |
                       |                   |    - Retry budget check (<= max)   |
                       |                   |    - Analyze failures & traceback  |
                       |                   |    - Propose minimal code patch    |
                       |                   |    - Apply patch via FileManager   |
                       |                   |    - Re-test immediately           |
                       |                   +------------------------------------+
                       |                                     |
                       +<------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 8. DOCUMENTATION & PACKAGING (DocumentationAgent & DevOpsAgent)                   |
|    - Generate production README.md with setup, API endpoints, and test status     |
|    - Generate Dockerfile, compose.yaml, and .github/workflows/ci.yml              |
|    - Git commit all generated artifacts                                           |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| 9. FINAL VERIFICATION REPORT & DELIVERY                                           |
|    - Collate real test evidence and list of generated artifacts                   |
|    - Transition state to COMPLETED (or COMPLETED_WITH_WARNINGS)                   |
+-----------------------------------------------------------------------------------+
```
