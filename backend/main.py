import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from backend.api import projects_router, runs_router, tasks_router
from backend.config import settings
from backend.core.rate_limiter import SlidingWindowRateLimiter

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

rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def request_guard_and_rate_limit(request: Request, call_next):
    path = request.url.path

    # Enforce request body size guardrail on write methods
    if request.method in ("POST", "PUT", "PATCH"):
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            if int(content_length) > settings.max_request_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"detail": f"Request payload exceeds {settings.max_request_bytes} bytes limit."},
                )

    # Skip rate limiting for health checks and static dashboard assets
    if not settings.rate_limit_enabled or path == "/health" or path == "/" or path.startswith("/static"):
        return await call_next(request)

    is_create = request.method == "POST" and path == "/api/v1/projects"
    bucket_name = "create" if is_create else "api"
    limit = settings.rate_limit_create_requests if is_create else settings.rate_limit_requests
    key = f"{_client_ip(request)}:{bucket_name}"

    result = rate_limiter.check(key, limit=limit)
    if not result.allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Please retry later."},
            headers={
                "Retry-After": str(result.retry_after_seconds),
                "X-RateLimit-Limit": str(result.limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(result.reset_seconds),
            },
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(result.limit)
    response.headers["X-RateLimit-Remaining"] = str(result.remaining)
    response.headers["X-RateLimit-Reset"] = str(result.reset_seconds)
    return response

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
