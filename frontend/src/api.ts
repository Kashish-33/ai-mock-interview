import type { InterviewConfiguration } from "./interview";

export type InterviewStatus = "created" | "in_progress" | "completed";
export type QuestionStatus = "pending" | "asked" | "answered" | "skipped";

export interface InterviewQuestion {
  id: string;
  question_text: string;
  topic: string;
  question_order: number;
  status: QuestionStatus;
  answer: InterviewAnswer | null;
}

export interface InterviewAnswer {
  id: string;
  question_id: string;
  transcript: string;
  submitted_at: string;
}

export interface InterviewProgress {
  total_question_count: number;
  answered_count: number;
  skipped_count: number;
  remaining_pending_count: number;
}

export interface EvaluationScores {
  technical_accuracy: number;
  depth: number;
  clarity: number;
  relevance: number;
  communication: number;
}

export interface QuestionReport {
  question_id: string;
  question_order: number;
  topic: string;
  question_text: string;
  transcript: string;
  scores: EvaluationScores;
  feedback: string;
  strengths: string[];
  improvements: string[];
}

export interface InterviewReport {
  session_id: string;
  overall_score: number;
  summary: string;
  strengths: string[];
  improvements: string[];
  created_at: string;
  questions: QuestionReport[];
}

export interface InterviewApiConfiguration {
  topics: InterviewConfiguration["topics"];
  custom_topic: string | null;
  difficulty: InterviewConfiguration["difficulty"];
  question_count: InterviewConfiguration["questionCount"];
}

export interface InterviewSession {
  session_id: string;
  status: InterviewStatus;
  configuration: InterviewApiConfiguration;
  questions: InterviewQuestion[];
  progress: InterviewProgress;
}

interface InterviewStartResponse {
  session_id: string;
  status: InterviewStatus;
  configuration: InterviewApiConfiguration;
  first_question: InterviewQuestion;
}

interface AnswerSubmissionResponse {
  answer: InterviewAnswer;
  next_question: InterviewQuestion | null;
  progress: InterviewProgress;
}

interface SkipQuestionResponse {
  next_question: InterviewQuestion | null;
  progress: InterviewProgress;
}

interface InterviewEndResponse {
  session_id: string;
  status: InterviewStatus;
  progress: InterviewProgress;
}

export interface InterviewStartRequest {
  topics: InterviewConfiguration["topics"];
  custom_topic: string | null;
  difficulty: InterviewConfiguration["difficulty"];
  question_count: InterviewConfiguration["questionCount"];
}

export class InterviewApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "InterviewApiError";
  }
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

function validationMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "object" && item !== null && "msg" in item) {
          const message = String(item.msg);
          const location =
            "loc" in item && Array.isArray(item.loc)
              ? item.loc.filter((part: unknown) => part !== "body").join(".")
              : "";
          return location ? `${location}: ${message}` : message;
        }
        return String(item);
      })
      .join(" ");
  }

  return "The request was rejected. Check your input and try again.";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api${path}`, {
      ...init,
      headers: {
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        ...init?.headers,
      },
    });
  } catch (error) {
    throw new Error(
      `Could not connect to the interview service. Check your connection and API URL. ${
        error instanceof Error ? error.message : ""
      }`.trim(),
    );
  }

  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? body.detail
        : null;
    throw new InterviewApiError(
      detail === null
        ? `The interview service returned an error (${response.status}).`
        : validationMessage(detail),
      response.status,
    );
  }

  return body as T;
}

export function startInterview(
  configuration: InterviewStartRequest,
): Promise<InterviewStartResponse> {
  return request<InterviewStartResponse>("/interviews/start", {
    method: "POST",
    body: JSON.stringify(configuration),
  });
}

export function getInterview(sessionId: string): Promise<InterviewSession> {
  return request<InterviewSession>(`/interviews/${encodeURIComponent(sessionId)}`);
}

export function submitAnswer(
  sessionId: string,
  questionId: string,
  transcript: string,
): Promise<AnswerSubmissionResponse> {
  return request<AnswerSubmissionResponse>(
    `/interviews/${encodeURIComponent(sessionId)}/answers`,
    {
      method: "POST",
      body: JSON.stringify({ question_id: questionId, transcript }),
    },
  );
}

export function skipQuestion(
  sessionId: string,
  questionId: string,
): Promise<SkipQuestionResponse> {
  return request<SkipQuestionResponse>(
    `/interviews/${encodeURIComponent(sessionId)}/skip`,
    {
      method: "POST",
      body: JSON.stringify({ question_id: questionId }),
    },
  );
}

export function endInterview(sessionId: string): Promise<InterviewEndResponse> {
  return request<InterviewEndResponse>(
    `/interviews/${encodeURIComponent(sessionId)}/end`,
    { method: "POST" },
  );
}

export function getInterviewReport(
  sessionId: string,
): Promise<InterviewReport> {
  return request<InterviewReport>(
    `/interviews/${encodeURIComponent(sessionId)}/report`,
  );
}

export function generateInterviewReport(
  sessionId: string,
): Promise<InterviewReport> {
  return request<InterviewReport>(
    `/interviews/${encodeURIComponent(sessionId)}/evaluate`,
    { method: "POST" },
  );
}
