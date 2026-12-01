import { useAppStore } from '../store/AppStore.jsx';

const topicOptions = [
  ['porcentagem', 'Porcentagem'],
  ['regra_de_tres', 'Regra de Três'],
  ['fracoes_medidas', 'Frações e Medidas'],
];

const contextOptions = [
  ['mercado', 'Compras no Mercado'],
  ['casa', 'Contas da Casa'],
  ['trabalho', 'Salário e Trabalho'],
];

export default function ContextBar() {
  const { state, actions } = useAppStore();
  const selectClass =
    'w-full cursor-pointer rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-medium text-slate-800 focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 sm:w-52';

  return (
    <section className="border-b border-slate-200/80 bg-white dark:border-slate-800 dark:bg-slate-900/70">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex w-full flex-wrap items-center gap-3 sm:gap-5 lg:w-auto">
          <div className="flex flex-1 items-center gap-2 sm:flex-initial">
            <label
              htmlFor="select-conteudo"
              className="whitespace-nowrap text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Conteúdo:
            </label>
            <select
              id="select-conteudo"
              value={state.topic}
              onChange={(event) => actions.changeContext(event.target.value, state.context)}
              className={selectClass}
            >
              {topicOptions.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-1 items-center gap-2 sm:flex-initial">
            <label
              htmlFor="select-contexto"
              className="whitespace-nowrap text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400"
            >
              Dia a dia:
            </label>
            <select
              id="select-contexto"
              value={state.context}
              onChange={(event) => actions.changeContext(state.topic, event.target.value)}
              className={`${selectClass} sm:w-56`}
            >
              {contextOptions.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          <span>Tutor Socrático ativo • Não entrega resposta pronta</span>
        </div>
      </div>
    </section>
  );
}
