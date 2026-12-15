import { useState } from 'react';
import { getNearbyPlaces } from '../services/api.js';
import { useAppStore } from '../store/AppStore.jsx';
import { ModalFrame } from './ModalFrame.jsx';

const CATEGORIES = [
  { value: 'todas', label: 'Tudo' },
  { value: 'biblioteca', label: 'Bibliotecas' },
  { value: 'curso_gratuito', label: 'Escolas' },
  { value: 'sesc', label: 'Sesc' },
];

const REGION_KEY = 'calma-ai:regiao-locais';

function savedRegion() {
  try {
    return window.localStorage.getItem(REGION_KEY) || '';
  } catch {
    return '';
  }
}

export default function PlacesModal() {
  const { actions } = useAppStore();
  const [region, setRegion] = useState(savedRegion);
  const [category, setCategory] = useState('todas');
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const close = () => actions.setModal('places', false);

  async function search(event) {
    event.preventDefault();
    const cleanRegion = region.trim();
    if (cleanRegion.length < 2) return;
    setStatus('loading');
    setError('');
    try {
      const data = await getNearbyPlaces({ region: cleanRegion, category });
      setResult(data);
      setStatus('done');
      try {
        window.localStorage.setItem(REGION_KEY, cleanRegion);
      } catch {
        // Sem localStorage (modo privado): só não lembra a cidade.
      }
    } catch (err) {
      setResult(null);
      setError(err.message);
      setStatus('error');
    }
  }

  const total = result?.categorias.reduce((soma, grupo) => soma + grupo.locais.length, 0) ?? 0;

  return (
    <ModalFrame onClose={close} className="max-w-lg space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-teal-700 dark:text-teal-300">
            Perto de você
          </p>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">Onde estudar</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Bibliotecas, escolas e unidades do Sesc na sua cidade ou bairro.
          </p>
        </div>
        <button
          type="button"
          onClick={close}
          className="rounded-xl bg-slate-100 p-2 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
          aria-label="Fechar busca de locais"
        >
          ✕
        </button>
      </div>

      <form onSubmit={search} className="space-y-3">
        <label className="block">
          <span className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Cidade ou bairro
          </span>
          <input
            type="text"
            value={region}
            onChange={(event) => setRegion(event.target.value)}
            placeholder="Ex.: Campinas, SP ou Centro, Recife"
            minLength={2}
            maxLength={120}
            required
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-800"
          />
        </label>
        <div role="radiogroup" aria-label="Tipo de lugar" className="flex flex-wrap gap-1.5">
          {CATEGORIES.map((item) => (
            <button
              type="button"
              role="radio"
              aria-checked={category === item.value}
              key={item.value}
              onClick={() => setCategory(item.value)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                category === item.value
                  ? 'bg-teal-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
        <button
          type="submit"
          disabled={status === 'loading'}
          className="w-full rounded-2xl bg-teal-600 py-3 text-sm font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
        >
          {status === 'loading' ? 'Procurando…' : 'Procurar lugares'}
        </button>
      </form>

      {status === 'error' && (
        <p
          role="alert"
          className="rounded-2xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200"
        >
          {error}
        </p>
      )}

      {status === 'done' && result && (
        <div className="space-y-4" aria-live="polite">
          {total === 0 ? (
            <p className="rounded-2xl bg-slate-50 p-4 text-sm text-slate-700 dark:bg-slate-800/70 dark:text-slate-200">
              Não achei lugares desse tipo perto de {result.regiao}. Tente outra categoria ou
              uma cidade vizinha.
            </p>
          ) : (
            result.categorias
              .filter((grupo) => grupo.locais.length > 0)
              .map((grupo) => (
                <section key={grupo.categoria} className="space-y-2">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                    {grupo.rotulo}
                  </h3>
                  <ul className="space-y-2">
                    {grupo.locais.map((local) => (
                      <li
                        key={`${local.nome}-${local.endereco}`}
                        className="flex items-start justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/70"
                      >
                        <div className="min-w-0">
                          <p className="font-medium text-slate-900 dark:text-white">{local.nome}</p>
                          <p className="text-sm text-slate-600 dark:text-slate-300">
                            {local.endereco}
                          </p>
                        </div>
                        <a
                          href={local.mapa_url}
                          target="_blank"
                          rel="noreferrer"
                          className="shrink-0 rounded-xl border border-teal-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-700 hover:bg-teal-50 dark:border-teal-800 dark:bg-slate-900 dark:text-teal-300"
                        >
                          Ver no mapa
                        </a>
                      </li>
                    ))}
                  </ul>
                </section>
              ))
          )}
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {result.aviso} Fonte: {result.fonte}.
          </p>
        </div>
      )}
    </ModalFrame>
  );
}
