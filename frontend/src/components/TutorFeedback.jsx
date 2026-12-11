import { useAppStore } from '../store/AppStore.jsx';

const feedbackStyles = {
  sucesso: {
    badge:
      'border-emerald-300 bg-emerald-100 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950 dark:text-emerald-200',
    prompt:
      'border-emerald-200 bg-emerald-50/70 dark:border-emerald-800/70 dark:bg-emerald-950/35',
  },
  alerta: {
    badge:
      'border-amber-300 bg-amber-100 text-amber-900 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-200',
    prompt:
      'border-amber-200 bg-amber-50/70 dark:border-amber-800/70 dark:bg-amber-950/35',
  },
  neutro: {
    badge:
      'border-teal-200 bg-teal-50 text-teal-800 dark:border-teal-800 dark:bg-teal-950/70 dark:text-teal-200',
    prompt:
      'border-teal-200/90 bg-teal-50/80 dark:border-teal-800/70 dark:bg-teal-950/40',
  },
};

export default function TutorFeedback({ exercise }) {
  const { state, actions } = useAppStore();
  const { feedback } = state;
  const styles = feedbackStyles[feedback.type] ?? feedbackStyles.neutro;
  const completed = exercise.status === 'concluido';

  return (
    <section className="surface-transition space-y-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span
            className={`rounded-full border px-3 py-1 text-xs font-semibold ${styles.badge}`}
          >
            {feedback.diagnosis}
          </span>
          <span className="text-[11px] text-slate-400 dark:text-slate-500">
            {feedback.rule}
          </span>
        </div>
        {state.previousAttempt && (
          <button
            type="button"
            onClick={actions.togglePreviousAttempt}
            className="text-xs font-medium text-slate-500 underline hover:text-teal-700 dark:text-slate-400 dark:hover:text-teal-300"
          >
            {state.showPreviousAttempt ? 'Ocultar tentativa anterior' : 'Ver tentativa anterior'}
          </button>
        )}
      </div>

      {state.showPreviousAttempt && state.previousAttempt && (
        <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-300 sm:text-sm">
          <span className="mb-1 block font-semibold text-slate-700 dark:text-slate-200">
            Sua tentativa registrada antes:
          </span>
          <p className="italic">"{state.previousAttempt}"</p>
        </div>
      )}

      <p aria-live="polite" className="text-[16.5px] leading-relaxed text-slate-700 dark:text-slate-200">
        {feedback.explanation}
      </p>

      {feedback.question && (
        <div className={`space-y-1 rounded-2xl border p-4 ${styles.prompt}`}>
          <span className="block text-xs font-bold uppercase tracking-wider text-teal-800 dark:text-teal-300">
            Próximo passo para você tentar:
          </span>
          <p className="text-[16.5px] font-medium leading-relaxed text-slate-900 dark:text-white">
            {feedback.question}
          </p>
        </div>
      )}

      {completed && (
        <div className="flex flex-col items-start justify-between gap-4 rounded-2xl border-2 border-emerald-500/70 bg-emerald-50 p-4 dark:bg-emerald-950/40 sm:flex-row sm:items-center sm:p-5">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-base font-bold text-emerald-700 dark:text-emerald-300">
                Exercício concluído! ✓
              </span>
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900 dark:bg-amber-900/70 dark:text-amber-200">
                +5 moedas ganhas 🪙
              </span>
            </div>
            <p className="text-sm text-emerald-900 dark:text-emerald-200">
              {exercise.resumoConclusao}
            </p>
          </div>
          <button
            type="button"
            onClick={actions.nextExercise}
            className="w-full shrink-0 rounded-2xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white shadow-xs transition hover:bg-emerald-700 sm:w-auto"
          >
            Ir para o próximo exercício →
          </button>
        </div>
      )}
    </section>
  );
}
