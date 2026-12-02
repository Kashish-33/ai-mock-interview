import { useEffect, useRef, useState } from "react";

type RecognitionStatus = "idle" | "listening" | "processing";

interface RecognitionResult {
  isFinal: boolean;
  0: { transcript: string };
}

interface RecognitionResultEvent {
  resultIndex: number;
  results: ArrayLike<RecognitionResult>;
}

interface RecognitionErrorEvent {
  error: string;
}

interface SpeechRecognitionInstance {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onstart: (() => void) | null;
  onresult: ((event: RecognitionResultEvent) => void) | null;
  onerror: ((event: RecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

interface SpeechRecognitionConstructor {
  new (): SpeechRecognitionInstance;
}

type RecognitionWindow = Window & {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
};

function getRecognitionConstructor() {
  const speechWindow = window as RecognitionWindow;
  return speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
}

function describeRecognitionError(error: string) {
  switch (error) {
    case "not-allowed":
    case "service-not-allowed":
      return "Microphone access was denied. Allow microphone access in your browser and try again.";
    case "audio-capture":
      return "No microphone was found. Connect a microphone and try again.";
    case "no-speech":
      return "No speech was detected. Try speaking closer to your microphone.";
    case "network":
      return "Speech recognition could not reach its service. Check your connection and try again.";
    default:
      return `Speech recognition failed (${error}). Please try again.`;
  }
}

export function useSpeechLab(question: string) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [speechError, setSpeechError] = useState("");
  const [transcript, setTranscript] = useState("");
  const [interimTranscript, setInterimTranscript] = useState("");
  const [recognitionStatus, setRecognitionStatus] =
    useState<RecognitionStatus>("idle");
  const [recognitionError, setRecognitionError] = useState("");
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const transcriptRef = useRef("");
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);

  const recognitionSupported =
    typeof window !== "undefined" &&
    Boolean(getRecognitionConstructor());
  const speechSynthesisSupported =
    typeof window !== "undefined" &&
    "speechSynthesis" in window &&
    typeof SpeechSynthesisUtterance !== "undefined";

  function speakQuestion() {
    if (!speechSynthesisSupported) {
      setSpeechError("Text-to-speech is not supported in this browser.");
      return;
    }

    const previousUtterance = utteranceRef.current;
    if (previousUtterance) {
      previousUtterance.onstart = null;
      previousUtterance.onend = null;
      previousUtterance.onerror = null;
    }
    utteranceRef.current = null;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(question);
    utteranceRef.current = utterance;
    setSpeechError("");
    setIsSpeaking(true);
    utterance.onstart = () => {
      setSpeechError("");
      setIsSpeaking(true);
    };
    utterance.onend = () => {
      utteranceRef.current = null;
      setIsSpeaking(false);
    };
    utterance.onerror = (event) => {
      utteranceRef.current = null;
      setIsSpeaking(false);
      setSpeechError(`Text-to-speech failed (${event.error}).`);
    };

    try {
      window.speechSynthesis.speak(utterance);
    } catch (error) {
      utteranceRef.current = null;
      setIsSpeaking(false);
      setSpeechError(
        `Text-to-speech could not start: ${error instanceof Error ? error.message : String(error)}`,
      );
    }
  }

  function stopSpeaking() {
    if (!speechSynthesisSupported) return;
    const utterance = utteranceRef.current;
    if (utterance) {
      utterance.onstart = null;
      utterance.onend = null;
      utterance.onerror = null;
    }
    utteranceRef.current = null;
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }

  function startListening() {
    if (recognitionRef.current || !recognitionSupported) return;

    const Recognition = getRecognitionConstructor();
    if (!Recognition) {
      setRecognitionError("Speech recognition is not supported in this browser.");
      return;
    }

    setRecognitionError("");
    setInterimTranscript("");

    try {
      const recognition = new Recognition();
      recognition.lang = navigator.language || "en-US";
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.onstart = () => setRecognitionStatus("listening");
      recognition.onresult = (event) => {
        let interim = "";

        for (let index = event.resultIndex; index < event.results.length; index += 1) {
          const result = event.results[index];
          const text = result[0].transcript;
          if (result.isFinal) {
            transcriptRef.current = [transcriptRef.current, text]
              .filter(Boolean)
              .join(" ");
          } else {
            interim += text;
          }
        }

        setTranscript(transcriptRef.current);
        setInterimTranscript(interim);
      };
      recognition.onerror = (event) => {
        setRecognitionError(describeRecognitionError(event.error));
      };
      recognition.onend = () => {
        recognitionRef.current = null;
        setInterimTranscript("");
        setRecognitionStatus("idle");
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (error) {
      recognitionRef.current = null;
      setRecognitionStatus("idle");
      setRecognitionError(
        `Speech recognition could not start: ${error instanceof Error ? error.message : String(error)}`,
      );
    }
  }

  function stopListening() {
    const recognition = recognitionRef.current;
    if (!recognition) return;

    setRecognitionStatus("processing");
    try {
      recognition.stop();
    } catch (error) {
      setRecognitionError(
        `Speech recognition could not stop: ${error instanceof Error ? error.message : String(error)}`,
      );
      recognitionRef.current = null;
      setRecognitionStatus("idle");
    }
  }

  function clearTranscript() {
    transcriptRef.current = "";
    setTranscript("");
    setInterimTranscript("");
  }

  useEffect(
    () => () => {
      const recognition = recognitionRef.current;
      recognitionRef.current = null;
      if (recognition) {
        recognition.onstart = null;
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.onend = null;
        recognition.abort();
      }

      const utterance = utteranceRef.current;
      utteranceRef.current = null;
      if (utterance) {
        utterance.onstart = null;
        utterance.onend = null;
        utterance.onerror = null;
      }
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    },
    [],
  );

  return {
    clearTranscript,
    interimTranscript,
    isSpeaking,
    recognitionError,
    recognitionStatus,
    recognitionSupported,
    speechError,
    speechSynthesisSupported,
    speakQuestion,
    startListening,
    stopListening,
    stopSpeaking,
    transcript,
  };
}
