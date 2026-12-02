import { useSpeechLab } from "../useSpeechLab";

const question = "Explain the difference between a process and a thread.";

interface SpeechLabScreenProps {
  onBack: () => void;
}

export default function SpeechLabScreen({ onBack }: SpeechLabScreenProps) {
  const speechLab = useSpeechLab(question);

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-8 text-slate-100 sm:px-8 sm:py-12">
      <div className="mx-auto max-w-3xl">
        <button
          className="mb-8 text-sm font-medium text-slate-400 transition hover:text-white"
          onClick={onBack}
          type="button"
        >
          ← Back to interview summary
        </button>
        <header className="mb-10">
          <p className="mb-3 text-sm font-semibold uppercase tracking-[0.2em] text-cyan-400">
            AI Voice Mock Interview
          </p>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Speech Lab
          </h1>
          <p className="mt-3 max-w-2xl leading-7 text-slate-400">
            A small browser-only prototype for trying spoken interview questions
            and microphone transcription.
          </p>
        </header>

        <div className="grid gap-5 md:grid-cols-2">
          <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl shadow-black/10">
            <div className="mb-5 flex items-center gap-3">
              <span className="flex size-9 items-center justify-center rounded-full bg-cyan-400/10 text-sm font-semibold text-cyan-300">
                01
              </span>
              <div>
                <h2 className="font-semibold">Listen to the question</h2>
                <p className="text-sm text-slate-400">Text-to-speech</p>
              </div>
            </div>
            <p className="min-h-20 text-lg leading-8 text-slate-100">{question}</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <button
                className="rounded-lg bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
                disabled={!speechLab.speechSynthesisSupported || speechLab.isSpeaking}
                onClick={speechLab.speakQuestion}
                type="button"
              >
                {speechLab.isSpeaking ? "Speaking…" : "Read question aloud"}
              </button>
              <button
                className="rounded-lg border border-slate-700 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-40"
                disabled={!speechLab.isSpeaking}
                onClick={speechLab.stopSpeaking}
                type="button"
              >
                Stop speaking
              </button>
            </div>
            <p aria-live="polite" className="mt-4 min-h-5 text-sm text-slate-400">
              {!speechLab.speechSynthesisSupported
                ? "Text-to-speech is not supported in this browser."
                : speechLab.isSpeaking
                  ? "Speaking the question…"
                  : "Ready to play. You can replay the question at any time."}
            </p>
            {speechLab.speechError && (
              <p className="mt-2 text-sm text-rose-300" role="alert">
                {speechLab.speechError}
              </p>
            )}
          </section>

          <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl shadow-black/10">
            <div className="mb-5 flex items-center gap-3">
              <span className="flex size-9 items-center justify-center rounded-full bg-violet-400/10 text-sm font-semibold text-violet-300">
                02
              </span>
              <div>
                <h2 className="font-semibold">Answer out loud</h2>
                <p className="text-sm text-slate-400">Speech-to-text</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-3">
              <button
                className="rounded-lg bg-violet-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-violet-300 disabled:cursor-not-allowed disabled:opacity-50"
                disabled={
                  !speechLab.recognitionSupported ||
                  speechLab.recognitionStatus !== "idle"
                }
                onClick={speechLab.startListening}
                type="button"
              >
                Start listening
              </button>
              <button
                className="rounded-lg border border-slate-700 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-40"
                disabled={speechLab.recognitionStatus === "idle"}
                onClick={speechLab.stopListening}
                type="button"
              >
                Stop listening
              </button>
            </div>
            <p aria-live="polite" className="mt-4 min-h-5 text-sm text-slate-400">
              {!speechLab.recognitionSupported
                ? "Speech recognition is not supported in this browser."
                : speechLab.recognitionStatus === "listening"
                  ? "Listening… speak your answer."
                  : speechLab.recognitionStatus === "processing"
                    ? "Processing speech…"
                    : "Microphone is off."}
            </p>

            <div className="mt-5 rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="mb-3 flex items-center justify-between gap-3">
                <h3 className="text-sm font-medium text-slate-300">Transcript</h3>
                <button
                  className="text-sm font-medium text-slate-400 transition hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
                  disabled={!speechLab.transcript && !speechLab.interimTranscript}
                  onClick={speechLab.clearTranscript}
                  type="button"
                >
                  Clear
                </button>
              </div>
              <p aria-live="polite" className="min-h-16 whitespace-pre-wrap text-sm leading-6">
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
                    Your recognized words will appear here.
                  </span>
                )}
              </p>
            </div>
            {speechLab.recognitionError && (
              <p className="mt-3 text-sm leading-6 text-rose-300" role="alert">
                {speechLab.recognitionError}
              </p>
            )}
          </section>
        </div>

        <aside className="mt-6 rounded-xl border border-slate-800/80 bg-slate-900/50 px-5 py-4 text-sm leading-6 text-slate-400">
          <h2 className="mb-1 font-medium text-slate-200">Browser compatibility</h2>
          <p>
            Speech synthesis uses your browser and device voices. Speech
            recognition relies on the browser&apos;s Web Speech API and may send
            audio to a browser/vendor service; it is not consistently available
            in every browser. Chromium browsers generally offer recognition,
            while Firefox does not currently provide native recognition.
            Microphone access typically requires HTTPS or localhost.
          </p>
        </aside>
      </div>
    </main>
  );
}
