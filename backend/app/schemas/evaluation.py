from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EvaluationScores(BaseModel):
    model_config = ConfigDict(extra="forbid")

    technical_accuracy: int = Field(strict=True, ge=0, le=10)
    depth: int = Field(strict=True, ge=0, le=10)
    clarity: int = Field(strict=True, ge=0, le=10)
    relevance: int = Field(strict=True, ge=0, le=10)
    communication: int = Field(strict=True, ge=0, le=10)


class GeneratedQuestionEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(min_length=36, max_length=36)
    scores: EvaluationScores
    feedback: str = Field(min_length=1, max_length=600)
    strengths: list[str] = Field(min_length=1, max_length=5)
    improvements: list[str] = Field(min_length=1, max_length=5)

    @field_validator("question_id")
    @classmethod
    def validate_question_id(cls, value: str) -> str:
        return str(UUID(value))

    @field_validator("feedback")
    @classmethod
    def validate_feedback(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Feedback must not be empty.")
        return cleaned

    @field_validator("strengths", "improvements")
    @classmethod
    def validate_feedback_items(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value or len(value) > 280 for value in cleaned):
            raise ValueError("Feedback items must contain 1 to 280 characters.")
        return cleaned


class GeneratedEvaluationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    overall_score: int = Field(strict=True, ge=0, le=10)
    summary: str = Field(min_length=1, max_length=1200)
    strengths: list[str] = Field(min_length=1, max_length=5)
    improvements: list[str] = Field(min_length=1, max_length=5)
    question_evaluations: list[GeneratedQuestionEvaluation] = Field(
        min_length=1, max_length=15
    )

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Summary must not be empty.")
        return cleaned

    @field_validator("strengths", "improvements")
    @classmethod
    def validate_report_items(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value or len(value) > 280 for value in cleaned):
            raise ValueError("Feedback items must contain 1 to 280 characters.")
        return cleaned


class QuestionReportResponse(BaseModel):
    question_id: UUID
    question_order: int
    topic: str
    question_text: str
    transcript: str
    scores: EvaluationScores
    feedback: str
    strengths: list[str]
    improvements: list[str]


class InterviewReportResponse(BaseModel):
    session_id: UUID
    overall_score: int = Field(strict=True, ge=0, le=10)
    summary: str
    strengths: list[str]
    improvements: list[str]
    created_at: datetime
    questions: list[QuestionReportResponse]


