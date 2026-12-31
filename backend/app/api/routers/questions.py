"""Clarification Question CRUD API routes."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.project import Project
from app.models.requirement import Question
from app.schemas.question import QuestionCreate, QuestionRead, QuestionUpdate
from app.services.analysis import sync_requirement_from_answer

router = APIRouter(prefix="/projects/{project_id}/questions", tags=["Questions"])


@router.get("", response_model=List[QuestionRead])
def list_questions(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> List[QuestionRead]:
    """List ranked clarification questions for a project."""
    items = (
        db.query(Question)
        .filter(Question.project_id == project.id)
        .order_by(Question.rank_order.asc(), Question.id.asc())
        .all()
    )
    return [QuestionRead.model_validate(item) for item in items]


@router.post("", response_model=QuestionRead, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> QuestionRead:
    """Create a clarification question."""
    item = Question(project_id=project.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return QuestionRead.model_validate(item)


@router.patch("/{question_id}", response_model=QuestionRead)
def update_question(
    question_id: int,
    payload: QuestionUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> QuestionRead:
    """Update a question or record a client answer."""
    item = (
        db.query(Question)
        .filter(Question.id == question_id, Question.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Question", question_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    if payload.answer_text is not None:
        sync_requirement_from_answer(db, project, item)
    db.commit()
    db.refresh(item)
    return QuestionRead.model_validate(item)


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(
    question_id: int,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> None:
    """Delete a clarification question."""
    item = (
        db.query(Question)
        .filter(Question.id == question_id, Question.project_id == project.id)
        .first()
    )
    if item is None:
        raise ResourceNotFoundError("Question", question_id)
    db.delete(item)
    db.commit()
