from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

TopicId = Literal[
    "java",
    "data-structures-algorithms",
    "oop",
    "dbms",
    "operating-systems",
    "computer-networks",
]
Difficulty = Literal["beginner", "intermediate", "advanced"]
SessionStatus = Literal["created", "in_progress", "completed"]
QuestionStatus = Literal["pending", "asked", "answered", "skipped"]
QuestionCount = Literal[5, 10, 15]

TOPIC_LABELS: dict[TopicId, str] = {
    "java": "Java",
    "data-structures-algorithms": "Data Structures and Algorithms",
    "oop": "OOP",
    "dbms": "DBMS",
    "operating-systems": "Operating Systems",
    "computer-networks": "Computer Networks",
}


class InterviewStartRequest(BaseModel):
    topics: list[TopicId] = Field(default_factory=list)
    custom_topic: str | None = Field(default=None, max_length=80)
    difficulty: Difficulty
    question_count: QuestionCount

    @field_validator("topics")
    @classmethod
    def reject_duplicate_topics(cls, topics: list[TopicId]) -> list[TopicId]:
        if len(topics) != len(set(topics)):
            raise ValueError("topics must not contain duplicate IDs.")
        return topics

    @model_validator(mode="after")
    def validate_configuration(self) -> Self:
        custom_topic = (self.custom_topic or "").strip()
        if not self.topics and not custom_topic:
            raise ValueError("Select at least one topic or provide a custom topic.")

        if custom_topic:
            normalized_custom_topic = custom_topic.casefold()
            duplicates_selected_topic = any(
                TOPIC_LABELS[topic].strip().casefold() == normalized_custom_topic
                for topic in self.topics
            )
            if duplicates_selected_topic:
                raise ValueError(
                    "custom_topic must not duplicate a selected built-in topic."
                )

        self.custom_topic = custom_topic or None
        return self


class InterviewConfigurationResponse(BaseModel):
    topics: list[TopicId]
    custom_topic: str | None
    difficulty: Difficulty
    question_count: QuestionCount


class InterviewQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_text: str
    topic: str
    question_order: int
    status: QuestionStatus
    answer: "InterviewAnswerResponse | None" = None


class InterviewAnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_id: UUID
    transcript: str
    submitted_at: datetime


class InterviewProgressResponse(BaseModel):
    total_question_count: int
    answered_count: int
    skipped_count: int
    remaining_pending_count: int


class AnswerSubmissionRequest(BaseModel):
    question_id: UUID
    transcript: str

    @field_validator("transcript")
    @classmethod
    def reject_empty_transcript(cls, transcript: str) -> str:
        if not transcript.strip():
            raise ValueError("transcript must not be empty.")
        return transcript


class SkipQuestionRequest(BaseModel):
    question_id: UUID


class AnswerSubmissionResponse(BaseModel):
    answer: InterviewAnswerResponse
    next_question: InterviewQuestionResponse | None
    progress: InterviewProgressResponse


class SkipQuestionResponse(BaseModel):
    next_question: InterviewQuestionResponse | None
    progress: InterviewProgressResponse


class InterviewEndResponse(BaseModel):
    session_id: UUID
    status: SessionStatus
    ended_at: datetime
    progress: InterviewProgressResponse


class InterviewStartResponse(BaseModel):
    session_id: UUID
    status: SessionStatus
    configuration: InterviewConfigurationResponse
    first_question: InterviewQuestionResponse


class InterviewSessionResponse(BaseModel):
    session_id: UUID
    status: SessionStatus
    configuration: InterviewConfigurationResponse
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    questions: list[InterviewQuestionResponse]
    progress: InterviewProgressResponse
