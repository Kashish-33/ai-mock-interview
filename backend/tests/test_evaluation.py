import json
from uuid import UUID
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
import httpx
from groq import (
    APITimeoutError,
    InternalServerError,
    NotFoundError,
    RateLimitError,
)
from pydantic import ValidationError

from app.api.interviews import get_evaluation_service
from app.core.config import Settings
from app.main import app
from app.schemas.evaluation import (
    GeneratedEvaluationReport,
    GeneratedQuestionEvaluation,
)
from app.services.evaluation_service import (
    EvaluationError,
    EvaluationInput,
    GroqEvaluationService,
)

VALID_REQUEST = {
    "topics": ["java"],
    "custom_topic": None,
    "difficulty": "intermediate",
    "question_count": 5,
}


def _generated_report(question_ids: list[UUID]) -> GeneratedEvaluationReport:
    return GeneratedEvaluationReport(
        overall_score=8,
        summary="A clear answer with sound technical understanding.",
        strengths=["Explained the core concepts accurately."],
        improvements=["Add a concrete example."],
        question_evaluations=[
            GeneratedQuestionEvaluation(
                question_id=str(question_id),
                scores={
                    "technical_accuracy": 8,
                    "depth": 7,
                    "clarity": 9,
                    "relevance": 8,
                    "communication": 9,
                },
                feedback="The response was accurate and easy to follow.",
                strengths=["Clear explanation."],
                improvements=["Include an example."],
            )
            for question_id in question_ids
        ],
    )


class FakeEvaluator:
    def __init__(self) -> None:
        self.questions: list[EvaluationInput] = []
        self.call_count = 0

    def evaluate(
        self, questions: list[EvaluationInput]
    ) -> GeneratedEvaluationReport:
        self.call_count += 1
        self.questions = questions
        return _generated_report([UUID(question.question_id) for question in questions])


def _create_completed_interview(client: TestClient) -> tuple[str, dict[str, object]]:
    started = client.post("/api/interviews/start", json=VALID_REQUEST)
    assert started.status_code == 201
    session_id = started.json()["session_id"]
    details = client.get(f"/api/interviews/{session_id}").json()
    first_question_id = details["questions"][0]["id"]
    answered = client.post(
        f"/api/interviews/{session_id}/answers",
        json={
            "question_id": first_question_id,
            "transcript": "A technically sound answer.",
        },
    )
    assert answered.status_code == 200
    next_question_id = answered.json()["next_question"]["id"]
    skipped = client.post(
        f"/api/interviews/{session_id}/skip",
        json={"question_id": next_question_id},
    )
    assert skipped.status_code == 200
    ended = client.post(f"/api/interviews/{session_id}/end")
    assert ended.status_code == 200
    return session_id, details


def test_groq_evaluation_uses_strict_schema_and_returns_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    question_id = UUID("36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e")
    response = MagicMock(
        choices=[
            MagicMock(
                message=MagicMock(
                    content=_generated_report([question_id]).model_dump_json()
                )
            )
        ]
    )
    client = MagicMock()
    client.chat.completions.create.return_value = response
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    result = service.evaluate(
        [
            EvaluationInput(
                question_id=str(question_id),
                question_text="Explain the concept.",
                transcript="A response.",
            )
        ]
    )

    assert result.question_evaluations[0].scores.technical_accuracy == 8
    request = client.chat.completions.create.call_args.kwargs
    assert request["model"] == "openai/gpt-oss-20b"
    assert request["response_format"]["type"] == "json_schema"
    assert request["response_format"]["json_schema"]["strict"] is True
    assert request["messages"][1]["content"].find("Explain the concept.") >= 0


def test_groq_rejects_malformed_or_out_of_range_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invalid_report = _generated_report(
        [UUID("36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e")]
    ).model_dump(mode="json")
    invalid_report["question_evaluations"][0]["scores"]["depth"] = 11
    response = MagicMock(
        choices=[MagicMock(message=MagicMock(content=json.dumps(invalid_report)))]
    )
    client = MagicMock()
    client.chat.completions.create.return_value = response
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    with pytest.raises(EvaluationError):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_rejects_invalid_json_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = MagicMock()
    client.chat.completions.create.return_value = MagicMock(
        choices=[MagicMock(message=MagicMock(content="not valid json"))]
    )
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    with pytest.raises(EvaluationError, match="malformed"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_api_failure_returns_no_evaluation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = MagicMock()
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    client.chat.completions.create.side_effect = APITimeoutError(request=request)
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    with pytest.raises(EvaluationError, match="timed out"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_provider_failure_returns_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(500, request=request)
    client = MagicMock()
    client.chat.completions.create.side_effect = InternalServerError(
        "provider unavailable", response=response, body={"error": "unavailable"}
    )
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    with pytest.raises(EvaluationError, match="temporarily unavailable"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_rate_limit_returns_clear_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(429, request=request)
    client = MagicMock()
    client.chat.completions.create.side_effect = RateLimitError(
        "rate limited", response=response, body={"error": "rate limited"}
    )
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(Settings(groq_api_key="test-key"))

    with pytest.raises(EvaluationError, match="rate limit"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_invalid_model_id_returns_clear_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(404, request=request)
    client = MagicMock()
    client.chat.completions.create.side_effect = NotFoundError(
        "model not found", response=response, body={"error": "model not found"}
    )
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(
        Settings(groq_api_key="test-key", groq_model="unknown/model")
    )

    with pytest.raises(EvaluationError, match="unknown/model"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_groq_unsupported_model_uses_json_object_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    question_id = UUID("36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e")
    response = MagicMock(
        choices=[MagicMock(message=MagicMock(content=_generated_report([question_id]).model_dump_json()))]
    )
    client = MagicMock()
    client.chat.completions.create.return_value = response
    context = MagicMock()
    context.__enter__.return_value = client
    monkeypatch.setattr("app.services.evaluation_service.Groq", lambda **_: context)
    service = GroqEvaluationService(
        Settings(groq_api_key="test-key", groq_model="llama-3.3-70b-versatile")
    )

    service.evaluate(
        [
            EvaluationInput(
                question_id=str(question_id),
                question_text="Question",
                transcript="Answer",
            )
        ]
    )

    assert (
        client.chat.completions.create.call_args.kwargs["response_format"]
        == {"type": "json_object"}
    )


def test_groq_without_api_key_returns_no_evaluation() -> None:
    service = GroqEvaluationService(Settings())

    with pytest.raises(EvaluationError, match="not configured"):
        service.evaluate(
            [
                EvaluationInput(
                    question_id="36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e",
                    question_text="Question",
                    transcript="Answer",
                )
            ]
        )


def test_report_persists_only_answered_questions_and_can_be_retrieved(
    client: TestClient,
) -> None:
    evaluator = FakeEvaluator()
    app.dependency_overrides[get_evaluation_service] = lambda: evaluator
    session_id, details = _create_completed_interview(client)

    generated = client.post(f"/api/interviews/{session_id}/evaluate")

    assert generated.status_code == 200
    body = generated.json()
    answered_id = details["questions"][0]["id"]
    skipped_id = details["questions"][1]["id"]
    assert [question["question_id"] for question in body["questions"]] == [
        answered_id
    ]
    assert [question.question_id for question in evaluator.questions] == [
        answered_id
    ]
    assert skipped_id not in {question["question_id"] for question in body["questions"]}
    assert body["overall_score"] == 8
    assert body["questions"][0]["scores"] == {
        "technical_accuracy": 8,
        "depth": 7,
        "clarity": 9,
        "relevance": 8,
        "communication": 9,
    }

    retrieved = client.get(f"/api/interviews/{session_id}/report")

    assert retrieved.status_code == 200
    assert retrieved.json() == body
    repeated = client.post(f"/api/interviews/{session_id}/evaluate")
    assert repeated.status_code == 200
    assert repeated.json() == body
    assert evaluator.call_count == 1


def test_report_not_found_until_generated(client: TestClient) -> None:
    session_id, _ = _create_completed_interview(client)

    response = client.get(f"/api/interviews/{session_id}/report")

    assert response.status_code == 404


def test_no_answered_questions_cannot_be_evaluated(client: TestClient) -> None:
    evaluator = FakeEvaluator()
    app.dependency_overrides[get_evaluation_service] = lambda: evaluator
    skipped_only = client.post("/api/interviews/start", json=VALID_REQUEST).json()
    skipped_session_id = skipped_only["session_id"]
    question_id = skipped_only["first_question"]["id"]
    assert client.post(
        f"/api/interviews/{skipped_session_id}/skip",
        json={"question_id": question_id},
    ).status_code == 200
    assert client.post(f"/api/interviews/{skipped_session_id}/end").status_code == 200

    response = client.post(f"/api/interviews/{skipped_session_id}/evaluate")

    assert response.status_code == 409
    assert evaluator.questions == []


def test_malformed_pydantic_scores_are_rejected() -> None:
    report = _generated_report(
        [UUID("36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e")]
    ).model_dump()
    report["question_evaluations"][0]["scores"]["technical_accuracy"] = 11
    with pytest.raises(ValidationError):
        GeneratedEvaluationReport.model_validate(report)


def test_evaluation_provider_failure_returns_503_without_report(
    client: TestClient,
) -> None:
    class FailingEvaluator:
        def evaluate(
            self, questions: list[EvaluationInput]
        ) -> GeneratedEvaluationReport:
            del questions
            raise EvaluationError(
                "AI evaluation is temporarily unavailable. No scores were saved."
            )

    app.dependency_overrides[get_evaluation_service] = lambda: FailingEvaluator()
    session_id, _ = _create_completed_interview(client)

    response = client.post(f"/api/interviews/{session_id}/evaluate")

    assert response.status_code == 503
    assert client.get(f"/api/interviews/{session_id}/report").status_code == 404
    session = client.get(f"/api/interviews/{session_id}").json()
    assert session["status"] == "completed"
    assert session["questions"][0]["answer"]["transcript"] == (
        "A technically sound answer."
    )


def test_incomplete_ai_response_is_not_persisted(client: TestClient) -> None:
    class IncompleteEvaluator:
        def evaluate(
            self, questions: list[EvaluationInput]
        ) -> GeneratedEvaluationReport:
            del questions
            return _generated_report(
                [UUID("36fd2a1c-6e9a-4879-bb38-618bb8ecfb3e")]
            )

    app.dependency_overrides[get_evaluation_service] = lambda: IncompleteEvaluator()
    session_id, _ = _create_completed_interview(client)

    response = client.post(f"/api/interviews/{session_id}/evaluate")

    assert response.status_code == 503
    assert client.get(f"/api/interviews/{session_id}/report").status_code == 404
