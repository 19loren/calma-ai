import { portugueseActivities } from '../data/subjects.js';
import { useAppStore } from '../store/AppStore.jsx';

export default function PortugueseSubjectPage() {
  const { state, actions } = useAppStore();
  const progress = state.subjectProgress.portugues;
  const completedCount = state.completedPortugueseActivities.length;
  const activityIndex = Math.min(completedCount, portugueseActivities.length - 1);
  const activity = portugueseActivities[activityIndex];
  const courseCompleted = completedCount === portugueseActivities.length;
  const activityCompleted =
    courseCompleted && state.completedPortugueseActivities.includes(activity.id);

  return (
    <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-7 sm:px-6 sm:py-9">
      <button
        type="button"
        onClick={actions.goHome}
        className="inline-flex items-center gap-2 rounded-xl px-2 py-1 text-sm font-semibold text-teal-800 transition hover:bg-teal-50 dark:text-teal-200 dark:hover:bg-teal-950/50"
      >
        <span aria-hidden="true">←</span> Voltar às matérias
      </button>

      <section className="rounded-[2rem] border border-violet-100 bg-gradient-to-br from-violet-50 via-white to-teal-50 p-6 dark:border-violet-900/70 dark:from-slate-900 dark:via-slate-900 dark:to-slate-900 sm:p-9">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-center">
          <div className="flex items-start gap-4">
            <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-violet-100 text-xl font-bold text-violet-800 dark:bg-violet-900/60 dark:text-violet-200">
              Aa
            </span>
            <div>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200">
                Matéria disponível
              </span>
              <h1 className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
                Vamos de Português, {state.studentId}?
              </h1>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-600 dark:text-slate-300 sm:text-base">
                Ler e escrever abrem caminhos. Explore textos que fazem parte da sua
                rotina, com calma e sem pressa.
              </p>
            </div>
          </div>
          <div className="min-w-52 rounded-2xl border border-white bg-white/80 p-4 shadow-sm dark:border-slate-700 dark:bg-slate-800/80">
            <div className="flex items-center justify-between gap-3 text-sm">
              <span className="font-semibold text-slate-700 dark:text-slate-200">
                Seu progresso
              </span>
              <span className="font-bold text-violet-700 dark:text-violet-300">
                {progress.progress}%
              </span>
            </div>
            <div
              className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700"
              role="progressbar"
              aria-label="Progresso em Português"
              aria-valuenow={progress.progress}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className="h-full rounded-full bg-violet-500 transition-all"
                style={{ width: `${progress.progress}%` }}
              />
            </div>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
              Unidade {progress.currentUnit} de {progress.totalUnits}
            </p>
          </div>
        </div>
      </section>

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(280px,0.65fr)]">
        <section className="space-y-5 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-7">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-violet-700 dark:text-violet-300">
                Unidade {activity.unit} • 10 min
              </p>
              <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
                {activity.title}
              </h2>
            </div>
            {activityCompleted && (
              <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200">
                Concluída ✓
              </span>
            )}
          </div>

          {courseCompleted ? (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 dark:border-emerald-800 dark:bg-emerald-950/40">
              <p className="font-semibold text-emerald-900 dark:text-emerald-200">
                Mandou bem! Você concluiu as atividades disponíveis desta trilha.
              </p>
              <p className="mt-1 text-sm leading-relaxed text-emerald-800 dark:text-emerald-300">
                Seu progresso em Português foi atualizado sem alterar Matemática. Em
                breve, novas atividades para continuar sua jornada.
              </p>
            </div>
          ) : (
            <>
              <div className="rounded-2xl border border-violet-100 bg-violet-50/70 p-5 dark:border-violet-900 dark:bg-violet-950/30">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-violet-800 dark:text-violet-300">
                  {activity.description}
                </p>
                <p className="text-base leading-relaxed text-slate-800 dark:text-slate-100">
                  “{activity.passage}”
                </p>
                <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                  — {activity.source}
                </p>
              </div>

              {activity.responseType === 'written' ? (
                <div className="space-y-3">
                  <label
                    htmlFor="portuguese-written-answer"
                    className="block text-base font-semibold text-slate-900 dark:text-white"
                  >
                    {activity.question}
                  </label>
                  <textarea
                    id="portuguese-written-answer"
                    rows={5}
                    maxLength={1200}
                    value={state.portugueseWrittenAnswer}
                    onChange={(event) =>
                      actions.setPortugueseWrittenAnswer(event.target.value)
                    }
                    disabled={state.apiStatus === 'requesting'}
                    placeholder="Escreva sua mensagem aqui..."
                    className="w-full rounded-2xl border-2 border-slate-300 bg-slate-50 p-4 text-base leading-relaxed text-slate-900 transition focus:border-violet-600 focus:bg-white focus:outline-none disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800/80 dark:text-white dark:focus:border-violet-500 dark:focus:bg-slate-900"
                  />
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    O texto será enviado ao tutor para receber uma orientação.
                  </p>
                  <button
                    type="button"
                    disabled={
                      !state.portugueseWrittenAnswer.trim() ||
                      state.apiStatus === 'requesting'
                    }
                    onClick={() =>
                      actions.submitPortugueseWriting(
                        state.portugueseWrittenAnswer,
                        activity,
                      )
                    }
                    className="w-full rounded-2xl bg-violet-700 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-violet-800 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-violet-600 dark:hover:bg-violet-500"
                  >
                    {state.apiStatus === 'requesting'
                      ? 'Enviando texto ao tutor…'
                      : 'Enviar meu texto ao tutor'}
                  </button>
                  {state.apiError && (
                    <p
                      role="status"
                      className="rounded-xl bg-rose-50 p-3 text-sm text-rose-800 dark:bg-rose-950/40 dark:text-rose-200"
                    >
                      {state.apiError}
                    </p>
                  )}
                  {state.portugueseWritingFeedback && (
                    <div
                      role="status"
                      className="space-y-3 rounded-2xl border border-violet-200 bg-violet-50/70 p-4 text-sm leading-relaxed text-violet-950 dark:border-violet-800 dark:bg-violet-950/30 dark:text-violet-100"
                    >
                      <p className="font-semibold">Orientação do tutor</p>
                      <p>{state.portugueseWritingFeedback}</p>
                      <button
                        type="button"
                        onClick={() =>
                          actions.completePortugueseWriting(activity.id)
                        }
                        className="rounded-xl bg-violet-700 px-4 py-2.5 font-semibold text-white transition hover:bg-violet-800 dark:bg-violet-600 dark:hover:bg-violet-500"
                      >
                        Concluir atividade e avançar
                      </button>
                    </div>
                  )}
                </div>
              ) : (
                <>
                  <fieldset>
                    <legend className="mb-3 text-base font-semibold text-slate-900 dark:text-white">
                      {activity.question}
                    </legend>
                    <div className="space-y-2">
                      {activity.choices.map((answer) => {
                        const selected = state.selectedPortugueseAnswer === answer.value;
                        const correctAnswer = answer.value === activity.correctAnswer;
                        const correct = state.portugueseAnswerSubmitted && correctAnswer;
                        const incorrect =
                          state.portugueseAnswerSubmitted && selected && !correctAnswer;
                        return (
                          <label
                            key={answer.value}
                            className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3.5 text-sm transition ${
                              correct
                                ? 'border-emerald-400 bg-emerald-50 text-emerald-900 dark:border-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-200'
                                : incorrect
                                  ? 'border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/30 dark:text-amber-200'
                                  : selected
                                    ? 'border-violet-400 bg-violet-50 text-violet-900 dark:border-violet-700 dark:bg-violet-950/40 dark:text-violet-200'
                                    : 'border-slate-200 bg-white text-slate-700 hover:border-violet-300 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200'
                            }`}
                          >
                            <input
                              type="radio"
                              name="mutirao-answer"
                              value={answer.value}
                              checked={selected}
                              onChange={() => actions.setPortugueseAnswer(answer.value)}
                              className="accent-violet-600"
                            />
                            <span className="flex-1">{answer.label}</span>
                            {correct && <span aria-label="Resposta correta">✓</span>}
                          </label>
                        );
                      })}
                    </div>
                  </fieldset>

                  {state.portugueseAnswerSubmitted && (
                    <p
                      role="status"
                      className={`rounded-xl p-3 text-sm ${
                        state.selectedPortugueseAnswer === activity.correctAnswer
                          ? 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200'
                          : 'bg-amber-50 text-amber-900 dark:bg-amber-950/40 dark:text-amber-200'
                      }`}
                    >
                      {state.selectedPortugueseAnswer === activity.correctAnswer
                        ? activity.success
                        : activity.hint}
                    </p>
                  )}

                  <button
                    type="button"
                    disabled={!state.selectedPortugueseAnswer}
                    onClick={actions.submitPortugueseAnswer}
                    className="w-full rounded-2xl bg-teal-700 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-teal-600 dark:hover:bg-teal-500"
                  >
                    Conferir minha resposta
                  </button>
                </>
              )}
            </>
          )}
        </section>

        <aside className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Sua trilha
            </p>
            <h2 className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
              Português para sua rotina
            </h2>
          </div>
          <div className="space-y-3">
            {portugueseActivities.map((item, index) => {
              const isCompleted = state.completedPortugueseActivities.includes(item.id);
              const available = index === completedCount || isCompleted;
              return (
                <div
                  key={item.id}
                  className={`flex gap-3 rounded-2xl border p-3.5 ${
                    isCompleted
                      ? 'border-emerald-200 bg-emerald-50/70 dark:border-emerald-800 dark:bg-emerald-950/30'
                      : available
                        ? 'border-violet-200 bg-violet-50/60 dark:border-violet-900 dark:bg-violet-950/25'
                        : 'border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-800/60'
                  }`}
                >
                  <span
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-sm font-bold ${
                      isCompleted
                        ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200'
                        : available
                          ? 'bg-violet-100 text-violet-800 dark:bg-violet-900 dark:text-violet-200'
                          : 'bg-slate-200 text-slate-500 dark:bg-slate-700 dark:text-slate-400'
                    }`}
                  >
                    {isCompleted ? '✓' : available ? index + 1 : '🔒'}
                  </span>
                  <div>
                    <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                      {item.title}
                      {isCompleted && (
                        <span className="ml-1.5 text-xs font-medium text-emerald-700 dark:text-emerald-300">
                          Concluída
                        </span>
                      )}
                    </p>
                    <p className="mt-0.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                      {item.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
          <p className="rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-500 dark:bg-slate-800/70 dark:text-slate-400">
            As matérias têm trilhas independentes. Seu progresso em Português não muda
            sua jornada em Matemática.
          </p>
        </aside>
      </div>
    </main>
  );
}
