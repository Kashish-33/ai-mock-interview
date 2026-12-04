import re

import pytest

from app.schemas.interview import InterviewStartRequest, TOPIC_LABELS
from app.services.mock_question_provider import (
    CUSTOM_TOPIC_BANKS,
    CUSTOM_TOPIC_QUESTIONS,
    QUESTION_BANKS,
    MockQuestionProvider,
)


def _configuration(
    *,
    difficulty: str = "intermediate",
    topics: list[str] | None = None,
    custom_topic: str | None = None,
    question_count: int = 15,
) -> InterviewStartRequest:
    return InterviewStartRequest(
        topics=topics or [],
        custom_topic=custom_topic,
        difficulty=difficulty,
        question_count=question_count,
    )


@pytest.mark.parametrize("question_count", [5, 10, 15])
def test_provider_respects_requested_question_count(question_count: int) -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(topics=["java"], question_count=question_count)
    )

    assert len(questions) == question_count
    assert all(question.question_text.strip() for question in questions)


@pytest.mark.parametrize("difficulty", ["beginner", "intermediate", "advanced"])
def test_generated_questions_are_unique_and_have_no_generic_suffix(
    difficulty: str,
) -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(
            difficulty=difficulty,
            topics=["java"],
            question_count=15,
        )
    )
    normalized_questions = [
        re.sub(r"\s+", " ", question.question_text).strip().casefold()
        for question in questions
    ]

    assert len(normalized_questions) == len(set(normalized_questions))
    assert all(
        "in your answer," not in question.question_text.casefold()
        for question in questions
    )


@pytest.mark.parametrize(
    ("topic_id", "expected_terms"),
    [
        ("java", ("java",)),
        ("data-structures-algorithms", ("graph",)),
        ("oop", ("object",)),
        ("dbms", ("transaction",)),
        ("operating-systems", ("process",)),
        ("computer-networks", ("tcp",)),
    ],
)
def test_builtin_question_banks_are_topic_specific(
    topic_id: str, expected_terms: tuple[str, ...]
) -> None:
    for difficulty in ("beginner", "intermediate", "advanced"):
        questions = MockQuestionProvider().generate_questions(
            _configuration(
                difficulty=difficulty,
                topics=[topic_id],
                question_count=15,
            )
        )
        all_text = " ".join(question.question_text.casefold() for question in questions)

        assert all(term in all_text for term in expected_terms)
        assert all(question.topic == TOPIC_LABELS[topic_id] for question in questions)
        assert len({question.question_text for question in questions}) == 15


@pytest.mark.parametrize("difficulty", ["intermediate", "advanced"])
def test_custom_topics_do_not_receive_java_specific_questions(
    difficulty: str,
) -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(
            difficulty=difficulty,
            custom_topic="Cloud operations",
            question_count=5,
        )
    )

    assert not any(
        term in question.question_text.casefold()
        for question in questions
        for term in (
            "java",
            "jvm",
            "hashmap",
            "println",
            "string",
            "interface",
            "abstract class",
        )
    )
    assert all(question.topic == "Cloud operations" for question in questions)


def test_comparison_questions_are_limited_to_relevant_concepts() -> None:
    intermediate_java = MockQuestionProvider().generate_questions(
        _configuration(difficulty="intermediate", topics=["java"], question_count=15)
    )
    intermediate_oop = MockQuestionProvider().generate_questions(
        _configuration(difficulty="intermediate", topics=["oop"], question_count=15)
    )
    intermediate_dbms = MockQuestionProvider().generate_questions(
        _configuration(difficulty="intermediate", topics=["dbms"], question_count=15)
    )
    custom_questions = MockQuestionProvider().generate_questions(
        _configuration(
            difficulty="intermediate",
            custom_topic="Cloud operations",
            question_count=15,
        )
    )

    assert any("interface rather than an abstract class" in q.question_text for q in intermediate_java)
    assert any(
        "composition" in q.question_text and "subclasses" in q.question_text
        for q in intermediate_oop
    )
    assert any("index" in q.question_text and "table" in q.question_text for q in intermediate_dbms)
    assert not any(
        "interface" in question.question_text.casefold()
        or "inheritance" in question.question_text.casefold()
        for question in custom_questions
    )


def test_difficulty_changes_java_question_complexity() -> None:
    question_sets = {
        difficulty: MockQuestionProvider().generate_questions(
            _configuration(
                difficulty=difficulty,
                topics=["java"],
                question_count=15,
            )
        )
        for difficulty in ("beginner", "intermediate", "advanced")
    }

    assert question_sets["beginner"][0].question_text == (
        "What role does the JVM play when it runs a Java program?"
    )
    assert question_sets["intermediate"][0].question_text == (
        "Given `int x = 5; System.out.println(x++ + ++x);`, what does Java print and why?"
    )
    assert "Java Memory Model" in question_sets["advanced"][4].question_text
    assert "deadlock" in question_sets["advanced"][1].question_text
    assert all(
        question_sets[difficulty][index].question_text
        != question_sets["beginner"][index].question_text
        for difficulty in ("intermediate", "advanced")
        for index in range(15)
    )


def test_unrecognized_custom_topic_questions_do_not_assume_a_language() -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(
            difficulty="advanced",
            custom_topic="Cloud operations",
            question_count=5,
        )
    )

    assert questions[0].question_text == (
        "A production workflow using Cloud operations has p99 latency spikes; how would you "
        "separate resource contention from slow dependencies?"
    )
    assert all("java" not in question.question_text.casefold() for question in questions)
    assert all("{topic}" not in question.question_text for question in questions)
    assert all(
        question.question_text
        in CUSTOM_TOPIC_QUESTIONS["advanced"][index].format(topic="Cloud operations")
        for index, question in enumerate(questions)
    )


@pytest.mark.parametrize(
    ("difficulty", "expected_question"),
    [
        (
            "beginner",
            "What does a Kubernetes Pod represent, and why can it contain more than one container?",
        ),
        (
            "intermediate",
            "A Kubernetes Pod enters `CrashLoopBackOff`; which `kubectl` commands would reveal its previous container logs and termination reason?",
        ),
        (
            "advanced",
            "How would you distinguish API-server latency from etcd latency when Kubernetes resource updates are slow?",
        ),
    ],
)
def test_recognized_custom_topic_uses_its_technical_question_bank(
    difficulty: str, expected_question: str
) -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(
            difficulty=difficulty,
            custom_topic="Kubernetes",
            question_count=15,
        )
    )

    assert questions[0].question_text == expected_question
    assert len({question.question_text for question in questions}) == 15
    assert all(question.topic == "Kubernetes" for question in questions)
    assert len(CUSTOM_TOPIC_BANKS["kubernetes"][difficulty]) == 15


def test_topic_assignment_preserves_built_in_and_custom_topics() -> None:
    questions = MockQuestionProvider().generate_questions(
        _configuration(
            topics=["java", "oop"],
            custom_topic="Cloud operations",
            question_count=5,
        )
    )

    assert [question.topic for question in questions] == [
        "Java",
        "OOP",
        "Cloud operations",
        "Java",
        "OOP",
    ]
