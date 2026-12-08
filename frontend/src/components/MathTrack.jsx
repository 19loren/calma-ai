import { useEffect, useState } from 'react';
import { useAppStore } from '../store/AppStore.jsx';
import { getMathTrack, submitMathLesson } from '../services/api.js';

const cardClass =
  'rounded-3xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:p-6';

export default function MathTrack() {
  const { state } = useAppStore();
  const [lessons, setLessons] = useState([]);
  const [selectedLessonId, setSelectedLessonId] = useState('');
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    setLessons([]);
    setSelectedLessonId('');
    setAnswers({});
    setResult(null);
    getMathTrack(state.studentId)
      .then((track) => {
        if (active) setLessons(track);
      })
      .catch((requestError) => {
        if (active) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : 'Não foi possível carregar as aulas de Matemática.',
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [state.studentId]);

  const selectedLesson =
    lessons.find(
      (lesson) =>
        lesson.aula_id === selectedLessonId && lesson.status !== 'bloqueada',
    ) ??
    lessons.find((lesson) => lesson.status !== 'bloqueada') ??
    lessons[0];
  const allAnswered =
    selectedLesson?.exercicios?.length > 0 &&
    selectedLesson.exercicios.every((exercise) =>
      Number.isInteger(answers[exercise.exercicio_id]),
    );

  function chooseLesson(lesson) {
    if (lesson.status === 'bloqueada') return;
    setSelectedLessonId(lesson.aula_id);
    setAnswers({});
    setResult(null);
  }

  async function submitAnswers(event) {
    event.preventDefault();
    if (!selectedLesson || !allAnswered || submitting) return;

    const submittedLessonId = selectedLesson.aula_id;
    const submittedAnswers = selectedLesson.exercicios.map(
      (exercise) => answers[exercise.exercicio_id],
    );
    setSubmitting(true);
    setError('');
    setResult(null);
    try {
      const submission = await submitMathLesson({
        studentId: state.studentId,
        lessonId: submittedLessonId,
        answers: submittedAnswers,
      });
      setResult({ lessonId: submittedLessonId, submission });
      const updatedTrack = await getMathTrack(state.studentId);
      setLessons(updatedTrack);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Não foi possível enviar as respostas.',
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-6xl flex-1 space-y-5 px-4 py-6 sm:px-6">
      <header className={cardClass}>
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-300">
          Trilha conectada à API
        </p>
        <h1 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
          Matemática no cotidiano
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          Estude cada explicação, marque uma alternativa por questão e envie a aula
          para registrar seu progresso.
        </p>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200"
        >
          {error}
        </div>
      )}

      {loading ? (
        <p className={`${cardClass} text-sm text-slate-600 dark:text-slate-300`}>
          Carregando as aulas…
        </p>
      ) : lessons.length === 0 && !error ? (
        <p className={`${cardClass} text-sm text-slate-600 dark:text-slate-300`}>
          Ainda não há aulas de Matemática disponíveis na API.
        </p>
      ) : lessons.length === 0 ? null : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(240px,0.7fr)_minmax(0,1.3fr)]">
          <nav aria-label="Aulas da trilha de Matemática" className={`${cardClass} space-y-3`}>
            <h2 className="font-semibold text-slate-900 dark:text-white">Aulas</h2>
            {lessons.map((lesson) => {
              const isSelected = selectedLesson?.aula_id === lesson.aula_id;
              return (
                <button
                  type="button"
                  key={lesson.aula_id}
                  onClick={() => chooseLesson(lesson)}
                  disabled={lesson.status === 'bloqueada'}
                  aria-current={isSelected ? 'step' : undefined}
                  className={`w-full rounded-2xl border p-3 text-left transition ${
                    isSelected
                      ? 'border-teal-600 bg-teal-50 dark:border-teal-500 dark:bg-teal-950/40'
                      : 'border-slate-200 bg-slate-50 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800/60 dark:hover:bg-slate-800'
                  } disabled:cursor-not-allowed disabled:opacity-55`}
                >
                  <span className="block text-xs font-semibold text-slate-500 dark:text-slate-400">
                    {lesson.modulo_titulo} • {statusLabel(lesson.status)}
                  </span>
                  <span className="mt-1 block text-sm font-semibold text-slate-900 dark:text-white">
                    {lesson.titulo}
                  </span>
                </button>
              );
            })}
          </nav>

          {selectedLesson && (
            <section className={`${cardClass} space-y-5`}>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-300">
                  Aula {selectedLesson.aula_ordem} • {selectedLesson.modulo_titulo}
                </p>
                <h2 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
                  {selectedLesson.titulo}
                </h2>
                <p className="mt-3 leading-relaxed text-slate-700 dark:text-slate-200">
                  {selectedLesson.explicacao_base}
                </p>
              </div>

              <form onSubmit={submitAnswers} className="space-y-5">
                {selectedLesson.exercicios.map((exercise, index) => {
                  const detail =
                    result?.lessonId === selectedLesson.aula_id
                      ? result.submission.detalhes[index]
                      : null;
                  return (
                    <fieldset
                      key={exercise.exercicio_id}
                      className="space-y-3 rounded-2xl border border-slate-200 p-4 dark:border-slate-700"
                    >
                      <legend className="px-1 text-sm font-semibold leading-relaxed text-slate-900 dark:text-white">
                        {index + 1}. {exercise.enunciado}
                      </legend>
                      <div className="space-y-2">
                        {exercise.alternativas.map((alternative, optionIndex) => (
                          <label
                            key={alternative}
                            className="flex cursor-pointer items-start gap-3 rounded-xl bg-slate-50 p-3 text-sm text-slate-800 dark:bg-slate-800/70 dark:text-slate-100"
                          >
                            <input
                              type="radio"
                              name={exercise.exercicio_id}
                              value={optionIndex}
                              checked={answers[exercise.exercicio_id] === optionIndex}
                              disabled={submitting || Boolean(detail)}
                              onChange={() =>
                                setAnswers((previous) => ({
                                  ...previous,
                                  [exercise.exercicio_id]: optionIndex,
                                }))
                              }
                              className="mt-0.5 accent-teal-600"
                            />
                            <span>{alternative}</span>
                          </label>
                        ))}
                      </div>
                      {detail && (
                        <p
                          className={`text-sm ${
                            detail.acertou
                              ? 'text-emerald-700 dark:text-emerald-300'
                              : 'text-amber-800 dark:text-amber-200'
                          }`}
                        >
                          {detail.acertou
                            ? 'Resposta correta!'
                            : `A alternativa correta era: ${exercise.alternativas[detail.correta_index]}. ${detail.dica}`}
                        </p>
                      )}
                    </fieldset>
                  );
                })}

                {result?.lessonId === selectedLesson.aula_id && (
                  <div
                    role="status"
                    className={`rounded-2xl p-4 text-sm ${
                      result.submission.aprovado
                        ? 'bg-emerald-50 text-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200'
                        : 'bg-amber-50 text-amber-900 dark:bg-amber-950/40 dark:text-amber-200'
                    }`}
                  >
                    {result.submission.acertos} de {result.submission.total} corretas.{' '}
                    {result.submission.aprovado
                      ? 'Aula aprovada! Seu progresso foi salvo.'
                      : 'Revise a explicação e tente novamente para avançar.'}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={!allAnswered || submitting || Boolean(result)}
                  className="w-full rounded-2xl bg-teal-600 px-5 py-3 font-semibold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-55 sm:w-auto"
                >
                  {submitting ? 'Enviando respostas…' : 'Enviar respostas da aula'}
                </button>
              </form>
            </section>
          )}
        </div>
      )}
    </main>
  );
}

function statusLabel(status) {
  return {
    disponivel: 'Disponível',
    concluida: 'Concluída',
    bloqueada: 'Bloqueada',
  }[status] ?? status;
}
