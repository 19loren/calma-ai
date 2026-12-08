import { completedMilestone } from '../data/subjects.js';
import { useAppStore } from '../store/AppStore.jsx';

const subjectCards = [
  {
    id: 'matematica',
    name: 'Matemática',
    eyebrow: 'Raciocínio para a vida',
    icon: '∑',
    accent: 'teal',
  },
  {
    id: 'portugues',
    name: 'Português',
    eyebrow: 'Ler, escrever e se expressar',
    icon: 'Aa',
    accent: 'violet',
  },
];

function SubjectIcon({ symbol, accent }) {
  const colors = {
    teal: 'bg-teal-100 text-teal-700 ring-teal-200 dark:bg-teal-900/60 dark:text-teal-200 dark:ring-teal-800',
    violet:
      'bg-violet-100 text-violet-700 ring-violet-200 dark:bg-violet-900/50 dark:text-violet-200 dark:ring-violet-800',
    slate:
      'bg-slate-100 text-slate-500 ring-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:ring-slate-700',
  };

  return (
    <span
      aria-label={symbol === '∑' ? 'Símbolo de somatória' : undefined}
      className={`flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-2xl font-bold ring-1 ${colors[accent]}`}
    >
      {symbol}
    </span>
  );
}

function ProgressBar({ progress, accent = 'teal' }) {
  const colors = {
    teal: 'bg-teal-600 dark:bg-teal-500',
    violet: 'bg-violet-500 dark:bg-violet-400',
    slate: 'bg-slate-400 dark:bg-slate-500',
  };

  return (
    <div
      className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800"
      role="progressbar"
      aria-label="Progresso da matéria"
      aria-valuenow={progress}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={`h-full rounded-full transition-all duration-700 ${colors[accent]}`}
        style={{ width: `${progress}%` }}
      />
    </div>
  );
}

function SubjectCard({ subjectId, subject, eyebrow, icon, accent }) {
  const { actions } = useAppStore();

  return (
    <article className="group flex min-h-[310px] flex-col overflow-hidden rounded-[1.75rem] border border-slate-200/80 bg-white p-5 shadow-[0_8px_24px_rgba(15,23,42,0.045)] transition duration-200 hover:-translate-y-1 hover:shadow-[0_18px_40px_rgba(15,23,42,0.09)] dark:border-slate-800 dark:bg-slate-900 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <SubjectIcon symbol={icon} accent={accent} />
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          Disponível
        </span>
      </div>

      <div className="mt-5">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
          {eyebrow}
        </p>
        <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">{subject.name}</h3>
        <p className="mt-2 min-h-10 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          {subject.description}
        </p>
      </div>

      <div className="mt-5 space-y-3">
        <div className="flex items-center justify-between gap-3">
          <span className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Unidade {subject.currentUnit} de {subject.totalUnits}
          </span>
          <span className="text-sm font-bold text-teal-700 dark:text-teal-300">
            {subject.progress}%
          </span>
        </div>
        <ProgressBar progress={subject.progress} accent={accent} />
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Agora:{' '}
          <span className="font-semibold text-slate-800 dark:text-slate-100">
            {subject.unitTitle}
          </span>
        </p>
      </div>

      <button
        type="button"
        onClick={() => actions.openSubject(subjectId)}
        className="mt-auto flex w-full items-center justify-center gap-2 rounded-2xl bg-teal-700 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-teal-800 focus:outline-none focus:ring-4 focus:ring-teal-200 dark:bg-teal-600 dark:hover:bg-teal-500 dark:focus:ring-teal-900"
      >
        Continuar estudando
        <svg className="h-4 w-4 transition group-hover:translate-x-0.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M3 10a.75.75 0 01.75-.75h10.69l-3.22-3.22a.75.75 0 111.06-1.06l4.5 4.5a.75.75 0 010 1.06l-4.5 4.5a.75.75 0 11-1.06-1.06l3.22-3.22H3.75A.75.75 0 013 10z"
            clipRule="evenodd"
          />
        </svg>
      </button>
    </article>
  );
}

function LockedSubjectCard({ subject }) {
  return (
    <article className="flex min-h-[310px] flex-col rounded-[1.75rem] border border-slate-200 bg-slate-50/90 p-5 dark:border-slate-800 dark:bg-slate-900/55 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <SubjectIcon symbol="✳" accent="slate" />
        <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-500 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400">
          <svg className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path
              fillRule="evenodd"
              d="M5.5 8V6a4.5 4.5 0 019 0v2h.25A2.25 2.25 0 0117 10.25v5.5A2.25 2.25 0 0114.75 18h-9.5A2.25 2.25 0 013 15.75v-5.5A2.25 2.25 0 015.25 8h.25zm1.5 0h6V6a3 3 0 00-6 0v2z"
              clipRule="evenodd"
            />
          </svg>
          Em breve
        </span>
      </div>
      <div className="mt-5">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-400 dark:text-slate-500">
          Mais possibilidades
        </p>
        <h3 className="mt-1 text-2xl font-bold text-slate-600 dark:text-slate-300">
          {subject.name}
        </h3>
        <p className="mt-2 text-sm leading-relaxed text-slate-500 dark:text-slate-400">
          {subject.description}
        </p>
      </div>
      <div className="mt-auto rounded-2xl border border-slate-200 bg-white/80 p-4 text-sm leading-relaxed text-slate-600 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-300">
        <span className="mb-1 block font-semibold text-slate-700 dark:text-slate-200">
          Como desbloquear
        </span>
        {subject.description}
      </div>
    </article>
  );
}

function WelcomeHero() {
  const { state } = useAppStore();
  const remaining = Math.max(0, state.dailyGoal - state.validAttemptsToday);
  const dailyProgress = Math.min(100, (state.validAttemptsToday / state.dailyGoal) * 100);

  return (
    <section className="relative isolate overflow-hidden rounded-[2rem] border border-teal-100 bg-gradient-to-br from-[#E9F8F3] via-[#F2FAF7] to-[#F5F7FF] px-6 py-7 shadow-[0_12px_36px_rgba(13,148,136,0.07)] dark:border-teal-900/70 dark:from-slate-900 dark:via-slate-900 dark:to-slate-900 sm:px-9 sm:py-9 lg:px-11">
      <div
        aria-hidden="true"
        className="absolute -right-20 -top-32 -z-10 h-80 w-80 rounded-full bg-teal-200/40 blur-3xl dark:bg-teal-800/15"
      />
      <div
        aria-hidden="true"
        className="absolute -bottom-28 right-1/4 -z-10 h-56 w-56 rounded-full bg-amber-100/70 blur-3xl dark:bg-amber-700/10"
      />
      <div className="grid items-center gap-8 lg:grid-cols-[1fr_260px]">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/75 px-3 py-1.5 text-xs font-semibold text-teal-800 shadow-sm dark:border-slate-700 dark:bg-slate-800/80 dark:text-teal-200">
            <span aria-hidden="true">☀️</span>
            Um passo de cada vez, no seu ritmo
          </span>
          <p className="mt-5 text-lg font-medium text-slate-600 dark:text-slate-300">
            Olá, {state.studentId}! Que bom ter você de volta.
          </p>
          <h1 className="mt-2 max-w-2xl text-3xl font-bold leading-tight tracking-tight text-slate-900 dark:text-white sm:text-4xl lg:text-[2.65rem]">
            O que vamos estudar hoje?
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-600 dark:text-slate-300 sm:text-base">
            Escolha uma matéria para continuar sua jornada. Cada conquista, por menor
            que pareça, já é um avanço.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-2 rounded-xl border border-amber-200/80 bg-white/80 px-3.5 py-2 text-sm font-semibold text-amber-900 dark:border-amber-800 dark:bg-slate-800/80 dark:text-amber-200">
              <span aria-hidden="true">🪙</span>
              {state.coins} moedas conquistadas
            </span>
            <span className="inline-flex items-center gap-2 rounded-xl border border-emerald-200/80 bg-white/80 px-3.5 py-2 text-sm font-semibold text-emerald-900 dark:border-emerald-800 dark:bg-slate-800/80 dark:text-emerald-200">
              <span aria-hidden="true">🔥</span>
              {state.consecutiveDays} dias de dedicação
            </span>
          </div>
        </div>

        <div className="rounded-3xl border border-white/90 bg-white/75 p-5 shadow-[0_12px_32px_rgba(15,23,42,0.06)] backdrop-blur dark:border-slate-700 dark:bg-slate-800/75">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              Sua meta de hoje
            </span>
            <span className="text-xs font-bold text-teal-700 dark:text-teal-300">
              {state.todayCompleted ? 'Concluída!' : `${state.validAttemptsToday}/${state.dailyGoal}`}
            </span>
          </div>
          <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
            <div
              className="h-full rounded-full bg-gradient-to-r from-teal-500 to-emerald-500 transition-all"
              style={{ width: `${dailyProgress}%` }}
            />
          </div>
          <p className="mt-3 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
            {state.todayCompleted
              ? 'Você já fez o suficiente por hoje. Parabéns por cuidar da sua jornada!'
              : `Mais ${remaining} ${remaining === 1 ? 'passo' : 'passos'} para completar sua meta e ganhar +10 moedas.`}
          </p>
          <div className="mt-5 flex items-center gap-3 border-t border-slate-100 pt-4 dark:border-slate-700">
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-amber-50 text-lg dark:bg-amber-950/60">
              🛡️
            </span>
            <div>
              <p className="text-xs font-semibold text-slate-800 dark:text-slate-100">
                Sua sequência está protegida
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {state.availableShields} escudo de folga disponível
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default function HomePage() {
  const { state } = useAppStore();

  return (
    <main className="mx-auto w-full max-w-6xl flex-1 space-y-8 px-4 py-7 sm:px-6 sm:py-9">
      <WelcomeHero />

      <section>
        <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-teal-700 dark:text-teal-300">
              Sua jornada de aprendizagem
            </p>
            <h2 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
              Escolha uma matéria
            </h2>
          </div>
          <span className="rounded-full bg-white px-3 py-1.5 text-xs font-medium text-slate-500 shadow-sm dark:bg-slate-900 dark:text-slate-400">
            Conteúdos pensados para a vida real
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {subjectCards.map((card) => (
            <SubjectCard
              key={card.id}
              subjectId={card.id}
              subject={state.subjectProgress[card.id]}
              eyebrow={card.eyebrow}
              icon={card.icon}
              accent={card.accent}
            />
          ))}
          <LockedSubjectCard subject={state.subjectProgress.ciencias} />
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-[1fr_1.2fr]">
        <article className="flex items-center gap-4 rounded-3xl border border-emerald-200/80 bg-gradient-to-r from-emerald-50 to-white p-5 dark:border-emerald-900/80 dark:from-emerald-950/40 dark:to-slate-900 sm:p-6">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-100 text-2xl dark:bg-emerald-900/70">
            ✓
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-bold text-slate-900 dark:text-white">
                {completedMilestone.title}
              </h3>
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-900/70 dark:text-emerald-200">
                ETAPA CONCLUÍDA
              </span>
            </div>
            <p className="mt-1 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
              {completedMilestone.description}
            </p>
          </div>
        </article>

        <article className="flex items-center justify-between gap-4 rounded-3xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 sm:p-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Lembrete gentil
            </p>
            <p className="mt-1 max-w-lg text-sm leading-relaxed text-slate-700 dark:text-slate-200">
              Você não precisa aprender tudo de uma vez. Um pouquinho de cada vez também
              leva longe.
            </p>
          </div>
          <span className="hidden h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-teal-50 text-2xl dark:bg-teal-950/60 sm:flex">
            🌱
          </span>
        </article>
      </section>
    </main>
  );
}
