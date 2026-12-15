import { createContext, useContext, useEffect, useMemo, useReducer, useRef } from 'react';
import { avatarCatalog } from '../data/avatar.js';
import { exerciseBank } from '../data/exercises.js';
import { createFallbackExercises, escapeHtml, getExerciseKey } from '../data/exerciseHelpers.js';
import { portugueseActivities, subjectProgress } from '../data/subjects.js';
import {
  checkApiHealth,
  getStudentHistory,
  sendChatMessage,
} from '../services/api.js';

const AppStoreContext = createContext(null);

const initialAvatar = {
  pele: '#C68642',
  cabelo: 'curto_grisalho',
  oculos: 'leitura',
  acessorio: 'cafe',
  roupa: 'camisa_teal',
  fundo: 'biblioteca',
};

const initialUnlockedItems = [
  'pele_media',
  'pele_escura',
  'pele_clara',
  'cabelo_curto_grisalho',
  'cabelo_crespo',
  'cabelo_liso',
  'oculos_leitura',
  'oculos_nenhum',
  'acessorio_cafe',
  'acessorio_caderno',
  'roupa_camisa_teal',
  'roupa_jaqueta_azul',
  'fundo_biblioteca',
  'fundo_entardecer',
];

const topics = ['porcentagem', 'regra_de_tres', 'fracoes_medidas'];
const contexts = ['mercado', 'casa', 'trabalho'];

function getStudentId() {
  try {
    return window.localStorage.getItem('calma.studentId')?.trim() || 'aluno-demo';
  } catch {
    return 'aluno-demo';
  }
}

function createInitialState() {
  const exercises = JSON.parse(JSON.stringify(exerciseBank));
  topics.forEach((topic) => {
    contexts.forEach((context) => {
      const key = getExerciseKey(topic, context);
      if (!exercises[key]) {
        exercises[key] = createFallbackExercises(topic, context);
      }
    });
  });

  return {
    studentId: getStudentId(),
    apiStatus: 'checking',
    apiError: '',
    historyCount: 0,
    historyError: '',
    coins: 45,
    consecutiveDays: 3,
    validAttemptsToday: 2,
    dailyGoal: 3,
    todayCompleted: false,
    availableShields: 1,
    topic: 'porcentagem',
    context: 'mercado',
    page: 'home',
    activeSubject: 'matematica',
    subjectProgress: JSON.parse(JSON.stringify(subjectProgress)),
    completedPortugueseActivities: [],
    selectedPortugueseAnswer: '',
    portugueseAnswerSubmitted: false,
    portugueseWrittenAnswer: '',
    portugueseWritingFeedback: '',
    portugueseWritingSubmitted: false,
    activeExerciseId: 'porc_merc_1',
    previousAttempt: '',
    showPreviousAttempt: false,
    showVisualHint: false,
    avatarTab: 'fundo',
    avatar: initialAvatar,
    unlockedItems: initialUnlockedItems,
    exercises,
    answer: '',
    feedback: {
      diagnosis: 'Pronto para começar • Passo 1',
      rule: 'Fluxo: Diagnosticador → Tutor → Revisor',
      explanation:
        'Leia o enunciado acima com calma. Você não precisa resolver tudo de uma vez: pode escrever o primeiro pedaço da conta ou me contar como você pensaria para começar.',
      question:
        'Para achar 15% de R$ 28,00 sem complicação, que tal começar descobrindo quanto vale apenas 10% de R$ 28,00?',
      type: 'neutro',
    },
    modals: {
      support: false,
      customExercise: false,
      avatar: false,
      settings: false,
      rewards: false,
      metrics: false,
      places: false,
    },
    tutorMode: 'desconhecido',
    locationEnabled: false,
    shieldPopoverOpen: false,
    darkMode: false,
    toasts: [],
  };
}

function getExercises(state) {
  return state.exercises[getExerciseKey(state.topic, state.context)];
}

function getActiveExercise(state) {
  const exercises = getExercises(state);
  return exercises.find((exercise) => exercise.id === state.activeExerciseId) ?? exercises[0];
}

function createInitialFeedback(exercise) {
  if (exercise.status === 'concluido') {
    return {
      diagnosis: 'Exercício já concluído ✓',
      rule: 'Registro salvo em progresso.py',
      explanation: exercise.resumoConclusao,
      question:
        'Você pode avançar para o próximo exercício da lista à esquerda ou refazer este para praticar.',
      type: 'sucesso',
    };
  }

  return {
    diagnosis: 'Pronto para começar • Passo 1',
    rule: 'Fluxo: Diagnosticador → Tutor → Revisor',
    explanation:
      'Leia o enunciado acima com calma. Escreva no campo acima sua resposta ou o primeiro cálculo que você pensou.',
    question: exercise.perguntaInicial,
    type: 'neutro',
  };
}

function addToast(state, message, id) {
  return [...state.toasts, { id, message }];
}

function advanceDailyGoal(state) {
  if (state.todayCompleted) {
    return { ...state, toasts: state.toasts };
  }

  const validAttemptsToday = state.validAttemptsToday + 1;
  if (validAttemptsToday >= state.dailyGoal) {
    return {
      ...state,
      validAttemptsToday,
      todayCompleted: true,
      consecutiveDays: 4,
      coins: state.coins + 10,
      toasts: addToast(
        state,
        '+10 moedas 🪙 • 4º dia seguido concluído!',
        `goal-${state.validAttemptsToday}`,
      ),
    };
  }

  return { ...state, validAttemptsToday };
}

function setExerciseStatus(state, status) {
  const key = getExerciseKey(state.topic, state.context);
  const exercises = state.exercises[key].map((exercise) =>
    exercise.id === state.activeExerciseId ? { ...exercise, status } : exercise,
  );
  return { ...state, exercises: { ...state.exercises, [key]: exercises } };
}

function setFeedback(state, diagnosis, rule, explanation, question, type) {
  return {
    ...state,
    feedback: { diagnosis, rule, explanation, question, type },
  };
}

function setTutorResponse(state, response) {
  const labels = {
    reflexo: `Resposta reflexa${response.regra_reflexa ? ` • ${response.regra_reflexa}` : ''}`,
    equipe: 'Orientação do tutor',
    basico: 'Orientação básica (tutor sem IA generativa)',
    falha: 'Falha no atendimento',
  };
  const details = [
    response.topico && `Tópico: ${response.topico}`,
    response.proxima_acao && `Próxima ação: ${response.proxima_acao}`,
  ].filter(Boolean);
  return {
    ...state,
    apiStatus: 'online',
    apiError: '',
    feedback: {
      diagnosis: labels[response.origem] ?? 'Resposta do tutor',
      rule: details.join(' • ') || 'Resposta recebida pela API do Calma.AI',
      explanation: response.resposta,
      question: '',
      type: response.alerta ? 'alerta' : 'neutro',
    },
  };
}

function exercisePrompt(exercise, attempt) {
  const statement = exercise.enunciadoHTML
    .replace(/<[^>]*>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 800);
  const question = `Exercício: ${exercise.titulo}\nEnunciado: ${statement}\nTentativa: `;
  return `${question}${attempt.slice(0, Math.max(0, 1900 - question.length))}`;
}

function topicDescription(topic) {
  return {
    porcentagem: 'Matemática: porcentagem',
    regra_de_tres: 'Matemática: regra de três',
    fracoes_medidas: 'Matemática: frações e medidas',
  }[topic] ?? 'Matemática';
}

function contextDescription(context) {
  return {
    mercado: 'compras no mercado',
    casa: 'contas de casa',
    trabalho: 'salário e trabalho',
  }[context] ?? 'situações do dia a dia';
}

function completePortugueseActivity(state, activity, toastId) {
  const completed = state.completedPortugueseActivities.includes(activity.id);
  if (completed) return state;

  const completedUnits = state.subjectProgress.portugues.completedUnits + 1;
  return {
    ...state,
    completedPortugueseActivities: [...state.completedPortugueseActivities, activity.id],
    coins: state.coins + 5,
    subjectProgress: {
      ...state.subjectProgress,
      portugues: {
        ...state.subjectProgress.portugues,
        currentUnit: Math.min(
          state.subjectProgress.portugues.totalUnits,
          state.subjectProgress.portugues.currentUnit + 1,
        ),
        completedUnits,
        progress: Math.min(100, state.subjectProgress.portugues.progress + 20),
        unitTitle:
          portugueseActivities[state.completedPortugueseActivities.length + 1]?.title ??
          'Novas leituras e escrita',
      },
    },
    toasts: addToast(state, '+5 moedas pela sua dedicação! 🪙', toastId),
  };
}

function normalizeTextNumber(text) {
  return text.toLowerCase().replace(/r\$/g, '').replace(/\s+/g, ' ').trim();
}

function includesExpectedValue(values, text) {
  return values.some((value) => {
    const escaped = value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return new RegExp(`(^|[^0-9])${escaped}([^0-9]|$)`).test(text);
  });
}

function handleSubmit(state, action) {
  const text = action.text.trim();
  const exercise = getActiveExercise(state);
  const toastId = action.toastId;

  if (!text) {
    return setFeedback(
      state,
      'Campo vazio (Regra R2)',
      'Triagem local • reflexo.py',
      'Você ainda não escreveu nada no campo de resposta. Não tem problema se não souber a conta inteira — coloque apenas o primeiro número que você pensou.',
      exercise.primeiroMicropasso,
      'alerta',
    );
  }

  const lowerText = text.toLowerCase();
  if (/(desistir|não aguento|nao aguento|chorando|crise|pânico|panico|morrer|suicid)/.test(lowerText)) {
    return {
      ...state,
      modals: { ...state.modals, support: true },
    };
  }

  if (/(não sei|nao sei|não consigo|nao consigo|difícil|dificil|burro|travado|desisto)/.test(lowerText)) {
    const nextState = setExerciseStatus(state, 'em_andamento');
    return {
      ...setFeedback(
        nextState,
        'Acolhimento e primeiro micropasso (Regra R4)',
        'reflexo.py (R4) → Tutor Socrático',
        'Fique tranquilo, travar faz parte de aprender. Esqueça o problema inteiro por um instante e olhe apenas para a primeira parte bem pequena:',
        exercise.primeiroMicropasso,
        'neutro',
      ),
      previousAttempt: text,
      showPreviousAttempt: true,
    };
  }

  if (/(me dá a resposta|me da a resposta|qual a resposta|fala logo|só o resultado|so o resultado)/.test(lowerText)) {
    return {
      ...setFeedback(
        state,
        'Sem resposta pronta — vamos construir juntos (Regra R5)',
        'reflexo.py (R5) → Revisor Socrático',
        'Eu não entrego a resposta final porque o meu papel é ajudar você a conquistar essa segurança nas contas do dia a dia. Mas eu te ajudo no começo:',
        exercise.primeiroMicropasso,
        'alerta',
      ),
      previousAttempt: text,
      showPreviousAttempt: true,
    };
  }

  const normalizedText = normalizeTextNumber(text);
  const common = { previousAttempt: text, showPreviousAttempt: true };

  if (includesExpectedValue(exercise.finais, normalizedText)) {
    const wasIncomplete = exercise.status !== 'concluido';
    const nextState = wasIncomplete ? setExerciseStatus(state, 'concluido') : state;
    let updated = setFeedback(
      nextState,
      'Raciocínio completo e correto! ✓',
      'Validado pelo Diagnosticador & Revisor',
      `Excelente trabalho! Você chegou exatamente ao resultado esperado. ${exercise.resumoConclusao}`,
      'Quer avançar para o próximo exercício da folha ou revisar este cálculo?',
      'sucesso',
    );

    if (wasIncomplete) {
      updated = {
        ...updated,
        coins: updated.coins + 5,
        toasts: addToast(updated, '+5 moedas ganhas! Exercício concluído ✓', toastId),
      };
      updated = advanceDailyGoal(updated);
    }

    return { ...updated, ...common, answer: '' };
  }

  const partial = exercise.parciais.find((step) =>
    includesExpectedValue(step.valores, normalizedText),
  );

  if (partial) {
    let updated =
      exercise.status === 'nao_iniciado'
        ? setExerciseStatus(state, 'em_andamento')
        : state;
    updated = {
      ...updated,
      coins: updated.coins + 5,
      toasts: addToast(updated, '+5 moedas! Passo intermediário validado', toastId),
    };
    updated = advanceDailyGoal(updated);
    updated = setFeedback(
      updated,
      partial.diagnostico,
      'R6 → Diagnosticador → Tutor → Revisor',
      partial.explicacao,
      partial.proximaPergunta,
      'sucesso',
    );
    return { ...updated, ...common, answer: '' };
  }

  let updated =
    exercise.status === 'nao_iniciado'
      ? setExerciseStatus(state, 'em_andamento')
      : state;
  updated = advanceDailyGoal(updated);
  updated = setFeedback(
    updated,
    'Tentativa analisada • Vamos ajustar um detalhe',
    'R6 → Diagnosticador → Tutor → Revisor',
    `Vi que você tentou "${text}". Você está participando do raciocínio, mas esse valor ainda não fecha a conta. Em vez de fazer tudo de uma vez, vamos quebrar no primeiro passo.`,
    exercise.primeiroMicropasso,
    'alerta',
  );
  return { ...updated, ...common };
}

function handleStuck(state) {
  const exercise = getActiveExercise(state);
  const nextState =
    exercise.status === 'nao_iniciado'
      ? setExerciseStatus(state, 'em_andamento')
      : state;
  return setFeedback(
    nextState,
    'Acolhimento e primeiro micropasso (Regra R4)',
    'reflexo.py (R4) → Tutor Socrático',
    'Fique tranquilo, travar faz parte de aprender. Esqueça o problema inteiro por um instante e olhe apenas para a primeira parte bem pequena:',
    exercise.primeiroMicropasso,
    'neutro',
  );
}

function handleAnswerRequest(state) {
  const exercise = getActiveExercise(state);
  return setFeedback(
    state,
    'Sem resposta pronta — vamos construir juntos (Regra R5)',
    'reflexo.py (R5) → Revisor Socrático',
    'Eu não entrego a resposta final porque o meu papel é ajudar você a conquistar essa segurança nas contas do dia a dia. Mas eu te ajudo no começo:',
    exercise.primeiroMicropasso,
    'alerta',
  );
}

function reducer(state, action) {
  switch (action.type) {
    case 'CHANGE_CONTEXT': {
      const key = getExerciseKey(action.topic, action.context);
      const exercises = state.exercises[key];
      return {
        ...state,
        topic: action.topic,
        context: action.context,
        activeExerciseId: exercises[0].id,
        answer: '',
        previousAttempt: '',
        showPreviousAttempt: false,
        showVisualHint: false,
        feedback: createInitialFeedback(exercises[0]),
      };
    }
    case 'GO_HOME':
      return { ...state, page: 'home' };
    case 'OPEN_SUBJECT':
      return {
        ...state,
        page: action.subject === 'matematica' ? 'exercises' : 'subject',
        activeSubject: action.subject,
        selectedPortugueseAnswer: '',
        portugueseAnswerSubmitted: false,
        portugueseWrittenAnswer: '',
        portugueseWritingFeedback: '',
        portugueseWritingSubmitted: false,
      };
    case 'SELECT_EXERCISE': {
      const exercise = getExercises(state).find((item) => item.id === action.id);
      if (!exercise) return state;
      return {
        ...state,
        activeExerciseId: action.id,
        answer: '',
        previousAttempt: '',
        showPreviousAttempt: false,
        showVisualHint: false,
        feedback: createInitialFeedback(exercise),
      };
    }
    case 'SET_ANSWER':
      return { ...state, answer: action.value };
    case 'SET_STUDENT_ID':
      return { ...state, studentId: action.value };
    case 'API_STATUS':
      if (state.apiStatus === 'requesting' && action.value === 'online') return state;
      return {
        ...state,
        apiStatus: action.value,
        tutorMode: action.tutorMode ?? state.tutorMode,
        locationEnabled: action.locationEnabled ?? state.locationEnabled,
      };
    case 'API_HISTORY':
      return {
        ...state,
        historyCount: action.count,
        historyError: '',
      };
    case 'API_HISTORY_FAILURE':
      return { ...state, historyError: action.message };
    case 'API_REQUEST_STARTED':
      return { ...state, apiStatus: 'requesting', apiError: '' };
    case 'API_RESPONSE':
      return setTutorResponse(state, action.response);
    case 'API_FAILURE':
      return {
        ...setFeedback(
          state,
          'Não foi possível consultar o tutor',
          'A API não processou esta tentativa',
          `Não consegui enviar sua mensagem: ${action.message}`,
          'Confira se a API está ativa e tente novamente.',
          'alerta',
        ),
        apiStatus: 'error',
        apiError: action.message,
        previousAttempt: action.attempt || state.previousAttempt,
        showPreviousAttempt: Boolean(action.attempt) || state.showPreviousAttempt,
      };
    case 'SUBMIT':
      return handleSubmit(state, action);
    case 'STUCK':
      return handleStuck(state);
    case 'REQUEST_ANSWER':
      return handleAnswerRequest(state);
    case 'SET_FEEDBACK':
      return setFeedback(
        state,
        action.feedback.diagnosis,
        action.feedback.rule,
        action.feedback.explanation,
        action.feedback.question,
        action.feedback.type,
      );
    case 'SET_MODAL':
      return {
        ...state,
        modals: { ...state.modals, [action.name]: action.open },
      };
    case 'ADD_CUSTOM_EXERCISE': {
      const key = getExerciseKey(state.topic, state.context);
      const exercises = state.exercises[key];
      const exercise = {
        id: `custom_${action.id}`,
        numero: exercises.length + 1,
        titulo: action.title,
        status: 'em_andamento',
        enunciadoHTML: escapeHtml(action.statement),
        dicaVisual: {
          titulo: 'Organizando os dados do seu exercício:',
          texto:
            'Separe primeiro os números principais do enunciado e descubra qual conta precisa ser feita primeiro.',
          barraHTML:
            '<div class="p-2 rounded-xl bg-teal-600 text-white text-xs font-semibold text-center">Dados do problema anotados no caderno</div>',
        },
        perguntaInicial:
          'Qual é o primeiro dado numérico que você identifica nesse problema e o que precisamos fazer com ele?',
        primeiroMicropasso:
          'Escreva apenas os números principais que aparecem no enunciado para organizarmos juntos.',
        parciais: [],
        finais: action.answer ? [normalizeTextNumber(action.answer)] : [],
        resumoConclusao: `Você resolveu o exercício "${action.title}" que trouxe para a folha!`,
      };
      return {
        ...state,
        exercises: { ...state.exercises, [key]: [...exercises, exercise] },
        activeExerciseId: exercise.id,
        answer: '',
        previousAttempt: '',
        showPreviousAttempt: false,
        showVisualHint: false,
        modals: { ...state.modals, customExercise: false },
        feedback: createInitialFeedback(exercise),
        toasts: addToast(state, 'Exercício adicionado à sua folha!', action.toastId),
      };
    }
    case 'TOGGLE_VISUAL_HINT':
      return { ...state, showVisualHint: !state.showVisualHint };
    case 'TOGGLE_PREVIOUS_ATTEMPT':
      return { ...state, showPreviousAttempt: !state.showPreviousAttempt };
    case 'TOGGLE_SHIELD':
      return { ...state, shieldPopoverOpen: !state.shieldPopoverOpen };
    case 'SET_DARK_MODE':
      return { ...state, darkMode: action.value };
    case 'SET_PORTUGUESE_ANSWER':
      return {
        ...state,
        selectedPortugueseAnswer: action.answer,
        portugueseAnswerSubmitted: false,
      };
    case 'SET_PORTUGUESE_WRITTEN_ANSWER':
      return {
        ...state,
        portugueseWrittenAnswer: action.value,
        portugueseWritingSubmitted: false,
      };
    case 'SUBMIT_PORTUGUESE_WRITING':
      return {
        ...state,
        portugueseWritingSubmitted: true,
        portugueseWritingFeedback: action.response.resposta,
      };
    case 'COMPLETE_PORTUGUESE_WRITING': {
      const activity = portugueseActivities[state.completedPortugueseActivities.length];
      if (!activity || activity.id !== action.activityId || !state.portugueseWritingSubmitted) {
        return state;
      }
      return completePortugueseActivity(state, activity, action.toastId);
    }
    case 'SUBMIT_PORTUGUESE_ANSWER': {
      if (!state.selectedPortugueseAnswer) return state;
      const currentActivityIndex = state.completedPortugueseActivities.length;
      const activity = portugueseActivities[currentActivityIndex];
      if (!activity || state.selectedPortugueseAnswer !== activity.correctAnswer) {
        return { ...state, portugueseAnswerSubmitted: true };
      }
      return {
        ...completePortugueseActivity(state, activity, action.toastId),
        selectedPortugueseAnswer: '',
        portugueseAnswerSubmitted: false,
      };
    }
    case 'SET_AVATAR_TAB':
      return { ...state, avatarTab: action.tab };
    case 'SELECT_AVATAR_ITEM': {
      const category = avatarCatalog[action.category];
      const item = category?.itens.find((entry) => entry.id === action.itemId);
      if (!item) return state;
      if (!state.unlockedItems.includes(item.id) && state.coins < item.preco) {
        return {
          ...state,
          toasts: addToast(
            state,
            `Faltam ${item.preco - state.coins} moedas. Resolva mais exercícios!`,
            action.toastId,
          ),
        };
      }

      const wasLocked = !state.unlockedItems.includes(item.id);
      return {
        ...state,
        coins: wasLocked ? state.coins - item.preco : state.coins,
        unlockedItems: wasLocked ? [...state.unlockedItems, item.id] : state.unlockedItems,
        avatar: { ...state.avatar, [action.category]: item.val },
        toasts: wasLocked
          ? addToast(state, `Item desbloqueado: ${item.nome}!`, action.toastId)
          : state.toasts,
      };
    }
    case 'NEXT_EXERCISE': {
      const exercises = getExercises(state);
      const currentIndex = exercises.findIndex(
        (exercise) => exercise.id === state.activeExerciseId,
      );
      const next = exercises[currentIndex + 1] ?? exercises.find(
        (exercise) => exercise.status !== 'concluido',
      ) ?? exercises[0];
      return reducer(state, { type: 'SELECT_EXERCISE', id: next.id });
    }
    case 'REMOVE_TOAST':
      return { ...state, toasts: state.toasts.filter((toast) => toast.id !== action.id) };
    default:
      return state;
  }
}

export function AppStoreProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, undefined, createInitialState);
  const requestInFlight = useRef(false);

  // Verifica a API ao abrir e a cada 20 s: se o servidor cair e voltar,
  // a interface se reconecta sozinha, sem recarregar a página.
  useEffect(() => {
    let active = true;
    const check = () =>
      checkApiHealth()
        .then((health) => {
          if (active) {
            dispatch({
              type: 'API_STATUS',
              value: 'online',
              tutorMode: health?.modo_tutor,
              locationEnabled: Boolean(health?.localizacao_configurada),
            });
          }
        })
        .catch(() => {
          if (active) dispatch({ type: 'API_STATUS', value: 'offline' });
        });
    check();
    const timer = setInterval(check, 20000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    let active = true;
    getStudentHistory(state.studentId)
      .then((profile) => {
        if (active) {
          dispatch({
            type: 'API_HISTORY',
            count: Array.isArray(profile.historico) ? profile.historico.length : 0,
          });
        }
      })
      .catch((error) => {
        if (active) {
          dispatch({
            type: 'API_HISTORY_FAILURE',
            message: error instanceof Error ? error.message : 'Não foi possível carregar o histórico.',
          });
        }
      });
    return () => {
      active = false;
    };
  }, [state.studentId]);

  async function sendTutorMessage(
    message,
    localAction,
    attempt = '',
    contextOverrides = {},
  ) {
    if (requestInFlight.current) return;
    requestInFlight.current = true;
    dispatch({ type: 'API_REQUEST_STARTED' });
    try {
      const response = await sendChatMessage({
        studentId: state.studentId,
        message,
        subject: contextOverrides.subject ?? topicDescription(state.topic),
        everydayContext:
          contextOverrides.everydayContext ?? contextDescription(state.context),
          materia: state.activeSubject,
      });
      if (response.origem === 'falha') {
        dispatch({
          type: 'API_FAILURE',
          message: response.resposta,
          attempt,
        });
        return;
      }
      dispatch({ ...localAction, response });
      dispatch({ type: 'API_RESPONSE', response });
      try {
        const profile = await getStudentHistory(state.studentId);
        dispatch({
          type: 'API_HISTORY',
          count: Array.isArray(profile.historico) ? profile.historico.length : 0,
        });
      } catch (error) {
        dispatch({
          type: 'API_HISTORY_FAILURE',
          message: error instanceof Error ? error.message : 'Não foi possível atualizar o histórico.',
        });
      }
    } catch (error) {
      dispatch({
        type: 'API_FAILURE',
        message: error instanceof Error ? error.message : 'Erro inesperado ao consultar a API.',
        attempt,
      });
    } finally {
      requestInFlight.current = false;
    }
  }

  const actions = useMemo(
    () => ({
      changeContext: (topic, context) =>
        dispatch({ type: 'CHANGE_CONTEXT', topic, context }),
      goHome: () => dispatch({ type: 'GO_HOME' }),
      openSubject: (subject) => dispatch({ type: 'OPEN_SUBJECT', subject }),
      selectExercise: (id) => dispatch({ type: 'SELECT_EXERCISE', id }),
      setAnswer: (value) => dispatch({ type: 'SET_ANSWER', value }),
      submit: (text) => {
        if (!text.trim()) {
          dispatch({
            type: 'SUBMIT',
            text,
            toastId: `attempt-${Date.now()}-${Math.random()}`,
          });
          return;
        }
        const exercise = getActiveExercise(state);
        void sendTutorMessage(
          exercisePrompt(exercise, text.trim()),
          {
            type: 'SUBMIT',
            text,
            toastId: `attempt-${Date.now()}-${Math.random()}`,
          },
          text,
        );
      },
      stuck: () => {
        const exercise = getActiveExercise(state);
        void sendTutorMessage(
          exercisePrompt(exercise, `Estou travado. ${exercise.primeiroMicropasso}`),
          { type: 'STUCK' },
        );
      },
      requestAnswer: () => {
        const exercise = getActiveExercise(state);
        void sendTutorMessage(
          exercisePrompt(exercise, 'Pode me dar a resposta pronta?'),
          { type: 'REQUEST_ANSWER' },
        );
      },
      setStudentId: (value) => {
        const studentId = value.trim().slice(0, 64);
        if (!studentId) return;
        try {
          window.localStorage.setItem('calma.studentId', studentId);
        } catch {
          dispatch({
            type: 'API_FAILURE',
            message: 'Não foi possível salvar o identificador neste navegador.',
          });
          return;
        }
        dispatch({ type: 'SET_STUDENT_ID', value: studentId });
      },
      setModal: (name, open) => dispatch({ type: 'SET_MODAL', name, open }),
      addCustomExercise: (exercise) =>
        dispatch({
          type: 'ADD_CUSTOM_EXERCISE',
          ...exercise,
          id: Date.now(),
          toastId: `custom-${Date.now()}`,
        }),
      toggleVisualHint: () => dispatch({ type: 'TOGGLE_VISUAL_HINT' }),
      togglePreviousAttempt: () => dispatch({ type: 'TOGGLE_PREVIOUS_ATTEMPT' }),
      toggleShield: () => dispatch({ type: 'TOGGLE_SHIELD' }),
      setDarkMode: (value) => dispatch({ type: 'SET_DARK_MODE', value }),
      setPortugueseAnswer: (answer) =>
        dispatch({ type: 'SET_PORTUGUESE_ANSWER', answer }),
      setPortugueseWrittenAnswer: (value) =>
        dispatch({ type: 'SET_PORTUGUESE_WRITTEN_ANSWER', value }),
      submitPortugueseWriting: (text, activity) => {
        const answer = text.trim();
        if (!answer) return;
        const prompt = [
          `Atividade de Português: ${activity.title}`,
          `Situação: ${activity.passage.slice(0, 500)}`,
          `Proposta: ${activity.question}`,
          'Texto escrito pelo estudante: ',
        ].join('\n');
        void sendTutorMessage(
          `${prompt}${answer.slice(0, Math.max(0, 1900 - prompt.length))}`,
          { type: 'SUBMIT_PORTUGUESE_WRITING' },
          answer,
          {
            subject: `Português: ${activity.title}`,
            everydayContext: 'comunicação do dia a dia',
          },
        );
      },
      completePortugueseWriting: (activityId) =>
        dispatch({
          type: 'COMPLETE_PORTUGUESE_WRITING',
          activityId,
          toastId: `portuguese-writing-${Date.now()}`,
        }),
      submitPortugueseAnswer: () =>
        dispatch({
          type: 'SUBMIT_PORTUGUESE_ANSWER',
          toastId: `portuguese-${Date.now()}`,
        }),
      setAvatarTab: (tab) => dispatch({ type: 'SET_AVATAR_TAB', tab }),
      selectAvatarItem: (category, itemId) =>
        dispatch({
          type: 'SELECT_AVATAR_ITEM',
          category,
          itemId,
          toastId: `avatar-${Date.now()}-${Math.random()}`,
        }),
      nextExercise: () => dispatch({ type: 'NEXT_EXERCISE' }),
      removeToast: (id) => dispatch({ type: 'REMOVE_TOAST', id }),
    }),
    [state],
  );

  const value = useMemo(() => ({ state, actions }), [state, actions]);
  return <AppStoreContext.Provider value={value}>{children}</AppStoreContext.Provider>;
}

export function useAppStore() {
  const store = useContext(AppStoreContext);
  if (!store) {
    throw new Error('useAppStore precisa ser usado dentro de AppStoreProvider.');
  }
  return store;
}

export function useCurrentExercises() {
  const { state } = useAppStore();
  return getExercises(state);
}

export function useActiveExercise() {
  const { state } = useAppStore();
  return getActiveExercise(state);
}
