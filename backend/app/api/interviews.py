import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.db.types import utc_now
from app.models.interview import InterviewQuestion, InterviewSession
from app.schemas.interview import (
    InterviewConfigurationResponse,
    InterviewQuestionResponse,
    InterviewSessionResponse,
    InterviewStartRequest,
    InterviewStartResponse,
)
from app.services.mock_question_provider import MockQuestionProvider
from app.services.question_provider import QuestionProvider, QuestionProviderError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/interviews", tags=["interviews"])


def get_question_provider() -> QuestionProvider:
    return MockQuestionProvider()


@router.post(
    "/start",
    response_model=InterviewStartResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_interview(
    configuration: InterviewStartRequest,
    db: Session = Depends(get_db),
    question_provider: QuestionProvider = Depends(get_question_provider),
) -> InterviewStartResponse:
    try:
        with db.begin():
            generated_questions = question_provider.generate_questions(configuration)
            if (
                len(generated_questions) != configuration.question_count
                or any(
                    not question.question_text.strip() or not question.topic.strip()
                    for question in generated_questions
                )
            ):
                raise QuestionProviderError(
                    "The question provider returned an incomplete result."
                )

            started_at = utc_now()
            session = InterviewSession(
                topics=list(configuration.topics),
                custom_topic=configuration.custom_topic,
                difficulty=configuration.difficulty,
                question_count=configuration.question_count,
                status="in_progress",
                created_at=started_at,
                started_at=started_at,
            )
            session.questions = [
                InterviewQuestion(
                    question_text=question.question_text.strip(),
                    topic=question.topic.strip(),
                    question_order=index,
                    status="asked" if index == 1 else "pending",
                )
                for index, question in enumerate(generated_questions, start=1)
            ]
            db.add(session)
            db.flush()
            first_question = session.questions[0]
    except QuestionProviderError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The question provider could not fulfil this request.",
        ) from error
    except SQLAlchemyError as error:
        logger.exception("Could not persist interview session.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The interview session could not be saved.",
        ) from error

    return InterviewStartResponse(
        session_id=session.id,
        status=session.status,
        configuration=InterviewConfigurationResponse(
            topics=session.topics,
            custom_topic=session.custom_topic,
            difficulty=session.difficulty,
            question_count=session.question_count,
        ),
        first_question=InterviewQuestionResponse.model_validate(first_question),
    )


@router.get(
    "/{session_id}",
    response_model=InterviewSessionResponse,
)
def get_interview(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> InterviewSessionResponse:
    statement = (
        select(InterviewSession)
        .options(selectinload(InterviewSession.questions))
        .where(InterviewSession.id == session_id)
    )
    session = db.scalar(statement)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview session not found.",
        )

    return InterviewSessionResponse(
        session_id=session.id,
        status=session.status,
        configuration=InterviewConfigurationResponse(
            topics=session.topics,
            custom_topic=session.custom_topic,
            difficulty=session.difficulty,
            question_count=session.question_count,
        ),
        created_at=session.created_at,
        started_at=session.started_at,
        ended_at=session.ended_at,
        questions=[
            InterviewQuestionResponse.model_validate(question)
            for question in sorted(session.questions, key=lambda item: item.question_order)
        ],
    )
