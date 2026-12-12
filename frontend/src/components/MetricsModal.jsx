import { useCallback, useEffect, useState } from 'react';
import { getMetrics } from '../services/api.js';
import { useAppStore } from '../store/AppStore.jsx';
import { ModalFrame } from './ModalFrame.jsx';

const REFRESH_MS = 10000;
const ORIGIN_LABELS = {
  equipe: 'Equipe de agentes (LLM)',
  reflexo: 'Agente reflexivo',
  basico: 'Modo básico (sem LLM)',
  falha: 'Falha',
};

const integer = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 1 });

function formatMs(value) {
  if (value === null || value === undefined) return '—';
  return value >= 1000 ? `${decimal.format(value / 1000)} s` : `${integer.format(value)} ms`;
}

function formatUsd(value) {
  if (value === null || value === undefined) return '—';
  const digits = value !== 0 && Math.abs(value) < 0.01 ? 6 : 2;
  return `US$ ${value.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: digits })}`;
}

function StatTile({ label, value, detail }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800/60">
      <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{value}</p>
      {detail && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{detail}</p>}
    </div>
  );
}

function DailyTurnsChart({ days }) {
  const [active, setActive] = useState(null);
  const [showTable, setShowTable] = useState(false);
  const max = Math.max(1, ...days.map((day) => day.turnos));
  const peakIndex = days.reduce((best, day, index) => (day.turnos > days[best].turnos ? index : best), 0);
  const shortDay = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;

  return (
    <section aria-labelledby="metrics-daily-title" className="rounded-2xl border border-slate-200 p-4 dark:border-slate-700">
      <div className="flex items-center justify-between gap-2">
        <h3 id="metrics-daily-title" className="text-sm font-semibold text-slate-900 dark:text-white">
          Turnos por dia
        </h3>
        <button
          type="button"
          onClick={() => setShowTable((value) => !value)}
          className="text-xs font-semibold text-teal-700 underline dark:text-teal-300"
        >
          {showTable ? 'Ver gráfico' : 'Ver como tabela'}
        </button>
      </div>
      {days.length === 0 ? (
        <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">Ainda não há turnos registrados.</p>
      ) : showTable ? (
        <table className="mt-3 w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500 dark:text-slate-400">
              <th className="py-1 font-medium">Dia</th>
              <th className="py-1 text-right font-medium">Turnos</th>
            </tr>
          </thead>
          <tbody>
            {days.map((day) => (
              <tr key={day.dia} className="border-t border-slate-100 dark:border-slate-800">
                <td className="py-1 text-slate-700 dark:text-slate-200">{shortDay(day.dia)}</td>
                <td className="py-1 text-right tabular-nums text-slate-900 dark:text-white">{integer.format(day.turnos)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="relative mt-3">
          <div className="flex h-36 items-end gap-0.5 border-b border-slate-200 dark:border-slate-700" role="list">
            {days.map((day, index) => (
              <div
                key={day.dia}
                role="listitem"
                tabIndex={0}
                aria-label={`${shortDay(day.dia)}: ${day.turnos} turnos`}
                onPointerEnter={() => setActive(index)}
                onPointerLeave={() => setActive(null)}
                onFocus={() => setActive(index)}
                onBlur={() => setActive(null)}
                className="relative flex h-full flex-1 cursor-default flex-col items-center justify-end outline-none focus-visible:bg-slate-100 dark:focus-visible:bg-slate-800"
              >
                {index === peakIndex && (
                  <span className="mb-1 text-xs font-semibold tabular-nums text-slate-700 dark:text-slate-200">
                    {integer.format(day.turnos)}
                  </span>
                )}
                <div
                  className="w-full max-w-[24px] rounded-t bg-teal-600"
                  style={{ height: `${Math.max((day.turnos / max) * 100, day.turnos > 0 ? 2 : 0)}%` }}
                />
              </div>
            ))}
          </div>
          <div className="mt-1 flex gap-0.5 text-[10px] text-slate-500 dark:text-slate-400">
            {days.map((day, index) => (
              <span key={day.dia} className="flex-1 text-center">
                {index === 0 || index === days.length - 1 || index === peakIndex ? shortDay(day.dia) : ''}
              </span>
            ))}
          </div>
          {active !== null && (
            <div
              role="tooltip"
              className="pointer-events-none absolute top-0 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs shadow dark:border-slate-700 dark:bg-slate-900"
              style={{ left: `${((active + 0.5) / days.length) * 100}%`, transform: 'translateX(-50%)' }}
            >
              <strong className="tabular-nums text-slate-900 dark:text-white">{integer.format(days[active].turnos)}</strong>{' '}
              <span className="text-slate-500 dark:text-slate-400">turnos em {shortDay(days[active].dia)}</span>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function SimpleTable({ title, columns, rows, empty }) {
  return (
    <section className="rounded-2xl border border-slate-200 p-4 dark:border-slate-700">
      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
      {rows.length === 0 ? (
        <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">{empty}</p>
      ) : (
        <div className="mt-2 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-slate-500 dark:text-slate-400">
                {columns.map((column) => (
                  <th key={column.key} className={`py-1 font-medium ${column.numeric ? 'text-right' : 'text-left'}`}>
                    {column.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key} className="border-t border-slate-100 dark:border-slate-800">
                  {columns.map((column) => (
                    <td
                      key={column.key}
                      className={`py-1 ${column.numeric ? 'text-right tabular-nums text-slate-900 dark:text-white' : 'text-slate-700 dark:text-slate-200'}`}
                    >
                      {row[column.key]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default function MetricsModal() {
  const { actions } = useAppStore();
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      setMetrics(await getMetrics());
      setError('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível carregar as métricas.');
    }
  }, []);

  useEffect(() => {
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, [load]);

  const close = () => actions.setModal('metrics', false);
  const usage = metrics?.uso;
  const turnLatency = metrics?.latencia?.turno;
  const llmLatency = metrics?.latencia?.llm;
  const tokens = metrics?.tokens;
  const cost = metrics?.custo;

  return (
    <ModalFrame onClose={close} className="max-w-4xl space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wide text-teal-700 dark:text-teal-300">
            Operação
          </span>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">Métricas do Calma.AI</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Atualiza a cada {REFRESH_MS / 1000} s. Estudantes são contados por pseudônimo; nenhum texto é guardado.
          </p>
        </div>
        <button
          type="button"
          onClick={close}
          className="rounded-xl bg-slate-100 px-3 py-1.5 text-sm font-semibold text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          Fechar
        </button>
      </div>

      {error && (
        <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </p>
      )}

      {!metrics && !error && <p className="text-sm text-slate-500">Carregando métricas…</p>}

      {metrics && (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="metrics-tiles">
            <StatTile
              label="Turnos atendidos"
              value={integer.format(usage.turnos)}
              detail={`Taxa de falha ${percent.format(usage.taxa_falha)}`}
            />
            <StatTile label="Estudantes únicos" value={integer.format(usage.estudantes_unicos)} />
            <StatTile
              label="Latência do turno (p50)"
              value={formatMs(turnLatency.p50_ms)}
              detail={`p95 ${formatMs(turnLatency.p95_ms)} · p99 ${formatMs(turnLatency.p99_ms)}`}
            />
            <StatTile
              label="Latência do LLM (p95)"
              value={formatMs(llmLatency.p95_ms)}
              detail={`média ${formatMs(llmLatency.media_ms)}`}
            />
            <StatTile
              label="Tokens consumidos"
              value={integer.format(tokens.total)}
              detail={`entrada ${integer.format(tokens.prompt)} · saída ${integer.format(tokens.completion)}`}
            />
            <StatTile
              label="Tokens por turno com LLM"
              value={tokens.media_por_turno_llm === null ? '—' : integer.format(tokens.media_por_turno_llm)}
              detail={`${integer.format(tokens.requisicoes_llm)} chamadas ao modelo`}
            />
            <StatTile
              label="Custo estimado"
              value={formatUsd(cost.total)}
              detail={cost.precos_configurados ? 'preços por 1M tokens configurados' : 'configure os preços no .env'}
            />
            <StatTile label="Custo por turno com LLM" value={formatUsd(cost.medio_por_turno_llm)} />
          </div>

          <DailyTurnsChart days={usage.por_dia} />

          <div className="grid gap-3 md:grid-cols-2">
            <SimpleTable
              title="Turnos por origem da resposta"
              empty="Nenhum turno ainda."
              columns={[
                { key: 'origem', label: 'Origem' },
                { key: 'turnos', label: 'Turnos', numeric: true },
              ]}
              rows={Object.entries(usage.por_origem)
                .sort((a, b) => b[1] - a[1])
                .map(([origin, total]) => ({
                  key: origin,
                  origem: ORIGIN_LABELS[origin] ?? origin,
                  turnos: integer.format(total),
                }))}
            />
            <SimpleTable
              title="Turnos por matéria"
              empty="Nenhum turno ainda."
              columns={[
                { key: 'materia', label: 'Matéria' },
                { key: 'turnos', label: 'Turnos', numeric: true },
              ]}
              rows={Object.entries(usage.por_materia)
                .sort((a, b) => b[1] - a[1])
                .map(([subject, total]) => ({ key: subject, materia: subject, turnos: integer.format(total) }))}
            />
          </div>

          <SimpleTable
            title={`Rotas HTTP (desde ${new Date(metrics.processo_ativo_desde).toLocaleString('pt-BR')})`}
            empty="Nenhuma requisição registrada."
            columns={[
              { key: 'rota', label: 'Rota' },
              { key: 'requisicoes', label: 'Requisições', numeric: true },
              { key: 'erros', label: 'Erros 5xx', numeric: true },
              { key: 'p50', label: 'p50', numeric: true },
              { key: 'p95', label: 'p95', numeric: true },
            ]}
            rows={metrics.http.rotas.map((route) => ({
              key: `${route.metodo} ${route.rota}`,
              rota: `${route.metodo} ${route.rota}`,
              requisicoes: integer.format(route.requisicoes),
              erros: integer.format(route.erros_5xx),
              p50: formatMs(route.p50_ms),
              p95: formatMs(route.p95_ms),
            }))}
          />
        </>
      )}
    </ModalFrame>
  );
}
