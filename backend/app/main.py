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
from app.db.session import ensure_schema_current
from middleware.request_context import RequestContextMiddleware
from routes import (
    approvals as api_approvals,
    auth as api_auth,
    briefs as api_briefs,
    evidence as api_evidence,
    feasibility as api_feasibility,
    projects as api_projects,
    questions as api_questions,
    requirements as api_requirements,
    requests as api_requests,
    scenarios as api_scenarios,
    scope as api_scope,
    users as api_users,
    discovery,
    intelligence,
    matching,
    portal,
)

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

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    ensure_schema_current()

    # Versioned /api/v1/* routes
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

    # Resource-oriented /api/* routes
    for router in (
        api_auth.router,
        api_users.router,
        api_projects.router,
        api_requests.router,
        api_requirements.router,
        api_evidence.router,
        api_questions.router,
        api_scenarios.router,
        api_feasibility.router,
        api_scope.router,
        api_briefs.router,
        api_approvals.router,
    ):
        app.include_router(router)

    # Discovery and analysis endpoints share one implementation under both prefixes
    for base in ("/api", prefix):
        app.include_router(discovery.router, prefix=base)
        app.include_router(intelligence.router, prefix=base)
        app.include_router(portal.router, prefix=base)
        app.include_router(matching.router, prefix=base)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Basic liveness probe."""
        return {"status": "ok", "service": settings.APP_NAME}

    return app


app = create_application()
