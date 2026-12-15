import { useEffect, useRef } from 'react';
import { useAppStore } from '../store/AppStore.jsx';
import Avatar from './Avatar.jsx';

export default function Header() {
  const { state, actions } = useAppStore();
  const coinButton = useRef(null);

  useEffect(() => {
    const button = coinButton.current;
    if (!button) return undefined;
    button.classList.remove('coin-pop');
    void button.offsetWidth;
    button.classList.add('coin-pop');
    return undefined;
  }, [state.coins]);

  const days = [
    { name: 'Seg', status: 'feito' },
    { name: 'Ter', status: 'feito' },
    { name: 'Qua', status: 'feito' },
    { name: 'Qui', status: state.todayCompleted ? 'feito' : 'hoje' },
    { name: 'Sex', status: 'bonus' },
  ];

  return (
    <header className="surface-transition sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => actions.setModal('avatar', true)}
            className="group relative h-12 w-12 overflow-hidden rounded-2xl border-2 border-teal-600/70 shadow-xs focus:outline-none focus:ring-2 focus:ring-teal-500 dark:border-teal-500/70"
            title="Abrir meu perfil e personalizar avatar"
            aria-label="Abrir meu perfil e personalizar avatar"
          >
            <Avatar
              avatar={state.avatar}
              studentId={state.studentId}
              className="h-full w-full"
            />
            <span className="absolute inset-x-0 bottom-0 bg-slate-900/70 py-0.5 text-center text-[10px] font-medium text-white opacity-90 group-hover:opacity-100">
              Editar
            </span>
          </button>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-semibold text-slate-900 dark:text-white">
                {state.studentId}
              </span>
              <button
                type="button"
                onClick={actions.goHome}
                className="rounded-md border border-teal-200/70 bg-teal-50 px-2 py-0.5 text-xs font-medium text-teal-700 dark:border-teal-800 dark:bg-teal-950/70 dark:text-teal-300"
              >
                Calma.AI
              </button>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Folha de Exercícios Guiada • EJA
            </p>
            <p
              role="status"
              title={
                state.tutorMode === 'basico'
                  ? 'Sem GROQ_API_KEY no servidor: o tutor usa regras e perguntas-guia, sem IA generativa.'
                  : undefined
              }
              className={`mt-0.5 text-[11px] ${
                state.apiStatus === 'online'
                  ? 'text-emerald-700 dark:text-emerald-300'
                  : state.apiStatus === 'requesting' || state.apiStatus === 'checking'
                    ? 'text-amber-700 dark:text-amber-300'
                    : 'text-rose-700 dark:text-rose-300'
              }`}
            >
              {state.apiStatus === 'online'
                ? state.tutorMode === 'basico'
                  ? 'Tutor conectado · modo básico'
                  : 'Tutor conectado'
                : state.apiStatus === 'requesting'
                  ? 'Consultando tutor…'
                  : state.apiStatus === 'checking'
                    ? 'Conectando à API…'
                    : 'API desconectada'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-3 py-1.5 dark:border-slate-700 dark:bg-slate-800/80 sm:gap-3">
          <div className="flex items-center gap-1.5">
            {days.map((day) => {
              const className =
                day.status === 'feito'
                  ? 'bg-emerald-600 text-white'
                  : day.status === 'hoje'
                    ? 'border border-teal-500 bg-teal-50 text-teal-800 dark:bg-teal-950 dark:text-teal-200'
                    : 'border border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-700 dark:bg-amber-950/60 dark:text-amber-200';
              const label =
                day.status === 'feito'
                  ? `${day.name} ✓`
                  : day.status === 'hoje'
                    ? `${day.name} (Hoje)`
                    : `${day.name} +25 🪙`;

              return (
                <span
                  key={day.name}
                  className={`flex items-center gap-1 rounded-xl px-2 py-1 text-xs font-semibold ${className}`}
                  title={
                    day.status === 'bonus'
                      ? 'Complete 5 dias seguidos para ganhar +25 moedas'
                      : 'Dia construtivo concluído'
                  }
                >
                  {label}
                </span>
              );
            })}
          </div>
          <button
            type="button"
            onClick={actions.toggleShield}
            className="relative flex items-center gap-1 rounded-xl border border-sky-200 bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-800 transition hover:bg-sky-100 dark:border-sky-800 dark:bg-sky-950/60 dark:text-sky-200 dark:hover:bg-sky-900/60"
            title="Ver como funciona o Escudo de Folga"
          >
            <span>🛡️</span>
            <span className="hidden sm:inline">Escudo de Folga</span>
            <span>({state.availableShields} disponível)</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            ref={coinButton}
            type="button"
            onClick={() => actions.setModal('avatar', true)}
            className="flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm font-semibold text-amber-900 transition hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200 dark:hover:bg-amber-900/50"
            title="Usar moedas para personalizar seu avatar"
          >
            <span>{state.coins}</span>
            <span className="text-xs font-normal">moedas</span>
            <span>🪙</span>
          </button>
          <button
            type="button"
            onClick={() => actions.setModal('rewards', true)}
            className="rounded-xl border border-emerald-200 bg-emerald-50 p-2 text-emerald-700 transition hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200 dark:hover:bg-emerald-900/50"
            title="Ver recompensas"
            aria-label="Ver recompensas"
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M8 21h8m-4-4v4m-7-17h14v4a7 7 0 01-14 0V4zm0 2H4v2a4 4 0 004 4m12-6h3v2a4 4 0 01-4 4"
              />
            </svg>
          </button>
          {state.locationEnabled && (
            <button
              type="button"
              onClick={() => actions.setModal('places', true)}
              className="flex items-center gap-1 rounded-xl border border-teal-200 bg-teal-50 px-3 py-2 text-xs font-medium text-teal-800 transition hover:bg-teal-100 dark:border-teal-800 dark:bg-teal-950/50 dark:text-teal-200 dark:hover:bg-teal-900/50 sm:text-sm"
              title="Bibliotecas, escolas e Sesc perto de você"
              aria-label="Onde estudar perto de você"
            >
              <span aria-hidden="true">📍</span>
              <span className="hidden sm:inline">Onde estudar</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => actions.setModal('metrics', true)}
            className="rounded-xl bg-slate-100 p-2 text-lg leading-none text-slate-600 transition hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            title="Métricas de uso, latência, tokens e custo"
            aria-label="Abrir métricas"
          >
            <span aria-hidden="true">📊</span>
          </button>
          <button
            type="button"
            onClick={() => actions.setModal('support', true)}
            className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800 transition hover:bg-rose-100 dark:border-rose-800/70 dark:bg-rose-950/40 dark:text-rose-200 dark:hover:bg-rose-900/50 sm:text-sm"
          >
            Preciso de apoio agora
          </button>
          <button
            type="button"
            onClick={() => actions.setModal('settings', true)}
            className="rounded-xl bg-slate-100 p-2 text-lg leading-none text-slate-600 transition hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            title="Configurações"
            aria-label="Configurações"
          >
            <span aria-hidden="true">⚙</span>
          </button>
          <button
            type="button"
            onClick={() => actions.setDarkMode(!state.darkMode)}
            className="rounded-xl bg-slate-100 p-2 text-slate-600 transition hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            title="Alternar modo claro/escuro"
            aria-label="Alternar modo claro/escuro"
          >
            {state.darkMode ? (
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"
                />
              </svg>
            ) : (
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth="2"
                  d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"
                />
              </svg>
            )}
          </button>
        </div>
      </div>

      {state.shieldPopoverOpen && (
        <div className="mx-auto max-w-6xl px-4 pb-3 sm:px-6">
          <div className="flex items-center justify-between gap-4 rounded-2xl border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/70 dark:text-sky-100 sm:text-sm">
            <p>
              <strong>🛡️ Escudo de Folga:</strong> Sabemos que quem estuda na EJA tem
              trabalho e família. Se você precisar faltar um dia, seu escudo protege
              automaticamente sua sequência de dias consecutivos sem perder o progresso.
            </p>
            <button
              type="button"
              onClick={actions.toggleShield}
              className="shrink-0 font-semibold text-sky-700 underline dark:text-sky-300"
            >
              Entendi
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
