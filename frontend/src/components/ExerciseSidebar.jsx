import { useAppStore, useCurrentExercises } from '../store/AppStore.jsx';

function getStatus(exercise) {
  if (exercise.status === 'concluido') {
    return {
      label: 'Concluído ✓',
      className:
        'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
    };
  }
  if (exercise.status === 'em_andamento') {
    return {
      label: 'Em andamento',
      className: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
    };
  }
  return {
    label: 'Não iniciado',
    className: 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400',
  };
}

export default function ExerciseSidebar() {
  const { state, actions } = useAppStore();
  const exercises = useCurrentExercises();
  const completed = exercises.filter((exercise) => exercise.status === 'concluido').length;
  const percent = Math.min(100, (state.validAttemptsToday / state.dailyGoal) * 100);
  const remaining = Math.max(0, state.dailyGoal - state.validAttemptsToday);

  return (
    <aside className="space-y-4 lg:col-span-4">
      <div className="space-y-3.5 rounded-3xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900 dark:text-white">
              Exercícios da Folha
            </h2>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              {topicLabel(state.topic)} • {contextLabel(state.context)}
            </p>
          </div>
          <span className="rounded-full bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-700 dark:bg-teal-950/70 dark:text-teal-300">
            {completed}/{exercises.length} feitos
          </span>
        </div>

        <div className="space-y-2.5">
          {exercises.map((exercise) => {
            const active = exercise.id === state.activeExerciseId;
            const status = getStatus(exercise);
            return (
              <button
                type="button"
                key={exercise.id}
                onClick={() => actions.selectExercise(exercise.id)}
                className={`w-full space-y-1.5 rounded-2xl p-3.5 text-left transition ${
                  active
                    ? 'border-2 border-teal-600 bg-teal-50/70 dark:border-teal-500 dark:bg-teal-950/40'
                    : 'border border-slate-200 bg-slate-50/80 hover:bg-slate-100 dark:border-slate-700/80 dark:bg-slate-800/50 dark:hover:bg-slate-800'
                }`}
              >
                <span className="flex items-center justify-between gap-2">
                  <span
                    className={`text-xs font-bold uppercase tracking-wide ${
                      active
                        ? 'text-teal-700 dark:text-teal-300'
                        : 'text-slate-500 dark:text-slate-400'
                    }`}
                  >
                    Exercício {exercise.numero}
                  </span>
                  <span
                    className={`rounded-md px-2 py-0.5 text-[11px] font-semibold ${status.className}`}
                  >
                    {status.label}
                  </span>
                </span>
                <span className="block text-sm font-semibold leading-snug text-slate-900 dark:text-white">
                  {exercise.titulo}
                </span>
              </button>
            );
          })}
        </div>

        <button
          type="button"
          onClick={() => actions.setModal('customExercise', true)}
          className="flex w-full items-center justify-center gap-2 rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm font-semibold text-teal-700 transition hover:border-teal-600 hover:bg-teal-50/70 dark:border-slate-700 dark:bg-slate-800/80 dark:text-teal-300 dark:hover:bg-teal-950/40"
        >
          <span>+ Digitar um exercício meu</span>
        </button>
      </div>

      <div className="space-y-2.5 rounded-3xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-5">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Meta Construtiva de Hoje
          </span>
          <span className="text-xs font-semibold text-teal-700 dark:text-teal-300">
            {state.todayCompleted
              ? `${state.dailyGoal} de ${state.dailyGoal} tentativas válidas ✓`
              : `${state.validAttemptsToday} de ${state.dailyGoal} tentativas válidas`}
          </span>
        </div>
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
          <div
            className="h-full rounded-full bg-teal-600 transition-all duration-500 dark:bg-teal-500"
            style={{ width: `${percent}%` }}
          />
        </div>
        <p className="text-xs leading-relaxed text-slate-500 dark:text-slate-400">
          {state.todayCompleted ? (
            <>
              Você fechou o <strong>4º dia seguido</strong> e ganhou +10 moedas! Amanhã
              (Sex) vale bônus de <strong>+25 moedas</strong>.
            </>
          ) : (
            <>
              Envie mais {remaining} tentativa{remaining === 1 ? '' : 's'} de raciocínio
              hoje para fechar o <strong>4º dia seguido</strong> e ganhar +10 moedas.
            </>
          )}
        </p>
      </div>
    </aside>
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
