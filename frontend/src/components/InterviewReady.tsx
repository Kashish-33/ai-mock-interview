import {
  difficultyOptions,
  getDifficultyLabel,
  getSelectedTopics,
  type InterviewConfiguration,
} from "../interview";

interface InterviewReadyProps {
  configuration: InterviewConfiguration;
  onEdit: () => void;
  onOpenSpeechLab: () => void;
}

export default function InterviewReady({
  configuration,
  onEdit,
  onOpenSpeechLab,
}: InterviewReadyProps) {
  const topics = getSelectedTopics(configuration);
  const difficultyDescription =
    difficultyOptions.find(
      (option) => option.value === configuration.difficulty,
    )?.description ?? "";

  return (
    <main className="min-h-screen bg-stone-50 px-4 py-8 text-slate-900 sm:px-6 sm:py-12">
      <div className="mx-auto max-w-3xl">
        <header className="flex items-center gap-3">
          <span className="flex size-10 items-center justify-center rounded-xl bg-teal-700 text-sm font-bold text-white">
            MI
          </span>
          <span className="font-semibold tracking-tight">Mock interview</span>
        </header>

        <section className="mt-14 rounded-2xl border border-stone-200 bg-white p-6 sm:p-9">
          <p className="text-sm font-semibold text-teal-800">CONFIGURATION SAVED</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight">
            Your interview is ready
          </h1>
          <p className="mt-3 max-w-xl leading-7 text-slate-600">
            Your settings are saved in this page&apos;s React state. No questions
            have been generated yet.
          </p>

          <dl className="mt-8 grid gap-6 border-t border-stone-100 pt-6 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Topics
              </dt>
              <dd className="mt-2 flex flex-wrap gap-2">
                {topics.map((topic) => (
                  <span
                    className="rounded-full bg-teal-50 px-3 py-1.5 text-sm text-teal-900"
                    key={topic.id}
                  >
                    {topic.label}
                  </span>
                ))}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Difficulty
              </dt>
              <dd className="mt-1 font-medium">
                {getDifficultyLabel(configuration.difficulty)}
              </dd>
              <p className="mt-1 text-sm text-slate-500">
                {difficultyDescription}
              </p>
            </div>
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Question count
              </dt>
              <dd className="mt-1 font-medium">
                {configuration.questionCount} questions
              </dd>
            </div>
          </dl>

          <div className="mt-9 flex flex-col-reverse gap-3 border-t border-stone-100 pt-6 sm:flex-row sm:justify-between">
            <button
              className="rounded-xl border border-stone-300 px-5 py-3 text-sm font-semibold text-slate-700 transition-colors hover:bg-stone-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800"
              onClick={onEdit}
              type="button"
            >
              Edit configuration
            </button>
            <button
              className="rounded-xl bg-teal-800 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800"
              onClick={onOpenSpeechLab}
              type="button"
            >
              Open Speech Lab prototype
            </button>
          </div>
        </section>
      </div>
    </main>
  );
}
