"""Question CRUD routes under /api/questions."""

from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import ResourceNotFoundError
from app.db.session import get_db
from app.models.requirement import Question
from app.models.user import User
from app.schemas.question import QuestionCreate, QuestionRead, QuestionUpdate
from app.services.analysis import sync_requirement_from_answer
from validators.request_validators import assert_project_owner

router = APIRouter(prefix="/api/questions", tags=["Questions (/api/questions)"])


@router.get("", response_model=List[QuestionRead])
def list_questions(
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[QuestionRead]:
    assert_project_owner(db, project_id, current_user)
    items = (
        db.query(Question)
        .filter(Question.project_id == project_id)
        .order_by(Question.rank_order.asc(), Question.id.asc())
        .all()
    )
    return [QuestionRead.model_validate(q) for q in items]


@router.post("", response_model=QuestionRead, status_code=status.HTTP_201_CREATED)
def create_question(
    payload: QuestionCreate,
    project_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QuestionRead:
    assert_project_owner(db, project_id, current_user)
    item = Question(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return QuestionRead.model_validate(item)


@router.patch("/{question_id}", response_model=QuestionRead)
def update_question(
    question_id: int,
    payload: QuestionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QuestionRead:
    item = db.query(Question).filter(Question.id == question_id).first()
    if item is None:
        raise ResourceNotFoundError("Question", question_id)
    project = assert_project_owner(db, item.project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    item.origin = "manual"  # keep human edits when the analysis is re-run
    if payload.answer_text is not None:
        sync_requirement_from_answer(db, project, item)
    db.commit()
    db.refresh(item)
    return QuestionRead.model_validate(item)
