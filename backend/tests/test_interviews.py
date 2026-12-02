from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.api.interviews import get_question_provider
from app.main import app
from app.models.interview import InterviewQuestion, InterviewSession
from app.schemas.interview import InterviewStartRequest, TOPIC_LABELS
from app.services.mock_question_provider import MockQuestionProvider
from app.services.question_provider import (
    GeneratedQuestion,
    QuestionProvider,
    QuestionProviderError,
)

VALID_REQUEST = {
    "topics": ["java", "operating-systems"],
    "custom_topic": "Spring Boot",
    "difficulty": "intermediate",
    "question_count": 10,
}


def test_start_creates_session_and_first_question(client: TestClient) -> None:
    response = client.post("/api/interviews/start", json=VALID_REQUEST)

    assert response.status_code == 201
    body = response.json()
    assert body["session_id"]
    assert body["status"] == "in_progress"
    assert body["configuration"] == VALID_REQUEST
    assert body["first_question"]["question_order"] == 1
    assert body["first_question"]["status"] == "asked"
    assert body["first_question"]["topic"] == "Java"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("topics", ["not-a-supported-topic"]),
        ("difficulty", "expert"),
        ("question_count", 7),
    ],
)
def test_rejects_invalid_configuration_values(
    client: TestClient, field: str, value: object
) -> None:
    request = {**VALID_REQUEST, field: value}

    response = client.post("/api/interviews/start", json=request)

    assert response.status_code == 422


def test_rejects_empty_topic_configuration(client: TestClient) -> None:
    request = {
        **VALID_REQUEST,
        "topics": [],
        "custom_topic": " \t ",
    }

    response = client.post("/api/interviews/start", json=request)

    assert response.status_code == 422


@pytest.mark.parametrize("custom_topic", ["Java", "java", "  jAvA  "])
def test_rejects_custom_topic_matching_selected_topic(
    client: TestClient, custom_topic: str
) -> None:
    request = {**VALID_REQUEST, "topics": ["java"], "custom_topic": custom_topic}

    response = client.post("/api/interviews/start", json=request)

    assert response.status_code == 422


def test_get_returns_404_for_unknown_session(client: TestClient) -> None:
    response = client.get(f"/api/interviews/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Interview session not found."


def test_get_returns_exact_ordered_questions(client: TestClient) -> None:
    created = client.post("/api/interviews/start", json=VALID_REQUEST)
    session_id = created.json()["session_id"]

    response = client.get(f"/api/interviews/{session_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["configuration"] == VALID_REQUEST
    assert body["status"] == "in_progress"
    created_at = datetime.fromisoformat(body["created_at"].replace("Z", "+00:00"))
    started_at = datetime.fromisoformat(body["started_at"].replace("Z", "+00:00"))
    assert created_at.utcoffset() == timedelta(0)
    assert started_at.utcoffset() == timedelta(0)
    assert created_at == started_at
    assert body["ended_at"] is None
    assert len(body["questions"]) == 10
    assert [question["question_order"] for question in body["questions"]] == list(
        range(1, 11)
    )
    assert [question["status"] for question in body["questions"]] == [
        "asked",
        *(["pending"] * 9),
    ]
    assert "Spring Boot" in {question["topic"] for question in body["questions"]}


@pytest.mark.parametrize(
    ("difficulty", "guidance"),
    [
        ("beginner", "define key terms"),
        ("intermediate", "compare viable approaches"),
        ("advanced", "evaluate edge cases"),
    ],
)
def test_mock_provider_supports_all_topics_and_difficulties(
    difficulty: str, guidance: str
) -> None:
    topics = list(TOPIC_LABELS)
    configuration = InterviewStartRequest(
        topics=topics,
        custom_topic="Spring Boot",
        difficulty=difficulty,
        question_count=15,
    )

    questions = MockQuestionProvider().generate_questions(configuration)

    assert len(questions) == 15
    assert {question.topic for question in questions} == {
        *TOPIC_LABELS.values(),
        "Spring Boot",
    }
    assert guidance in questions[0].question_text


def test_provider_failure_rolls_back_and_hides_internal_error(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    class FailingProvider(QuestionProvider):
        def generate_questions(
            self, configuration: InterviewStartRequest
        ) -> list[GeneratedQuestion]:
            del configuration
            raise QuestionProviderError("provider secret detail")

    app.dependency_overrides[get_question_provider] = FailingProvider
    response = client.post("/api/interviews/start", json=VALID_REQUEST)

    assert response.status_code == 503
    assert "provider secret detail" not in response.text
    with test_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(InterviewSession)) == 0
        assert session.scalar(select(func.count()).select_from(InterviewQuestion)) == 0


def test_database_failure_rolls_back_and_hides_internal_error(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    def fail_before_flush(*_args: object, **_kwargs: object) -> None:
        del _args, _kwargs
        raise SQLAlchemyError("database secret detail")

    session_class = test_session_factory.class_
    event.listen(session_class, "before_flush", fail_before_flush)
    try:
        response = client.post("/api/interviews/start", json=VALID_REQUEST)
    finally:
        event.remove(session_class, "before_flush", fail_before_flush)

    assert response.status_code == 500
    assert "database secret detail" not in response.text
    with test_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(InterviewSession)) == 0
        assert session.scalar(select(func.count()).select_from(InterviewQuestion)) == 0


def test_database_failure_after_session_insert_rolls_back(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    engine = test_session_factory.kw["bind"]
    assert engine is not None
    with test_session_factory() as session:
        session.execute(
            text(
                """
                CREATE TRIGGER fail_second_question
                BEFORE INSERT ON interview_questions
                WHEN NEW.question_order = 2
                BEGIN
                    SELECT RAISE(ABORT, 'simulated question insert failure');
                END;
                """
            )
        )
        session.commit()

    session_inserted = False

    def record_session_insert(*args: object) -> None:
        nonlocal session_inserted
        statement = args[2]
        if isinstance(statement, str) and statement.lstrip().lower().startswith(
            "insert into interview_sessions"
        ):
            session_inserted = True

    event.listen(engine, "after_cursor_execute", record_session_insert)
    try:
        response = client.post("/api/interviews/start", json=VALID_REQUEST)
    finally:
        event.remove(engine, "after_cursor_execute", record_session_insert)

    assert response.status_code == 500
    assert session_inserted
    with test_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(InterviewSession)) == 0
        assert session.scalar(select(func.count()).select_from(InterviewQuestion)) == 0


def test_deleting_session_cascades_to_questions(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    created = client.post("/api/interviews/start", json=VALID_REQUEST)
    session_id = UUID(created.json()["session_id"])

    with test_session_factory() as session:
        interview_session = session.get(InterviewSession, session_id)
        assert interview_session is not None
        session.delete(interview_session)
        session.commit()

    with test_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(InterviewQuestion)) == 0


def test_health_endpoint_remains_available(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
