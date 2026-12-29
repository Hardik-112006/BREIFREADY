"""FastAPI application entry point for BriefReady."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import (
    approvals,
    auth,
    briefs,
    evidence,
    feasibility,
    projects,
    questions,
    requirements,
    scenarios,
    scope,
    workflow,
)
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers

settings = get_settings()


def create_application() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "AI-powered project requirement intelligence and brief-generation platform. "
            "Core principle: AI suggests. Code checks. People decide."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    prefix = settings.API_V1_PREFIX
    app.include_router(auth.router, prefix=prefix)
    app.include_router(projects.router, prefix=prefix)
    app.include_router(requirements.router, prefix=prefix)
    app.include_router(evidence.router, prefix=prefix)
    app.include_router(questions.router, prefix=prefix)
    app.include_router(scenarios.router, prefix=prefix)
    app.include_router(feasibility.router, prefix=prefix)
    app.include_router(scope.router, prefix=prefix)
    app.include_router(briefs.router, prefix=prefix)
    app.include_router(approvals.router, prefix=prefix)
    app.include_router(workflow.router, prefix=prefix)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Basic liveness probe."""
        return {"status": "ok", "service": settings.APP_NAME}

    return app


app = create_application()
