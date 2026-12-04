import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.db.types import utc_now
from app.core.config import Settings, get_settings
from app.models.interview import (
    InterviewAnswer,
    InterviewQuestion,
    InterviewReport,
    InterviewSession,
    QuestionEvaluation,
)
from app.schemas.evaluation import (
    EvaluationScores,
    InterviewReportResponse,
    QuestionReportResponse,
)
from app.schemas.interview import (
    AnswerSubmissionRequest,
    AnswerSubmissionResponse,
    InterviewConfigurationResponse,
    InterviewEndResponse,
    InterviewProgressResponse,
    InterviewQuestionResponse,
    InterviewSessionResponse,
    InterviewStartRequest,
    InterviewStartResponse,
    SkipQuestionRequest,
    SkipQuestionResponse,
)
from app.services.mock_question_provider import MockQuestionProvider
from app.services.question_provider import QuestionProvider, QuestionProviderError
from app.services.evaluation_service import (
    EvaluationError,
    EvaluationInput,
    GroqEvaluationService,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/interviews", tags=["interviews"])


def get_question_provider() -> QuestionProvider:
    return MockQuestionProvider()


def get_evaluation_service(
    settings: Settings = Depends(get_settings),
) -> GroqEvaluationService:
    return GroqEvaluationService(settings)


def _get_progress(db: Session, session_id: UUID) -> InterviewProgressResponse:
    counts = db.execute(
        select(InterviewQuestion.status, func.count(InterviewQuestion.id))
        .where(InterviewQuestion.session_id == session_id)
        .group_by(InterviewQuestion.status)
    ).all()
    counts_by_status = dict(counts)
    return InterviewProgressResponse(
        total_question_count=sum(counts_by_status.values()),
        answered_count=counts_by_status.get("answered", 0),
        skipped_count=counts_by_status.get("skipped", 0),
        remaining_pending_count=counts_by_status.get("pending", 0),
    )


def _get_in_progress_session(db: Session, session_id: UUID) -> InterviewSession:
    interview_session = db.scalar(
        select(InterviewSession)
        .where(InterviewSession.id == session_id)
        .with_for_update()
    )
    if interview_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview session not found.",
        )
    if interview_session.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Interview session is not in progress.",
        )
    return interview_session


def _get_current_question(
    db: Session, session_id: UUID, question_id: UUID
) -> InterviewQuestion:
    question = db.scalar(
        select(InterviewQuestion)
        .where(
            InterviewQuestion.id == question_id,
            InterviewQuestion.session_id == session_id,
        )
        .with_for_update()
    )
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview question not found in this session.",
        )
    if question.status != "asked":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only the currently asked question can be changed.",
        )
    return question


def _advance_to_next_question(
    db: Session, session_id: UUID, current_order: int
) -> InterviewQuestion | None:
    next_question = db.scalar(
        select(InterviewQuestion)
        .where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.status == "pending",
            InterviewQuestion.question_order > current_order,
        )
        .order_by(InterviewQuestion.question_order)
        .limit(1)
        .with_for_update()
    )
    if next_question is not None:
        next_question.status = "asked"
    return next_question


def _database_error_response(
    error: SQLAlchemyError, message: str
) -> HTTPException:
    logger.exception(message)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=message,
    )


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


@router.post(
    "/{session_id}/answers",
    response_model=AnswerSubmissionResponse,
)
def submit_answer(
    session_id: UUID,
    request: AnswerSubmissionRequest,
    db: Session = Depends(get_db),
) -> AnswerSubmissionResponse:
    try:
        with db.begin():
            _get_in_progress_session(db, session_id)
            question = _get_current_question(db, session_id, request.question_id)
            answer = InterviewAnswer(
                question_id=question.id,
                transcript=request.transcript,
                submitted_at=utc_now(),
            )
            db.add(answer)
            question.status = "answered"
            next_question = _advance_to_next_question(
                db, session_id, question.question_order
            )
            db.flush()
            response = AnswerSubmissionResponse(
                answer=answer,
                next_question=(
                    InterviewQuestionResponse.model_validate(next_question)
                    if next_question is not None
                    else None
                ),
                progress=_get_progress(db, session_id),
            )
    except HTTPException:
        raise
    except IntegrityError as error:
        message = str(error.orig).lower()
        if (
            "uq_interview_answers_question_id" in message
            or "interview_answers.question_id" in message
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An answer has already been submitted for this question.",
            ) from error
        raise _database_error_response(
            error, "The answer could not be saved."
        ) from error
    except SQLAlchemyError as error:
        raise _database_error_response(
            error, "The answer could not be saved."
        ) from error

    return response


@router.post(
    "/{session_id}/skip",
    response_model=SkipQuestionResponse,
)
def skip_question(
    session_id: UUID,
    request: SkipQuestionRequest,
    db: Session = Depends(get_db),
) -> SkipQuestionResponse:
    try:
        with db.begin():
            _get_in_progress_session(db, session_id)
            question = _get_current_question(db, session_id, request.question_id)
            question.status = "skipped"
            next_question = _advance_to_next_question(
                db, session_id, question.question_order
            )
            db.flush()
            response = SkipQuestionResponse(
                next_question=(
                    InterviewQuestionResponse.model_validate(next_question)
                    if next_question is not None
                    else None
                ),
                progress=_get_progress(db, session_id),
            )
    except HTTPException:
        raise
    except SQLAlchemyError as error:
        raise _database_error_response(
            error, "The question could not be skipped."
        ) from error

    return response


@router.post(
    "/{session_id}/end",
    response_model=InterviewEndResponse,
)
def end_interview(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> InterviewEndResponse:
    try:
        with db.begin():
            interview_session = db.scalar(
                select(InterviewSession)
                .where(InterviewSession.id == session_id)
                .with_for_update()
            )
            if interview_session is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Interview session not found.",
                )
            if interview_session.status != "completed":
                interview_session.status = "completed"
                interview_session.ended_at = utc_now()
                db.execute(
                    update(InterviewQuestion)
                    .where(
                        InterviewQuestion.session_id == session_id,
                        InterviewQuestion.status.in_(("pending", "asked")),
                    )
                    .values(status="skipped")
                )
                db.flush()
            response = InterviewEndResponse(
                session_id=interview_session.id,
                status=interview_session.status,
                ended_at=interview_session.ended_at,
                progress=_get_progress(db, session_id),
            )
    except HTTPException:
        raise
    except SQLAlchemyError as error:
        raise _database_error_response(
            error, "The interview could not be ended."
        ) from error

    return response


def _report_response(
    interview_session: InterviewSession,
    report: InterviewReport,
) -> InterviewReportResponse:
    report_questions = [
        QuestionReportResponse(
            question_id=question.id,
            question_order=question.question_order,
            topic=question.topic,
            question_text=question.question_text,
            transcript=question.answer.transcript,
            scores=EvaluationScores(
                technical_accuracy=question.evaluation.technical_accuracy,
                depth=question.evaluation.depth,
                clarity=question.evaluation.clarity,
                relevance=question.evaluation.relevance,
                communication=question.evaluation.communication,
            ),
            feedback=question.evaluation.feedback,
            strengths=question.evaluation.strengths,
            improvements=question.evaluation.improvements,
        )
        for question in sorted(
            interview_session.questions, key=lambda item: item.question_order
        )
        if (
            question.status == "answered"
            and question.answer is not None
            and question.evaluation is not None
        )
    ]
    return InterviewReportResponse(
        session_id=interview_session.id,
        overall_score=report.overall_score,
        summary=report.summary,
        strengths=report.strengths,
        improvements=report.improvements,
        created_at=report.created_at,
        questions=report_questions,
    )


def _get_report_statement(session_id: UUID):
    return (
        select(InterviewSession)
        .options(
            selectinload(InterviewSession.report),
            selectinload(InterviewSession.questions).selectinload(
                InterviewQuestion.answer
            ),
            selectinload(InterviewSession.questions).selectinload(
                InterviewQuestion.evaluation
            ),
        )
        .where(InterviewSession.id == session_id)
    )


@router.post(
    "/{session_id}/evaluate",
    response_model=InterviewReportResponse,
)
def evaluate_interview(
    session_id: UUID,
    db: Session = Depends(get_db),
    evaluator: GroqEvaluationService = Depends(get_evaluation_service),
) -> InterviewReportResponse:
    interview_session = db.scalar(_get_report_statement(session_id))
    if interview_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview session not found.",
        )
    if interview_session.report is not None:
        return _report_response(interview_session, interview_session.report)
    if interview_session.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complete the interview before requesting a report.",
        )

    answered_questions = [
        question
        for question in interview_session.questions
        if question.status == "answered" and question.answer is not None
    ]
    if not answered_questions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="There are no answered questions to evaluate.",
        )

    evaluation_inputs = [
        EvaluationInput(
            question_id=str(question.id),
            question_text=question.question_text,
            transcript=question.answer.transcript,
        )
        for question in answered_questions
    ]
    answered_question_ids = {question.id for question in answered_questions}
    db.rollback()
    try:
        generated = evaluator.evaluate(evaluation_inputs)
    except EvaluationError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error

    expected_question_ids = answered_question_ids
    actual_question_ids = {
        UUID(evaluation.question_id)
        for evaluation in generated.question_evaluations
    }
    if (
        actual_question_ids != expected_question_ids
        or len(generated.question_evaluations) != len(expected_question_ids)
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI evaluation returned an incomplete or mismatched report. No scores were saved.",
        )

    evaluations_by_question_id = {
        UUID(evaluation.question_id): evaluation
        for evaluation in generated.question_evaluations
    }
    report = InterviewReport(
        session_id=session_id,
        overall_score=generated.overall_score,
        summary=generated.summary,
        strengths=generated.strengths,
        improvements=generated.improvements,
    )
    try:
        with db.begin():
            db.add(report)
            for question_id in answered_question_ids:
                evaluation = evaluations_by_question_id[question_id]
                db.add(
                    QuestionEvaluation(
                        question_id=question_id,
                        technical_accuracy=evaluation.scores.technical_accuracy,
                        depth=evaluation.scores.depth,
                        clarity=evaluation.scores.clarity,
                        relevance=evaluation.scores.relevance,
                        communication=evaluation.scores.communication,
                        feedback=evaluation.feedback,
                        strengths=evaluation.strengths,
                        improvements=evaluation.improvements,
                    )
                )
            db.flush()
    except IntegrityError as error:
        db.rollback()
        persisted_session = db.scalar(_get_report_statement(session_id))
        if persisted_session is not None and persisted_session.report is not None:
            return _report_response(persisted_session, persisted_session.report)
        raise _database_error_response(
            error, "The evaluation report could not be saved."
        ) from error
    except SQLAlchemyError as error:
        raise _database_error_response(
            error, "The evaluation report could not be saved."
        ) from error

    persisted_session = db.scalar(_get_report_statement(session_id))
    if persisted_session is None or persisted_session.report is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The evaluation report could not be retrieved after saving.",
        )
    return _report_response(persisted_session, persisted_session.report)


@router.get(
    "/{session_id}/report",
    response_model=InterviewReportResponse,
)
def get_interview_report(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> InterviewReportResponse:
    interview_session = db.scalar(_get_report_statement(session_id))
    if interview_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview session not found.",
        )
    if interview_session.report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview report has not been generated.",
        )
    return _report_response(interview_session, interview_session.report)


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
        .options(
            selectinload(InterviewSession.questions).selectinload(
                InterviewQuestion.answer
            )
        )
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
        progress=_get_progress(db, session.id),
    )
