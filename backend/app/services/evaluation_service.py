import json
import logging
from dataclasses import dataclass

import httpx
from groq import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    Groq,
    NotFoundError,
    RateLimitError,
)
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.evaluation import GeneratedEvaluationReport

logger = logging.getLogger(__name__)

STRICT_JSON_MODELS = {
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "meta-models/muse-spark-open",
}


class EvaluationError(Exception):
    """Raised when an evaluation provider cannot return a valid report."""


@dataclass(frozen=True)
class EvaluationInput:
    question_id: str
    question_text: str
    transcript: str


class GroqEvaluationService:
    def __init__(self, settings: Settings) -> None:
        self._api_key = (
            settings.groq_api_key.get_secret_value()
            if settings.groq_api_key
            else ""
        )
        self._model = settings.groq_model

    def evaluate(
        self, questions: list[EvaluationInput]
    ) -> GeneratedEvaluationReport:
        if not self._api_key:
            raise EvaluationError(
                "AI evaluation is not configured. Set GROQ_API_KEY in the backend environment."
            )

        schema = GeneratedEvaluationReport.model_json_schema()
        if self._model in STRICT_JSON_MODELS:
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "interview_evaluation_report",
                    "strict": True,
                    "schema": schema,
                },
            }
        else:
            response_format = {"type": "json_object"}

        try:
            with Groq(api_key=self._api_key, timeout=30.0) as client:
                response = client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Evaluate each answered interview question using "
                                "only its supplied original question and candidate "
                                "transcript. Score technical_accuracy, depth, "
                                "clarity, relevance, and communication as integers "
                                "from 0 to 10. Be fair, specific, concise, and do "
                                "not infer facts absent from the transcript. Return "
                                "exactly one evaluation per supplied question ID. "
                                "Also provide an overall score from 0 to 10, a "
                                "concise summary, overall strengths, and actionable "
                                "improvements. Do not evaluate skipped or unanswered "
                                "questions."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                "Evaluate these answered questions:\n"
                                + json.dumps(
                                    [
                                        {
                                            "question_id": question.question_id,
                                            "question": question.question_text,
                                            "transcript": question.transcript,
                                        }
                                        for question in questions
                                    ],
                                    ensure_ascii=False,
                                )
                            ),
                        },
                    ],
                    response_format=response_format,
                    temperature=0,
                    max_completion_tokens=4096,
                )

            if not response.choices:
                raise EvaluationError(
                    "Groq returned an empty evaluation response. No scores were saved."
                )
            content = response.choices[0].message.content
            if not content:
                raise EvaluationError(
                    "Groq returned an empty evaluation response. No scores were saved."
                )
            return GeneratedEvaluationReport.model_validate_json(content)
        except EvaluationError:
            raise
        except APITimeoutError as error:
            raise EvaluationError(
                "Groq evaluation timed out. No scores were saved; retry the report."
            ) from error
        except RateLimitError as error:
            raise EvaluationError(
                "Groq rate limit reached. No scores were saved; retry later."
            ) from error
        except NotFoundError as error:
            raise EvaluationError(
                f"Groq model '{self._model}' was not found or is unavailable. "
                "Check GROQ_MODEL. No scores were saved."
            ) from error
        except AuthenticationError as error:
            raise EvaluationError(
                "Groq rejected the backend API key. Check GROQ_API_KEY. No scores were saved."
            ) from error
        except BadRequestError as error:
            logger.warning("Groq rejected the evaluation request or its schema.")
            raise EvaluationError(
                "Groq rejected the model or structured-output request. "
                "Check GROQ_MODEL. No scores were saved."
            ) from error
        except (APIConnectionError, APIError, httpx.HTTPError, TimeoutError) as error:
            logger.warning("Groq evaluation request failed.")
            raise EvaluationError(
                "Groq evaluation is temporarily unavailable. "
                "No scores were saved; retry the report."
            ) from error
        except (ValidationError, ValueError) as error:
            logger.warning("Groq returned an invalid evaluation response.")
            raise EvaluationError(
                "Groq returned a malformed evaluation. No scores were saved; retry the report."
            ) from error
