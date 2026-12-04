from datetime import datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.api.interviews import get_question_provider
from app.main import app
from app.models.interview import InterviewAnswer, InterviewQuestion, InterviewSession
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
    assert body["progress"] == {
        "total_question_count": 10,
        "answered_count": 0,
        "skipped_count": 0,
        "remaining_pending_count": 9,
    }


def _start_interview(client: TestClient) -> tuple[str, dict[str, object]]:
    started = client.post("/api/interviews/start", json=VALID_REQUEST)
    assert started.status_code == 201
    session_id = started.json()["session_id"]
    session_response = client.get(f"/api/interviews/{session_id}")
    assert session_response.status_code == 200
    return session_id, session_response.json()


def test_answer_submission_saves_transcript_and_advances(
    client: TestClient,
) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]

    response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": question_id, "transcript": "  A considered answer.  "},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["answer"]["question_id"] == question_id
    assert body["answer"]["transcript"] == "  A considered answer.  "
    submitted_at = datetime.fromisoformat(
        body["answer"]["submitted_at"].replace("Z", "+00:00")
    )
    assert submitted_at.utcoffset() == timedelta(0)
    assert body["next_question"]["question_order"] == 2
    assert body["next_question"]["status"] == "asked"
    assert body["progress"] == {
        "total_question_count": 10,
        "answered_count": 1,
        "skipped_count": 0,
        "remaining_pending_count": 8,
    }


def test_skip_advances_without_creating_answer(client: TestClient) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]

    response = client.post(
        f"/api/interviews/{session_id}/skip",
        json={"question_id": question_id},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["next_question"]["question_order"] == 2
    assert body["next_question"]["status"] == "asked"
    assert body["progress"]["skipped_count"] == 1
    assert body["progress"]["remaining_pending_count"] == 8
    updated = client.get(f"/api/interviews/{session_id}").json()
    assert updated["questions"][0]["status"] == "skipped"
    assert updated["questions"][0]["answer"] is None


def test_end_marks_pending_questions_skipped_and_is_idempotent(
    client: TestClient,
) -> None:
    session_id, session_body = _start_interview(client)
    first_question_id = session_body["questions"][0]["id"]
    answered = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": first_question_id, "transcript": "My answer"},
    )
    assert answered.status_code == 200

    ended = client.post(f"/api/interviews/{session_id}/end")

    assert ended.status_code == 200
    body = ended.json()
    assert body["status"] == "completed"
    ended_at = datetime.fromisoformat(body["ended_at"].replace("Z", "+00:00"))
    assert ended_at.utcoffset() == timedelta(0)
    assert body["progress"] == {
        "total_question_count": 10,
        "answered_count": 1,
        "skipped_count": 9,
        "remaining_pending_count": 0,
    }
    ended_again = client.post(f"/api/interviews/{session_id}/end")
    assert ended_again.status_code == 200
    assert ended_again.json()["ended_at"] == body["ended_at"]

    session_after_end = client.get(f"/api/interviews/{session_id}").json()
    assert session_after_end["questions"][0]["status"] == "answered"
    assert all(
        question["status"] == "skipped"
        for question in session_after_end["questions"][1:]
    )


def test_duplicate_answer_submission_is_rejected(client: TestClient) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]
    request = {"question_id": question_id, "transcript": "My answer"}
    assert client.post(f"/api/interviews/{session_id}/answers", json=request).status_code == 200

    response = client.post(f"/api/interviews/{session_id}/answers", json=request)

    assert response.status_code == 409


def test_empty_transcript_is_rejected(client: TestClient) -> None:
    session_id, session_body = _start_interview(client)

    response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": session_body["questions"][0]["id"], "transcript": " \t\n"},
    )

    assert response.status_code == 422


def test_question_from_another_session_is_not_found(client: TestClient) -> None:
    session_id, _ = _start_interview(client)
    _, other_session = _start_interview(client)

    response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={
            "question_id": other_session["questions"][0]["id"],
            "transcript": "My answer",
        },
    )

    assert response.status_code == 404


def test_only_currently_asked_question_can_be_answered_or_skipped(
    client: TestClient,
) -> None:
    session_id, session_body = _start_interview(client)
    pending_question_id = session_body["questions"][1]["id"]

    answer_response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": pending_question_id, "transcript": "My answer"},
    )
    skip_response = client.post(
        f"/api/interviews/{session_id}/skip",
        json={"question_id": pending_question_id},
    )

    assert answer_response.status_code == 409
    assert skip_response.status_code == 409


@pytest.mark.parametrize("endpoint", ["answers", "skip"])
def test_answer_and_skip_are_rejected_after_completion(
    client: TestClient, endpoint: str
) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]
    assert client.post(f"/api/interviews/{session_id}/end").status_code == 200
    body: dict[str, object] = {"question_id": question_id}
    if endpoint == "answers":
        body["transcript"] = "My answer"

    response = client.post(f"/api/interviews/{session_id}/{endpoint}", json=body)

    assert response.status_code == 409


def test_get_session_includes_saved_answer(client: TestClient) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]
    response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": question_id, "transcript": "Persistent transcript"},
    )
    assert response.status_code == 200

    retrieved = client.get(f"/api/interviews/{session_id}")

    assert retrieved.status_code == 200
    body = retrieved.json()
    first_question = body["questions"][0]
    assert first_question["status"] == "answered"
    assert first_question["answer"]["transcript"] == "Persistent transcript"
    submitted_at = datetime.fromisoformat(
        first_question["answer"]["submitted_at"].replace("Z", "+00:00")
    )
    assert submitted_at.utcoffset() == timedelta(0)
    assert body["progress"]["answered_count"] == 1


def test_answer_database_failure_rolls_back_question_transition(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
) -> None:
    session_id, session_body = _start_interview(client)
    question_id = session_body["questions"][0]["id"]
    with test_session_factory() as session:
        session.execute(
            text(
                """
                CREATE TRIGGER fail_answer_insert
                BEFORE INSERT ON interview_answers
                BEGIN
                    SELECT RAISE(ABORT, 'simulated answer insert failure');
                END;
                """
            )
        )
        session.commit()

    response = client.post(
        f"/api/interviews/{session_id}/answers",
        json={"question_id": question_id, "transcript": "My answer"},
    )

    assert response.status_code == 500
    with test_session_factory() as session:
        question = session.scalar(
            select(InterviewQuestion).where(InterviewQuestion.id == UUID(question_id))
        )
        assert question is not None
        assert question.status == "asked"
        assert session.scalar(select(func.count()).select_from(InterviewAnswer)) == 0
        next_question = session.scalar(
            select(InterviewQuestion).where(
                InterviewQuestion.session_id == UUID(session_id),
                InterviewQuestion.question_order == 2,
            )
        )
        assert next_question is not None
        assert next_question.status == "pending"


@pytest.mark.parametrize(
    ("difficulty", "first_question"),
    [
        ("beginner", "What role does the JVM play when it runs a Java program?"),
        (
            "intermediate",
            "Given `int x = 5; System.out.println(x++ + ++x);`, what does Java print and why?",
        ),
        (
            "advanced",
            "Why does declaring a Java field `volatile` not make `count++` an atomic operation?",
        ),
    ],
)
def test_mock_provider_supports_all_topics_and_difficulty_levels(
    difficulty: str, first_question: str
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
    assert questions[0].question_text == first_question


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
