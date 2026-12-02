export const interviewTopics = [
  { id: "java", label: "Java" },
  { id: "data-structures-algorithms", label: "Data Structures and Algorithms" },
  { id: "oop", label: "OOP" },
  { id: "dbms", label: "DBMS" },
  { id: "operating-systems", label: "Operating Systems" },
  { id: "computer-networks", label: "Computer Networks" },
] as const;

export type InterviewTopicId = (typeof interviewTopics)[number]["id"];
export type InterviewDifficulty = "beginner" | "intermediate" | "advanced";
export type InterviewQuestionCount = 5 | 10 | 15;

export interface SelectedInterviewTopic {
  id: InterviewTopicId | "custom";
  label: string;
}

export interface InterviewConfiguration {
  topics: InterviewTopicId[];
  customTopic: string;
  difficulty: InterviewDifficulty;
  questionCount: InterviewQuestionCount;
}

export const initialInterviewConfiguration: InterviewConfiguration = {
  topics: [],
  customTopic: "",
  difficulty: "intermediate",
  questionCount: 10,
};

export const difficultyOptions: {
  value: InterviewDifficulty;
  label: string;
  description: string;
}[] = [
  {
    value: "beginner",
    label: "Beginner",
    description: "Core concepts and fundamentals",
  },
  {
    value: "intermediate",
    label: "Intermediate",
    description: "Practical knowledge and trade-offs",
  },
  {
    value: "advanced",
    label: "Advanced",
    description: "Deeper concepts and complex scenarios",
  },
];

export const questionCountOptions: InterviewQuestionCount[] = [5, 10, 15];

export function getCustomTopicLabel(
  configuration: InterviewConfiguration,
): string {
  const customTopic = configuration.customTopic.trim();
  const normalizedCustomTopic = customTopic.toLowerCase();
  const duplicatesBuiltInTopic = interviewTopics.some(
    (topic) =>
      configuration.topics.includes(topic.id) &&
      topic.label.trim().toLowerCase() === normalizedCustomTopic,
  );

  return duplicatesBuiltInTopic ? "" : customTopic;
}

export function getSelectedTopics(
  configuration: InterviewConfiguration,
): SelectedInterviewTopic[] {
  const builtInTopics: SelectedInterviewTopic[] = interviewTopics
    .filter((topic) => configuration.topics.includes(topic.id))
    .map((topic) => ({ id: topic.id, label: topic.label }));
  const customTopic = getCustomTopicLabel(configuration);

  return customTopic
    ? [...builtInTopics, { id: "custom", label: customTopic }]
    : builtInTopics;
}

export function getDifficultyLabel(
  difficulty: InterviewDifficulty,
): string {
  return (
    difficultyOptions.find((option) => option.value === difficulty)?.label ??
    "Intermediate"
  );
}
