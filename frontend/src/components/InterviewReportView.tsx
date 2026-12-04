import type { InterviewReport } from "../api";

interface InterviewReportViewProps {
  onBack: () => void;
  report: InterviewReport;
}

const scoreLabels: { key: keyof InterviewReport["questions"][number]["scores"]; label: string }[] = [
  { key: "technical_accuracy", label: "Technical accuracy" },
  { key: "depth", label: "Depth" },
  { key: "clarity", label: "Clarity" },
  { key: "relevance", label: "Relevance" },
  { key: "communication", label: "Communication" },
];

function FeedbackList({ items }: { items: string[] }) {
  return (
    <ul className="mt-3 space-y-2 text-sm leading-6 text-slate-700">
      {items.map((item, index) => (
        <li className="flex gap-2" key={`${index}-${item}`}>
          <span aria-hidden="true" className="text-teal-700">•</span>
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export default function InterviewReportView({
  onBack,
  report,
}: InterviewReportViewProps) {
  return (
    <main className="min-h-screen bg-stone-50 px-4 py-6 text-slate-900 sm:px-6 sm:py-10">
      <div className="mx-auto max-w-5xl">
        <header className="mb-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className="flex size-10 items-center justify-center rounded-xl bg-teal-700 text-sm font-bold text-white">
              MI
            </span>
            <span className="font-semibold tracking-tight">Mock interview</span>
          </div>
          <button
            className="rounded-xl border border-stone-300 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-800"
            onClick={onBack}
            type="button"
          >
            Back to interview
          </button>
        </header>

        <section className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-8">
          <p className="text-sm font-semibold uppercase tracking-wide text-teal-800">
            PERFORMANCE REPORT
          </p>
          <div className="mt-3 flex flex-wrap items-end justify-between gap-5">
            <div>
              <h1 className="text-3xl font-semibold tracking-tight">
                Interview performance
              </h1>
              <p className="mt-3 max-w-2xl leading-7 text-slate-600">
                {report.summary}
              </p>
            </div>
            <div
              aria-label={`Overall score: ${report.overall_score} out of 10`}
              className="flex size-24 shrink-0 flex-col items-center justify-center rounded-full border-4 border-teal-700 bg-teal-50"
            >
              <span className="text-3xl font-bold text-teal-900">
                {report.overall_score}
              </span>
              <span className="text-xs font-medium text-slate-600">/ 10</span>
            </div>
          </div>

          <div className="mt-8 grid gap-5 md:grid-cols-2">
            <section className="rounded-xl border border-teal-100 bg-teal-50/50 p-5">
              <h2 className="font-semibold text-teal-950">Strengths</h2>
              <FeedbackList items={report.strengths} />
            </section>
            <section className="rounded-xl border border-amber-100 bg-amber-50/60 p-5">
              <h2 className="font-semibold text-amber-950">Improvements</h2>
              <FeedbackList items={report.improvements} />
            </section>
          </div>
        </section>

        <section aria-labelledby="question-results" className="mt-8">
          <h2 className="mb-4 text-xl font-semibold" id="question-results">
            Answered questions ({report.questions.length})
          </h2>
          <div className="space-y-5">
            {report.questions.map((question) => (
              <article
                className="rounded-2xl border border-stone-200 bg-white p-5 sm:p-7"
                key={question.question_id}
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span className="rounded-full bg-teal-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-teal-900">
                    {question.topic}
                  </span>
                  <span className="text-sm text-slate-500">
                    Question {question.question_order}
                  </span>
                </div>
                <h3 className="mt-4 text-lg font-semibold leading-7">
                  {question.question_text}
                </h3>
                <div className="mt-4 rounded-xl bg-stone-50 p-4">
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Your answer
                  </h4>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">
                    {question.transcript}
                  </p>
                </div>
                <p className="mt-4 leading-7 text-slate-700">
                  {question.feedback}
                </p>

                <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
                  {scoreLabels.map(({ key, label }) => (
                    <div
                      className="rounded-xl border border-stone-200 px-3 py-3"
                      key={key}
                    >
                      <dt className="text-xs leading-5 text-slate-500">
                        {label}
                      </dt>
                      <dd className="mt-1 text-lg font-semibold text-teal-900">
                        {question.scores[key]}
                        <span className="text-sm font-normal text-slate-500">
                          {" "}/ 10
                        </span>
                      </dd>
                    </div>
                  ))}
                </dl>

                <div className="mt-5 grid gap-5 sm:grid-cols-2">
                  <div>
                    <h4 className="text-sm font-semibold">What went well</h4>
                    <FeedbackList items={question.strengths} />
                  </div>
                  <div>
                    <h4 className="text-sm font-semibold">To work on</h4>
                    <FeedbackList items={question.improvements} />
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}
