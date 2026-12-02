from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.schemas.interview import InterviewStartRequest


@dataclass(frozen=True)
class GeneratedQuestion:
    question_text: str
    topic: str


class QuestionProviderError(Exception):
    """Raised when a provider cannot generate the requested questions."""


class QuestionProvider(ABC):
    @abstractmethod
    def generate_questions(
        self, configuration: InterviewStartRequest
    ) -> list[GeneratedQuestion]:
        raise NotImplementedError
