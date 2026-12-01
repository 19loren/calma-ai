import { useState } from 'react';
import { avatarCatalog } from '../data/avatar.js';
import { useAppStore } from '../store/AppStore.jsx';
import Avatar from './Avatar.jsx';

function ModalFrame({ children, onClose, className = '' }) {
  return (
    <div
      role="presentation"
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
    >
      <div
        role="dialog"
        aria-modal="true"
        onClick={(event) => event.stopPropagation()}
        className={`max-h-[90vh] w-full overflow-y-auto rounded-3xl border border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-900 ${className}`}
      >
        {children}
      </div>
    </div>
  );
}

function SupportModal() {
  const { actions } = useAppStore();
  return (
    <ModalFrame onClose={() => actions.setModal('support', false)} className="max-w-md space-y-4">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-rose-100 text-xl text-rose-700 dark:bg-rose-950/70 dark:text-rose-300">
          🤍
        </div>
        <div>
          <span className="text-xs font-semibold uppercase tracking-wide text-rose-700 dark:text-rose-300">
            Acolhimento Imediato
          </span>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Você não precisa carregar tudo sozinho
          </h2>
        </div>
      </div>
      <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200 sm:text-base">
        Se o dia está pesado ou você está passando por um momento difícil, os exercícios
        podem esperar. Sua ofensiva de dias está pausada e protegida — nenhuma conquista
        será perdida.
      </p>
      <div className="space-y-2 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm dark:border-slate-700 dark:bg-slate-800/80">
        <p className="font-semibold text-slate-900 dark:text-white">
          Canais gratuitos e sigilosos de apoio humano:
        </p>
        <p className="text-slate-700 dark:text-slate-300">
          • <strong>CVV (Centro de Valorização da Vida):</strong> Ligue{' '}
          <strong>188</strong> (24 horas, gratuito) ou acesse{' '}
          <a
            href="https://cvv.org.br"
            target="_blank"
            rel="noreferrer"
            className="underline"
          >
            cvv.org.br
          </a>
          .
        </p>
        <p className="text-slate-700 dark:text-slate-300">
          • <strong>Apoio na Escola / EJA:</strong> Converse com a coordenação pedagógica
          ou orientador da sua turma.
        </p>
      </div>
      <div className="flex items-center gap-4 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-4 dark:border-indigo-800 dark:bg-indigo-950/40">
        <div className="breathe-circle flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-indigo-200 dark:bg-indigo-800">
          <div className="h-7 w-7 rounded-full bg-teal-600/40" />
        </div>
        <div className="text-xs text-indigo-950 dark:text-indigo-200 sm:text-sm">
          <strong className="block">Respire devagar por 10 segundos:</strong>
          <span>Puxe o ar contando até 4... segure 2... e solte bem devagar contando até 4.</span>
        </div>
      </div>
      <button
        type="button"
        onClick={() => actions.setModal('support', false)}
        className="w-full rounded-2xl bg-teal-600 py-3 text-sm font-semibold text-white transition hover:bg-teal-700"
      >
        Voltar para a folha quando me sentir pronto
      </button>
    </ModalFrame>
  );
}

function CustomExerciseModal() {
  const { actions } = useAppStore();
  const [title, setTitle] = useState('');
  const [statement, setStatement] = useState('');
  const [answer, setAnswer] = useState('');

  function saveExercise(event) {
    event.preventDefault();
    actions.addCustomExercise({ title: title.trim(), statement: statement.trim(), answer: answer.trim() });
    setTitle('');
    setStatement('');
    setAnswer('');
  }

  return (
    <ModalFrame
      onClose={() => actions.setModal('customExercise', false)}
      className="max-w-lg space-y-4"
    >
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Digitar um exercício meu
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Escreva ou cole uma questão da aula, apostila ou boleto
          </p>
        </div>
        <button
          type="button"
          onClick={() => actions.setModal('customExercise', false)}
          className="rounded-xl bg-slate-100 p-2 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
          aria-label="Fechar"
        >
          ✕
        </button>
      </div>

      <form onSubmit={saveExercise} className="space-y-3.5">
        <label className="block">
          <span className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Título curto do exercício
          </span>
          <input
            type="text"
            required
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Ex.: Desconto na fatura ou exercício do caderno"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-800"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Enunciado completo do problema
          </span>
          <textarea
            rows="3"
            required
            value={statement}
            onChange={(event) => setStatement(event.target.value)}
            placeholder="Ex.: Preciso dividir uma conta de R$ 240,00 em 3 parcelas iguais..."
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-800"
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Resposta final esperada (opcional — para conferência automática)
          </span>
          <input
            type="text"
            value={answer}
            onChange={(event) => setAnswer(event.target.value)}
            placeholder="Ex.: 70"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-800"
          />
        </label>
        {!answer.trim() && (
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Sem resposta esperada, o tutor não poderá validar automaticamente a conclusão.
          </p>
        )}
        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={() => actions.setModal('customExercise', false)}
            className="rounded-xl px-4 py-2.5 text-sm text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            Cancelar
          </button>
          <button
            type="submit"
            className="rounded-xl bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-700"
          >
            Colocar na minha folha
          </button>
        </div>
      </form>
    </ModalFrame>
  );
}

function AvatarModal() {
  const { state, actions } = useAppStore();
  const categories = Object.entries(avatarCatalog);
  const activeCategory = avatarCatalog[state.avatarTab];

  return (
    <ModalFrame
      onClose={() => actions.setModal('avatar', false)}
      className="max-w-2xl overflow-hidden !p-0"
    >
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Personalizar Avatar & Estilo
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Troque itens usando as moedas das suas tentativas validadas
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-sm font-semibold text-amber-900 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200">
            {state.coins} moedas 🪙
          </span>
          <button
            type="button"
            onClick={() => actions.setModal('avatar', false)}
            className="rounded-xl bg-slate-100 p-2 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
            aria-label="Fechar"
          >
            ✕
          </button>
        </div>
      </div>

      <div className="grid max-h-[calc(90vh-6rem)] grid-cols-1 items-start gap-6 overflow-y-auto p-6 md:grid-cols-12">
        <div className="flex flex-col items-center space-y-3 md:col-span-5">
          <Avatar
            avatar={state.avatar}
            className="h-44 w-44 overflow-hidden rounded-3xl border-2 border-teal-600/60 shadow-md"
          />
          <p className="text-center text-xs text-slate-500 dark:text-slate-400">
            Carlos Silva • Ofensiva de{' '}
            {state.todayCompleted ? state.consecutiveDays : state.consecutiveDays + 1} dias seguidos
          </p>
        </div>
        <div className="space-y-4 md:col-span-7">
          <div className="flex flex-wrap gap-1.5">
            {categories.map(([key, category]) => (
              <button
                type="button"
                key={key}
                onClick={() => actions.setAvatarTab(key)}
                className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  state.avatarTab === key
                    ? 'bg-teal-600 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {category.label}
              </button>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            {activeCategory.itens.map((item) => {
              const unlocked = state.unlockedItems.includes(item.id);
              const equipped = state.avatar[state.avatarTab] === item.val;
              return (
                <button
                  type="button"
                  key={item.id}
                  onClick={() => actions.selectAvatarItem(state.avatarTab, item.id)}
                  className={`flex flex-col justify-between rounded-2xl p-3 text-left transition ${
                    equipped
                      ? 'border-2 border-teal-600 bg-teal-50 dark:bg-teal-950/60'
                      : 'border border-slate-200 bg-slate-50 hover:border-teal-500 dark:border-slate-700 dark:bg-slate-800/80'
                  }`}
                >
                  <span className="mb-2 text-sm font-semibold text-slate-900 dark:text-white">
                    {item.nome}
                  </span>
                  {equipped ? (
                    <span className="text-xs font-semibold text-teal-700 dark:text-teal-300">
                      Em uso ✓
                    </span>
                  ) : unlocked ? (
                    <span className="text-xs text-slate-500">Disponível</span>
                  ) : (
                    <span className="self-start rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-900 dark:bg-amber-950 dark:text-amber-200">
                      {item.preco} moedas 🪙
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </ModalFrame>
  );
}

export default function Modals() {
  const { state } = useAppStore();
  return (
    <>
      {state.modals.support && <SupportModal />}
      {state.modals.customExercise && <CustomExerciseModal />}
      {state.modals.avatar && <AvatarModal />}
    </>
  );
}
