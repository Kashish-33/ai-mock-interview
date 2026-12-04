import { useState, type FormEvent } from "react";
import {
  difficultyOptions,
  getCustomTopicLabel,
  getDifficultyLabel,
  getSelectedTopics,
  interviewTopics,
  questionCountOptions,
  type InterviewConfiguration,
  type InterviewTopicId,
} from "../interview";

interface InterviewSetupProps {
  configuration: InterviewConfiguration;
  errorMessage: string;
  isStarting: boolean;
  onConfigurationChange: (configuration: InterviewConfiguration) => void;
  onStart: (configuration: InterviewConfiguration) => Promise<void>;
}

export default function InterviewSetup({
  configuration,
  errorMessage,
  isStarting,
  onConfigurationChange,
  onStart,
}: InterviewSetupProps) {
  const [validationMessage, setValidationMessage] = useState("");
  const selectedTopics = getSelectedTopics(configuration);

  function updateConfiguration(
    updates: Partial<InterviewConfiguration>,
  ) {
    onConfigurationChange({ ...configuration, ...updates });
    setValidationMessage("");
  }

  function toggleTopic(topicId: InterviewTopicId) {
    const topics = configuration.topics.includes(topicId)
      ? configuration.topics.filter((selected) => selected !== topicId)
      : [...configuration.topics, topicId];

    updateConfiguration({ topics });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const customTopic = getCustomTopicLabel(configuration);

    if (configuration.topics.length === 0 && !customTopic) {
      setValidationMessage("Select at least one topic to continue.");
      return;
    }

    onStart({ ...configuration, customTopic });
  }

  return (
    <main className="min-h-screen bg-stone-50 px-4 py-8 text-slate-900 sm:px-6 sm:py-12">
      <div className="mx-auto max-w-6xl">
        <header className="mb-10 flex items-center justify-between">
          <a
            aria-label="Mock interview home"
            className="flex items-center gap-3"
            href="#setup"
          >
            <span className="flex size-10 items-center justify-center rounded-xl bg-teal-700 text-sm font-bold text-white">
              MI
            </span>
            <span className="font-semibold tracking-tight">Mock interview</span>
          </a>
          <span className="text-sm text-slate-500">Interview setup</span>
        </header>

        <div className="mb-8 max-w-2xl">
          <p className="mb-2 text-sm font-semibold text-teal-800">
            PERSONALIZE YOUR SESSION
          </p>
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Configure your interview
          </h1>
          <p className="mt-3 leading-7 text-slate-600">
            Choose the areas you want to practice and set a level that feels
            right for you.
          </p>
        </div>

        <form
          className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px]"
          id="setup"
          onSubmit={handleSubmit}
        >
          <div className="space-y-6">
            <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7">
              <div className="mb-5">
                <h2 className="text-lg font-semibold">Interview topics</h2>
                <p className="mt-1 text-sm leading-6 text-slate-600">
                  Select one or more areas. You can combine topics.
                </p>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                {interviewTopics.map((topic) => {
                  const selected = configuration.topics.includes(topic.id);

                  return (
                    <button
                      aria-pressed={selected}
                      className={`flex min-h-12 items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700 ${
                        selected
                          ? "border-teal-700 bg-teal-50 text-teal-950"
                          : "border-stone-200 bg-white text-slate-700 hover:border-stone-400"
                      }`}
                      key={topic.id}
                      onClick={() => toggleTopic(topic.id)}
                      type="button"
                    >
                      <span
                        aria-hidden="true"
                        className={`flex size-5 shrink-0 items-center justify-center rounded border text-xs ${
                          selected
                            ? "border-teal-700 bg-teal-700 text-white"
                            : "border-slate-300 bg-white"
                        }`}
                      >
                        {selected ? "✓" : ""}
                      </span>
                      {topic.label}
                    </button>
                  );
                })}
              </div>

              <div className="mt-5 border-t border-stone-100 pt-5">
                <label
                  className="mb-2 block text-sm font-medium text-slate-800"
                  htmlFor="custom-topic"
                >
                  Add a custom topic <span className="font-normal text-slate-500">(optional)</span>
                </label>
                <input
                  autoComplete="off"
                  className="w-full rounded-xl border border-stone-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none placeholder:text-slate-400 focus:border-teal-700 focus:ring-2 focus:ring-teal-700/15"
                  id="custom-topic"
                  maxLength={80}
                  onChange={(event) =>
                    updateConfiguration({ customTopic: event.target.value })
                  }
                  placeholder="e.g. Cloud computing"
                  value={configuration.customTopic}
                />
              </div>
            </section>

            <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7">
              <fieldset>
                <legend className="text-lg font-semibold">Difficulty</legend>
                <p className="mb-4 mt-1 text-sm leading-6 text-slate-600">
                  Choose the depth you want to practice.
                </p>
                <div className="grid gap-3 md:grid-cols-3">
                  {difficultyOptions.map((option) => {
                    const selected = configuration.difficulty === option.value;

                    return (
                      <label
                        className={`cursor-pointer rounded-xl border p-4 transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-teal-700 ${
                          selected
                            ? "border-teal-700 bg-teal-50"
                            : "border-stone-200 hover:border-stone-400"
                        }`}
                        key={option.value}
                      >
                        <span className="flex items-center gap-2 font-medium">
                          <input
                            checked={selected}
                            className="accent-teal-700"
                            name="difficulty"
                            onChange={() =>
                              updateConfiguration({
                                difficulty: option.value,
                              })
                            }
                            type="radio"
                            value={option.value}
                          />
                          {option.label}
                        </span>
                        <span className="mt-2 block pl-6 text-xs leading-5 text-slate-600">
                          {option.description}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>
            </section>

            <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7">
              <fieldset>
                <legend className="text-lg font-semibold">Question count</legend>
                <p className="mb-4 mt-1 text-sm leading-6 text-slate-600">
                  Set the length of your practice session.
                </p>
                <div className="grid grid-cols-3 gap-3 max-[450px]:gap-2">
                  {questionCountOptions.map((count) => {
                    const selected = configuration.questionCount === count;

                    return (
                      <label
                        className={`flex min-w-0 cursor-pointer items-center justify-center gap-2 rounded-xl border px-3 py-3 font-medium transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-teal-700 max-[450px]:flex-col max-[450px]:gap-1 max-[450px]:px-2 max-[450px]:py-2.5 max-[450px]:text-xs max-[380px]:gap-1 max-[380px]:px-1 max-[380px]:py-2 max-[380px]:text-xs ${
                          selected
                            ? "border-teal-700 bg-teal-50 text-teal-950"
                            : "border-stone-200 text-slate-700 hover:border-stone-400"
                        }`}
                        key={count}
                      >
                        <input
                          checked={selected}
                          className="m-0 accent-teal-700"
                          name="question-count"
                          onChange={() =>
                            updateConfiguration({
                              questionCount: count,
                            })
                          }
                          type="radio"
                          value={count}
                        />
                        <span className="flex min-w-0 items-center justify-center gap-1 whitespace-nowrap max-[380px]:flex-col max-[380px]:gap-0 max-[380px]:text-[11px] max-[380px]:leading-tight">
                          <span>{count}</span>
                          <span>questions</span>
                        </span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>
            </section>
          </div>

          <aside className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-6 lg:sticky lg:top-8">
            <p className="text-sm font-semibold text-teal-800">SESSION SUMMARY</p>
            <h2 className="mt-2 text-xl font-semibold">Your interview</h2>

            <dl className="mt-6 space-y-5">
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                  Topics
                </dt>
                <dd className="mt-2">
                  {selectedTopics.length > 0 ? (
                    <ul className="flex flex-wrap gap-2">
                      {selectedTopics.map((topic) => (
                        <li
                          className="rounded-full bg-teal-50 px-3 py-1 text-sm text-teal-900"
                          key={topic.id}
                        >
                          {topic.label}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-slate-500">
                      No topics selected yet
                    </p>
                  )}
                </dd>
              </div>
              <div className="flex items-baseline justify-between gap-4 border-t border-stone-100 pt-4">
                <dt className="text-sm text-slate-600">Difficulty</dt>
                <dd className="text-sm font-medium">
                  {getDifficultyLabel(configuration.difficulty)}
                </dd>
              </div>
              <div className="flex items-baseline justify-between gap-4 border-t border-stone-100 pt-4">
                <dt className="text-sm text-slate-600">Questions</dt>
                <dd className="text-sm font-medium">
                  {configuration.questionCount}
                </dd>
              </div>
            </dl>

            {(validationMessage || errorMessage) && (
              <p className="mt-5 text-sm text-rose-700" role="alert">
                {validationMessage || errorMessage}
              </p>
            )}
            {!validationMessage && selectedTopics.length === 0 && (
              <p className="mt-5 text-sm text-slate-500">
                Choose at least one topic to continue.
              </p>
            )}

            <button
              aria-busy={isStarting}
              className="mt-6 w-full rounded-xl bg-teal-800 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-teal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800 disabled:cursor-wait disabled:opacity-60"
              disabled={isStarting}
              type="submit"
            >
              {isStarting ? "Starting interview…" : "Start interview"}
            </button>
            <p className="mt-3 text-center text-xs leading-5 text-slate-500">
              Your choices are saved in this session.
            </p>
          </aside>
        </form>

        <footer className="mt-10 border-t border-stone-200 pt-5 text-xs text-slate-500">
          Configure your practice session before you begin.
        </footer>
      </div>
    </main>
  );
}
