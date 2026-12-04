import { useEffect, useRef, useState } from "react";
import InterviewRoom from "./components/InterviewRoom";
import InterviewSetup from "./components/InterviewSetup";
import {
  getInterview,
  startInterview as startInterviewRequest,
  type InterviewSession,
} from "./api";
import {
  getCustomTopicLabel,
  initialInterviewConfiguration,
  type InterviewConfiguration,
} from "./interview";

const SESSION_STORAGE_KEY = "ai-mock-interview-session-id";

export default function App() {
  const [configuration, setConfiguration] = useState<InterviewConfiguration>(
    initialInterviewConfiguration,
  );
  const [session, setSession] = useState<InterviewSession | null>(null);
  const [isRestoring, setIsRestoring] = useState(true);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState("");
  const requestInProgress = useRef(false);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      try {
        const sessionId = window.localStorage.getItem(SESSION_STORAGE_KEY);
        if (sessionId) {
          const restoredSession = await getInterview(sessionId);
          if (active) setSession(restoredSession);
        }
      } catch (restoreError) {
        if (active) {
          setError(
            restoreError instanceof Error
              ? restoreError.message
              : "The saved interview could not be restored.",
          );
        }
      } finally {
        if (active) setIsRestoring(false);
      }
    }

    void restoreSession();
    return () => {
      active = false;
    };
  }, []);

  async function startInterview(nextConfiguration: InterviewConfiguration) {
    if (requestInProgress.current) return;
    requestInProgress.current = true;
    setIsStarting(true);
    setError("");

    try {
      const started = await startInterviewRequest({
        topics: nextConfiguration.topics,
        custom_topic: getCustomTopicLabel(nextConfiguration) || null,
        difficulty: nextConfiguration.difficulty,
        question_count: nextConfiguration.questionCount,
      });
      let persistenceWarning = "";
      try {
        window.localStorage.setItem(SESSION_STORAGE_KEY, started.session_id);
      } catch {
        persistenceWarning =
          "The interview started, but this browser could not save the session for refresh recovery.";
      }
      setConfiguration(nextConfiguration);
      setError(persistenceWarning);
      setSession({
        session_id: started.session_id,
        status: started.status,
        configuration: started.configuration,
        questions: [started.first_question],
        progress: {
          total_question_count: started.configuration.question_count,
          answered_count: 0,
          skipped_count: 0,
          remaining_pending_count: started.configuration.question_count - 1,
        },
      });
    } catch (startError) {
      setError(
        startError instanceof Error
          ? startError.message
          : "The interview could not be started.",
      );
    } finally {
      requestInProgress.current = false;
      setIsStarting(false);
    }
  }

  function startNewInterview() {
    try {
      window.localStorage.removeItem(SESSION_STORAGE_KEY);
      setError("");
    } catch {
      setError(
        "A new setup is available, but this browser could not clear the previous saved session.",
      );
    }
    setSession(null);
  }

  if (isRestoring) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-stone-50 px-4 text-slate-700">
        <p aria-live="polite">Restoring your interview…</p>
      </main>
    );
  }

  if (session) {
    return (
      <InterviewRoom
        initialError={error}
        onStartNew={startNewInterview}
        onSessionChange={setSession}
        session={session}
      />
    );
  }

  return (
    <InterviewSetup
      configuration={configuration}
      errorMessage={error}
      isStarting={isStarting}
      onConfigurationChange={setConfiguration}
      onStart={startInterview}
    />
  );
}
