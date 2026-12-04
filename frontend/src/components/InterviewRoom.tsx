import { useEffect, useRef, useState } from "react";
import {
  endInterview,
  generateInterviewReport,
  getInterviewReport,
  skipQuestion,
  submitAnswer,
  InterviewApiError,
  type InterviewProgress,
  type InterviewQuestion,
  type InterviewReport,
  type InterviewSession,
} from "../api";
import { useSpeechLab } from "../useSpeechLab";
import InterviewReportView from "./InterviewReportView";

interface InterviewRoomProps {
  initialError: string;
  onStartNew: () => void;
  onSessionChange: (session: InterviewSession) => void;
  session: InterviewSession;
}

function updateQuestionProgress(
  session: InterviewSession,
  questionId: string,
  nextQuestion: InterviewQuestion | null,
  progress: InterviewProgress,
  completedQuestion: InterviewQuestion,
): InterviewSession {
  const questions = session.questions.map((question) => {
    if (question.id === questionId) return completedQuestion;
    if (nextQuestion && question.id === nextQuestion.id) return nextQuestion;
    return question;
  });

  if (nextQuestion && !questions.some((question) => question.id === nextQuestion.id)) {
    questions.push(nextQuestion);
  }

  return { ...session, questions, progress };
}

const buttonClass =
  "rounded-xl border border-stone-300 px-4 py-2.5 text-sm font-semibold text-slate-700 transition-colors hover:bg-stone-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800 disabled:cursor-not-allowed disabled:opacity-50";
const primaryButtonClass =
  "rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800 disabled:cursor-not-allowed disabled:opacity-50";

export default function InterviewRoom({
  initialError,
  onStartNew,
  onSessionChange,
  session,
}: InterviewRoomProps) {
  const [typedAnswer, setTypedAnswer] = useState("");
  const [error, setError] = useState(initialError);
  const [isRequesting, setIsRequesting] = useState(false);
  const [report, setReport] = useState<InterviewReport | null>(null);
  const requestInProgress = useRef(false);
  const currentQuestion = session.questions.find(
    (question) => question.status === "asked",
  );
  const speechLab = useSpeechLab(currentQuestion?.question_text ?? "");
  const transcript = speechLab.transcript.trim();
  const answer = typedAnswer.trim() || transcript;
  const isComplete = session.status === "completed";
  const canAdvance = Boolean(currentQuestion) && !isComplete;

  async function loadOrGenerateReport() {
    try {
      setReport(await getInterviewReport(session.session_id));
    } catch (reportError) {
      if (!(reportError instanceof InterviewApiError) || reportError.status !== 404) {
        throw reportError;
      }
      setReport(await generateInterviewReport(session.session_id));
    }
  }

  useEffect(() => {
    setTypedAnswer("");
    speechLab.clearTranscript();
  }, [currentQuestion?.id]);

  async function runRequest(action: () => Promise<void>) {
    if (requestInProgress.current) return;
    requestInProgress.current = true;
    setIsRequesting(true);
    setError("");

    try {
      await action();
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "The request could not be completed. Please try again.",
      );
    } finally {
      requestInProgress.current = false;
      setIsRequesting(false);
    }
  }

  async function finishInterview(baseSession: InterviewSession = session) {
    speechLab.stopListening();
    speechLab.stopSpeaking();
    const result = await endInterview(baseSession.session_id);
    onSessionChange({
      ...baseSession,
      status: result.status,
      progress: result.progress,
      questions: baseSession.questions.map((question) =>
        question.status === "pending" || question.status === "asked"
          ? { ...question, status: "skipped" }
          : question,
      ),
    });
  }

  function handleSubmitAnswer() {
    if (!currentQuestion || !answer || isRequesting) return;
    const question = currentQuestion;
    const submittedTranscript = answer;
    speechLab.stopListening();
    speechLab.stopSpeaking();

    void runRequest(async () => {
      const result = await submitAnswer(
        session.session_id,
        question.id,
        submittedTranscript,
      );
      const answeredQuestion: InterviewQuestion = {
        ...question,
        status: "answered",
        answer: result.answer,
      };
      const updatedSession = updateQuestionProgress(
        session,
        question.id,
        result.next_question,
        result.progress,
        answeredQuestion,
      );
      onSessionChange(updatedSession);

      if (!result.next_question) await finishInterview(updatedSession);
    });
  }

  function handleSkip() {
    if (!currentQuestion || isRequesting) return;
    const question = currentQuestion;
    speechLab.stopListening();
    speechLab.stopSpeaking();

    void runRequest(async () => {
      const result = await skipQuestion(
        session.session_id,
        question.id,
      );
      const skippedQuestion: InterviewQuestion = {
        ...question,
        status: "skipped",
        answer: null,
      };
      const updatedSession = updateQuestionProgress(
        session,
        question.id,
        result.next_question,
        result.progress,
        skippedQuestion,
      );
      onSessionChange(updatedSession);

      if (!result.next_question) await finishInterview(updatedSession);
    });
  }

  const interviewerState = isRequesting
    ? "Processing your answer…"
    : speechLab.isSpeaking
      ? "Interviewer is speaking"
      : speechLab.recognitionStatus === "listening"
        ? "Listening to your answer"
        : speechLab.recognitionStatus === "processing"
          ? "Processing speech…"
          : "Ready when you are";

  if (report) {
    return (
      <InterviewReportView
        onBack={() => setReport(null)}
        report={report}
      />
    );
  }

  return (
    <main className="min-h-screen bg-stone-50 px-4 py-6 text-slate-900 sm:px-6 sm:py-10">
      <div className="mx-auto max-w-5xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <a aria-label="Mock interview home" className="flex items-center gap-3" href="/">
            <span className="flex size-10 items-center justify-center rounded-xl bg-teal-700 text-sm font-bold text-white">
              MI
            </span>
            <span className="font-semibold tracking-tight">Mock interview</span>
          </a>
          <span
            aria-live="polite"
            className="rounded-full bg-teal-50 px-3 py-1.5 text-sm font-medium text-teal-900"
          >
            {interviewerState}
          </span>
        </header>

        <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-teal-800">
              Interview room
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">
              {isComplete ? "Interview complete" : "Your interview"}
            </h1>
          </div>
          <div className="text-sm text-slate-600">
            {session.progress.answered_count} answered ·{" "}
            {session.progress.skipped_count} skipped ·{" "}
            {session.progress.total_question_count} total
          </div>
        </div>

        <div className="mb-6 h-2 overflow-hidden rounded-full bg-stone-200">
          <div
            aria-label={`${session.progress.answered_count + session.progress.skipped_count} of ${session.progress.total_question_count} questions completed`}
            aria-valuemax={session.progress.total_question_count}
            aria-valuemin={0}
            aria-valuenow={
              session.progress.answered_count + session.progress.skipped_count
            }
            className="h-full rounded-full bg-teal-700 transition-[width]"
            role="progressbar"
            style={{
              width: `${
                ((session.progress.answered_count + session.progress.skipped_count) /
                  session.progress.total_question_count) *
                100
              }%`,
            }}
          />
        </div>

        {error && (
          <div
            className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
            role="alert"
          >
            <span>{error}</span>
            {session.status !== "completed" && !currentQuestion && (
              <button
                className="font-semibold underline underline-offset-2"
                disabled={isRequesting}
                onClick={() => void runRequest(finishInterview)}
                type="button"
              >
                Retry completion
              </button>
            )}
          </div>
        )}

        {isComplete ? (
          <section
            aria-labelledby="completion-title"
            className="rounded-2xl border border-stone-200 bg-white p-6 sm:p-9"
          >
            <p className="text-sm font-semibold text-teal-800">
              SESSION SAVED
            </p>
            <h2
              className="mt-2 text-2xl font-semibold tracking-tight"
              id="completion-title"
            >
              Thanks for practicing
            </h2>
            <p className="mt-3 leading-7 text-slate-600">
              You answered {session.progress.answered_count} of{" "}
              {session.progress.total_question_count} questions and skipped{" "}
              {session.progress.skipped_count}.
            </p>
            <button
              className={`${primaryButtonClass} mt-6`}
              disabled={isRequesting || session.progress.answered_count === 0}
              onClick={() => void runRequest(loadOrGenerateReport)}
              type="button"
            >
              {isRequesting
                ? "Preparing report…"
                : session.progress.answered_count === 0
                  ? "No answered questions to report"
                  : "View performance report"}
            </button>
            <button
              className={`${buttonClass} ml-3 mt-6`}
              onClick={onStartNew}
              type="button"
            >
              Set up another interview
            </button>
          </section>
        ) : currentQuestion ? (
          <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
            <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-teal-900">
                  {currentQuestion.topic}
                </span>
                <span className="text-sm font-medium text-slate-500">
                  Question {currentQuestion.question_order} of{" "}
                  {session.progress.total_question_count}
                </span>
              </div>
              <h2 className="mt-6 text-xl font-semibold leading-8 sm:text-2xl">
                {currentQuestion.question_text}
              </h2>
              <div className="mt-6 flex flex-wrap gap-3">
                <button
                  className={buttonClass}
                  disabled={!speechLab.speechSynthesisSupported || isRequesting}
                  onClick={speechLab.speakQuestion}
                  type="button"
                >
                  {speechLab.isSpeaking ? "Speaking…" : "Repeat question"}
                </button>
                <button
                  className={buttonClass}
                  disabled={!speechLab.isSpeaking || isRequesting}
                  onClick={speechLab.stopSpeaking}
                  type="button"
                >
                  Stop speaking
                </button>
              </div>
              {speechLab.speechError && (
                <p className="mt-3 text-sm text-rose-700" role="alert">
                  {speechLab.speechError}
                </p>
              )}
            </section>

            <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7">
              <h2 className="text-lg font-semibold">Your answer</h2>
              <p className="mt-1 text-sm leading-6 text-slate-600">
                Speak your response or type it below. Typed text takes priority
                when both are available.
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <button
                  className={primaryButtonClass}
                  disabled={
                    !speechLab.recognitionSupported ||
                    speechLab.recognitionStatus !== "idle" ||
                    isRequesting
                  }
                  onClick={speechLab.startListening}
                  type="button"
                >
                  Start listening
                </button>
                <button
                  className={buttonClass}
                  disabled={
                    speechLab.recognitionStatus === "idle" || isRequesting
                  }
                  onClick={speechLab.stopListening}
                  type="button"
                >
                  Stop listening
                </button>
              </div>
              {!speechLab.recognitionSupported && (
                <p className="mt-3 text-sm text-slate-600">
                  Speech recognition is unavailable in this browser. You can
                  still type your answer.
                </p>
              )}
              {speechLab.recognitionError && (
                <p className="mt-3 text-sm text-rose-700" role="alert">
                  {speechLab.recognitionError} You can continue by typing.
                </p>
              )}
              <div className="mt-5 rounded-xl border border-stone-200 bg-stone-50 p-4">
                <h3 className="text-sm font-medium text-slate-800">
                  Speech transcript
                </h3>
                <p aria-live="polite" className="mt-2 min-h-10 whitespace-pre-wrap text-sm leading-6 text-slate-700">
                  {speechLab.transcript || speechLab.interimTranscript ? (
                    <>
                      {speechLab.transcript}
                      {speechLab.interimTranscript && (
                        <span className="text-slate-500">
                          {speechLab.transcript ? " " : ""}
                          {speechLab.interimTranscript}
                        </span>
                      )}
                    </>
                  ) : (
                    <span className="text-slate-500">
                      Final recognized speech appears here.
                    </span>
                  )}
                </p>
              </div>
              <label
                className="mt-5 block text-sm font-medium text-slate-800"
                htmlFor="typed-answer"
              >
                Type or edit your answer
              </label>
              <textarea
                className="mt-2 min-h-32 w-full resize-y rounded-xl border border-stone-300 bg-white px-4 py-3 text-sm leading-6 outline-none placeholder:text-slate-400 focus:border-teal-700 focus:ring-2 focus:ring-teal-700/15 disabled:bg-stone-100"
                disabled={isRequesting}
                id="typed-answer"
                onChange={(event) => setTypedAnswer(event.target.value)}
                placeholder="Write your answer here. If left blank, your final speech transcript will be submitted."
                value={typedAnswer}
              />
              <div className="mt-5 flex flex-wrap gap-3">
                <button
                  className={primaryButtonClass}
                  disabled={!answer || isRequesting}
                  onClick={handleSubmitAnswer}
                  type="button"
                >
                  {isRequesting ? "Submitting…" : "Submit answer"}
                </button>
                <button
                  className={buttonClass}
                  disabled={!canAdvance || isRequesting}
                  onClick={handleSkip}
                  type="button"
                >
                  Skip question
                </button>
                <button
                  className={buttonClass}
                  disabled={isRequesting}
                  onClick={() => void runRequest(finishInterview)}
                  type="button"
                >
                  End interview
                </button>
              </div>
              {isRequesting && (
                <p aria-live="polite" className="mt-3 text-sm text-slate-600">
                  Saving your answer…
                </p>
              )}
            </section>
          </div>
        ) : (
          <section className="rounded-2xl border border-stone-200 bg-white p-6 sm:p-9">
            <h2 className="text-xl font-semibold">All questions are processed</h2>
            <p className="mt-2 leading-7 text-slate-600">
              Finish the session to save its completed status.
            </p>
            <button
              className={`${primaryButtonClass} mt-5`}
              disabled={isRequesting}
              onClick={() => void runRequest(finishInterview)}
              type="button"
            >
              {isRequesting ? "Finishing…" : "Complete interview"}
            </button>
          </section>
        )}
      </div>
    </main>
  );
}
