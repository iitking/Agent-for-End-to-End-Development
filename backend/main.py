import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.api import projects_router, runs_router, tasks_router
from backend.config import settings

# Configure structured application logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("backend.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Agent Platform initialized successfully.")
    logger.info("LLM Provider: %s (model: %s)", settings.llm_provider, settings.llm_model)
    logger.info("Workspace directory: %s", settings.workspace_base_path)
    yield
    logger.info("Agent Platform shutting down.")


app = FastAPI(
    title="Agent for End-to-End Development",
    version="1.0.0",
    description="Multi-agent autonomous software engineering platform turning natural-language prompts into verified applications.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(projects_router)
app.include_router(tasks_router)
app.include_router(runs_router)


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "app_env": settings.app_env,
        "llm_provider": settings.llm_provider,
        "workspace_dir": str(settings.workspace_base_path),
    }


# Static frontend dashboard mounting
frontend_dir = (Path(__file__).parent.parent / "frontend" / "static").resolve()
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_dashboard():
        return FileResponse(frontend_dir / "index.html")
