from app.schemas.interview import InterviewStartRequest, TOPIC_LABELS
from app.services.question_provider import (
    GeneratedQuestion,
    QuestionProvider,
    QuestionProviderError,
)

QUESTION_TEMPLATES = (
    "What core problem does {topic} solve?",
    "Explain the main concepts of {topic} and how they relate.",
    "Walk through a typical use of {topic}.",
    "Compare two common approaches to {topic}.",
    "What trade-offs arise when using {topic}?",
    "How would you troubleshoot a failure involving {topic}?",
    "What edge cases should an engineer consider with {topic}?",
    "How can {topic} affect system performance?",
    "How would you test a feature that relies on {topic}?",
    "Describe a design decision involving {topic}.",
    "How can {topic} influence reliability or security?",
    "What changes when {topic} is used at larger scale?",
    "How would you explain a difficult {topic} concept to a teammate?",
    "What assumptions about {topic} would you verify?",
    "How would you evaluate alternatives to {topic}?",
)

DIFFICULTY_GUIDANCE = {
    "beginner": "define key terms and use a simple example",
    "intermediate": "compare viable approaches and explain their trade-offs",
    "advanced": "evaluate edge cases and justify choices under constraints",
}


class MockQuestionProvider(QuestionProvider):
    def generate_questions(
        self, configuration: InterviewStartRequest
    ) -> list[GeneratedQuestion]:
        if configuration.question_count > len(QUESTION_TEMPLATES):
            raise QuestionProviderError(
                "The mock provider cannot fulfil the requested question count."
            )

        selected_topics: list[tuple[str, str]] = [
            (topic_id, TOPIC_LABELS[topic_id]) for topic_id in configuration.topics
        ]
        custom_topic = configuration.custom_topic
        if custom_topic:
            selected_topics.append(("custom", custom_topic))

        if not selected_topics:
            raise QuestionProviderError("At least one topic is required.")

        if len(selected_topics) > configuration.question_count:
            selected_topics = selected_topics[: configuration.question_count]
            if custom_topic and not any(
                topic_id == "custom" for topic_id, _ in selected_topics
            ):
                selected_topics[-1] = ("custom", custom_topic)

        guidance = DIFFICULTY_GUIDANCE[configuration.difficulty]
        questions: list[GeneratedQuestion] = []
        for index in range(configuration.question_count):
            _, topic_label = selected_topics[index % len(selected_topics)]
            template = QUESTION_TEMPLATES[index]
            questions.append(
                GeneratedQuestion(
                    question_text=(
                        f"{template.format(topic=topic_label)} "
                        f"In your answer, {guidance}."
                    ),
                    topic=topic_label,
                )
            )

        return questions
