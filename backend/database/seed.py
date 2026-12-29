"""Development-only database seed script with synthetic sample data."""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    ApprovalRecord,
    ApprovedScope,
    BriefVersion,
    ClientResponse,
    Evidence,
    FeasibilityAssessment,
    Project,
    ProjectRequest,
    Question,
    Requirement,
    Scenario,
    ScopeChange,
    User,
)
from database.init_db import init_db  # noqa: E402


def seed_database(db: Session) -> None:
    """Insert synthetic development seed data idempotently."""
    existing_user = db.query(User).filter(User.email == "demo@briefready.local").first()
    if existing_user:
        return

    dev_password = os.getenv("DEV_SEED_PASSWORD", "DevSeedPass123!")
    user = User(
        email="demo@briefready.local",
        full_name="Demo Architect",
        hashed_password=hash_password(dev_password),
        role="developer",
        organization="Team Commit2.0",
    )
    db.add(user)
    db.flush()

    project = Project(
        owner_id=user.id,
        title="Client Portal & Billing Hub",
        client_name="Northwind Retail",
        client_email="pm@northwind.example",
        summary="Self-service customer portal with Stripe invoicing.",
        status="in_review",
    )
    db.add(project)
    db.flush()

    db.add(
        ProjectRequest(
            project_id=project.id,
            source_type="email",
            raw_content=(
                "We need a modern customer portal where clients can view invoices and pay via Stripe. "
                "It should be very fast and launch within 6 weeks."
            ),
            sender_name="Northwind PM",
            status="analyzed",
        )
    )

    req_confirmed = Requirement(
        project_id=project.id,
        title="Stripe Invoice Payment Integration",
        description="Customers can view and pay open invoices via Stripe.",
        category="confirmed",
        priority="high",
        confidence_score=0.95,
    )
    req_unclear = Requirement(
        project_id=project.id,
        title="Performance SLA ('very fast')",
        description="Needs concrete latency and concurrent-user target.",
        category="unclear",
        priority="medium",
        confidence_score=0.45,
    )
    req_missing = Requirement(
        project_id=project.id,
        title="Role-Based Access & Password Reset",
        description="Standard auth recovery and admin permissions not specified.",
        category="missing",
        priority="high",
        confidence_score=0.20,
    )
    db.add_all([req_confirmed, req_unclear, req_missing])
    db.flush()

    db.add(
        Evidence(
            project_id=project.id,
            requirement_id=req_confirmed.id,
            quote_text="clients can view invoices and pay via Stripe.",
            source_reference="Email #1",
        )
    )
    db.add(
        Evidence(
            project_id=project.id,
            requirement_id=req_unclear.id,
            quote_text="It should be very fast and launch within 6 weeks.",
            source_reference="Email #1",
            vague_terms="fast",
        )
    )

    question = Question(
        project_id=project.id,
        requirement_id=req_unclear.id,
        question_text="What maximum concurrent user load and page response time do you expect?",
        rationale="Required for hosting and caching architecture.",
        rank_order=1,
    )
    db.add(question)
    db.flush()

    db.add(
        ClientResponse(
            project_id=project.id,
            question_id=question.id,
            responder_name="Northwind PM",
            response_summary="Around 200 daily users; sub-1s dashboard load is ideal.",
            understanding_rating=88.0,
        )
    )

    db.add(
        Scenario(
            project_id=project.id,
            title="Failed Stripe Webhook",
            scenario_prompt="What should happen if a Stripe payment webhook is delayed?",
            edge_case_category="billing",
            available_options='["Show pending state + retry", "Manual admin reconciliation"]',
            risk_level="high",
        )
    )

    db.add(
        FeasibilityAssessment(
            project_id=project.id,
            client_budget=15000.0,
            estimated_budget=16500.0,
            client_timeline_weeks=6,
            estimated_weeks=7,
            feasibility_score=80.0,
            budget_assessment="tight",
            timeline_assessment="tight",
            feature_assessment="feasible",
            risk_summary="6-week launch is tight if custom reporting is included in Phase 1.",
            recommendations="Defer custom CSV report builder to Phase 2.",
        )
    )

    scope = ApprovedScope(
        project_id=project.id,
        scope_title="Phase 1 Customer Portal & Stripe Checkout",
        scope_details="Auth, invoice list, Stripe payment flow.",
        baseline_hours=180.0,
        baseline_cost=15000.0,
    )
    db.add(scope)
    db.flush()

    db.add(
        ScopeChange(
            project_id=project.id,
            scope_id=scope.id,
            change_title="Add Multi-Currency Support",
            impact_hours=24.0,
            impact_cost=2400.0,
            impact_timeline_days=5,
            requested_by="Northwind PM",
        )
    )

    brief = BriefVersion(
        project_id=project.id,
        version_number=1,
        title="Northwind Portal Brief v1",
        content_markdown="# Project Brief\n\n## Confirmed Scope\n- Stripe invoice payments\n",
        mutual_understanding_score=88.0,
        status="approved",
    )
    db.add(brief)
    db.flush()

    db.add(
        ApprovalRecord(
            project_id=project.id,
            brief_version_id=brief.id,
            approver_id=user.id,
            approver_name="Demo Architect",
            approver_role="developer",
            decision="approved",
            comments="Baseline brief ready for client sign-off.",
        )
    )
    db.commit()


if __name__ == "__main__":
    init_db()
    with SessionLocal() as session:
        seed_database(session)
    print("Development seed data applied.")
