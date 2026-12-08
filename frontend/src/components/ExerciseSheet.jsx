import { useRef } from 'react';
import { useActiveExercise, useAppStore } from '../store/AppStore.jsx';
import TutorFeedback from './TutorFeedback.jsx';

const symbols = [' + ', ' - ', ' × ', ' ÷ ', '%', ' = '];

export default function ExerciseSheet() {
  const { state, actions } = useAppStore();
  const exercise = useActiveExercise();
  const answerInput = useRef(null);

  function insertSymbol(symbol) {
    const input = answerInput.current;
    if (!input) return;
    const start = input.selectionStart;
    const end = input.selectionEnd;
    const nextAnswer =
      state.answer.slice(0, start) + symbol + state.answer.slice(end);
    actions.setAnswer(nextAnswer);
    requestAnimationFrame(() => {
      input.focus();
      input.setSelectionRange(start + symbol.length, start + symbol.length);
    });
  }

  function submitAnswer() {
    actions.submit(state.answer);
    if (!state.answer.trim()) answerInput.current?.focus();
  }

  return (
    <section className="space-y-5 lg:col-span-8">
      <article className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-lg bg-teal-600 px-2.5 py-1 text-xs font-bold uppercase tracking-wider text-white">
              Exercício {exercise.numero}
            </span>
            <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {topicLabel(state.topic)} • {contextLabel(state.context)}
            </span>
          </div>
          <button
            type="button"
            onClick={actions.toggleVisualHint}
            className="flex items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3.5 py-1.5 text-xs font-medium text-teal-800 transition hover:bg-teal-100 dark:border-teal-800 dark:bg-teal-950/60 dark:text-teal-200 dark:hover:bg-teal-900/60 sm:text-sm"
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2-2h-2a2 2 0 01-2-2z"
              />
            </svg>
            <span>{state.showVisualHint ? 'Ocultar dica visual' : 'Ver dica visual'}</span>
          </button>
        </div>

        <h1 className="text-lg font-semibold text-slate-900 dark:text-white sm:text-xl">
          {exercise.titulo}
        </h1>
        <div
          className="rounded-2xl border border-slate-200/80 bg-slate-50 p-4 text-[17px] leading-relaxed text-slate-800 dark:border-slate-700/80 dark:bg-slate-800/60 dark:text-slate-100 sm:p-5 sm:text-lg"
          dangerouslySetInnerHTML={{ __html: exercise.enunciadoHTML }}
        />

        {state.showVisualHint && (
          <div className="pt-1">
            <div className="space-y-2.5 rounded-2xl border border-teal-200 bg-teal-50/70 p-4 dark:border-teal-800/70 dark:bg-teal-950/35">
              <p className="text-xs font-semibold text-teal-900 dark:text-teal-200 sm:text-sm">
                {exercise.dicaVisual.titulo}
              </p>
              <div dangerouslySetInnerHTML={{ __html: exercise.dicaVisual.barraHTML }} />
              <p className="text-xs leading-relaxed text-teal-800 dark:text-teal-300 sm:text-sm">
                {exercise.dicaVisual.texto}
              </p>
            </div>
          </div>
        )}
      </article>

      <section className="space-y-4 rounded-3xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label
            htmlFor="student-answer-input"
            className="block text-base font-bold text-slate-900 dark:text-white sm:text-lg"
          >
            Digite sua resposta ou como você pensou:
          </label>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Vale conta parcial, rascunho ou dúvida
          </span>
        </div>
        <textarea
          ref={answerInput}
          id="student-answer-input"
          rows="3"
          value={state.answer}
          onChange={(event) => actions.setAnswer(event.target.value)}
          disabled={state.apiStatus === 'requesting'}
          placeholder="Ex.: Primeiro calculei 10% de 28 que dá 2,80..."
          className="w-full rounded-2xl border-2 border-slate-300 bg-slate-50 p-4 text-[17px] leading-relaxed text-slate-900 transition focus:border-teal-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800/80 dark:text-white dark:focus:border-teal-500 dark:focus:bg-slate-900"
        />

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-xs text-slate-500 dark:text-slate-400">
              Símbolos rápidos:
            </span>
            {symbols.map((symbol) => (
              <button
                type="button"
                key={symbol}
                onClick={() => insertSymbol(symbol)}
                className="h-9 w-9 rounded-xl bg-slate-100 font-semibold text-slate-700 transition hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                {symbol.trim()}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => {
              actions.setAnswer('');
              answerInput.current?.focus();
            }}
            className="text-xs text-slate-400 underline hover:text-slate-600 dark:hover:text-slate-200"
          >
            Limpar campo
          </button>
        </div>

        <div className="flex flex-col items-stretch gap-3 pt-2 sm:flex-row sm:items-center">
          <button
            type="button"
            onClick={submitAnswer}
            disabled={state.apiStatus === 'requesting'}
            className="flex flex-1 items-center justify-center gap-2 rounded-2xl bg-teal-600 px-6 py-3.5 text-base font-semibold text-white shadow-sm transition hover:bg-teal-700 active:scale-[0.99] disabled:cursor-wait disabled:opacity-60"
          >
            <span>
              {state.apiStatus === 'requesting' ? 'Consultando tutor…' : 'Enviar minha tentativa'}
            </span>
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M13 7l5 5m0 0l-5 5m5-5H6"
              />
            </svg>
          </button>
          <button
            type="button"
            onClick={actions.stuck}
            disabled={state.apiStatus === 'requesting'}
            className="rounded-2xl border border-amber-300/80 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-900 transition hover:bg-amber-100 disabled:cursor-wait disabled:opacity-60 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200 dark:hover:bg-amber-900/50"
          >
            Estou travado / Não sei começar
          </button>
          <button
            type="button"
            onClick={actions.requestAnswer}
            disabled={state.apiStatus === 'requesting'}
            className="rounded-2xl border border-slate-300/80 bg-slate-100 px-4 py-3 text-sm font-medium text-slate-700 transition hover:bg-slate-200 disabled:cursor-wait disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            Me dá a resposta logo
          </button>
        </div>
      </section>

      <TutorFeedback exercise={exercise} />
    </section>
  );
}

function topicLabel(topic) {
  return {
    porcentagem: 'Porcentagem',
    regra_de_tres: 'Regra de Três',
    fracoes_medidas: 'Frações e Medidas',
  }[topic];
}

function contextLabel(context) {
  return {
    mercado: 'Compras no Mercado',
    casa: 'Contas da Casa',
    trabalho: 'Salário e Trabalho',
  }[context];
}
