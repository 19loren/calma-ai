const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || '/api'
).replace(/\/+$/, '');

// A equipe de agentes faz várias chamadas ao LLM; o /chat pode levar dezenas de segundos.
const DEFAULT_TIMEOUT_MS = 15000;
const CHAT_TIMEOUT_MS = 120000;

async function request(path, { timeoutMs = DEFAULT_TIMEOUT_MS, ...options } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw new Error('O tutor demorou demais para responder. Tente novamente em instantes.');
    }
    throw new Error(
      `Não foi possível conectar à API em ${API_BASE_URL}. Verifique se o servidor está em execução.`,
    );
  } finally {
    clearTimeout(timer);
  }

  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      typeof body?.detail === 'string'
        ? body.detail
        : `A API respondeu com status ${response.status}.`;
    throw new Error(detail);
  }
  return body;
}

export function checkApiHealth() {
  return request('/health');
}

export function getStudentHistory(studentId) {
  return request(`/historico/${encodeURIComponent(studentId)}`);
}

export function getMathTrack(studentId) {
  return request(`/trilhas/matematica?student_id=${encodeURIComponent(studentId)}`);
}

export function submitMathLesson({ studentId, lessonId, answers }) {
  return request(`/trilhas/${encodeURIComponent(lessonId)}/submeter`, {
    method: 'POST',
    body: JSON.stringify({
      student_id: studentId,
      respostas: answers,
    }),
  });
}

export function sendChatMessage({ studentId, message, subject, everydayContext, materia }) {
  return request('/chat', {
    method: 'POST',
    timeoutMs: CHAT_TIMEOUT_MS,
    body: JSON.stringify({
      student_id: studentId,
      mensagem: message,
      subject,
      everyday_context: everydayContext,
      materia,
    }),
  });
}

export function getNearbyPlaces({ region, category = 'todas' }) {
  const params = new URLSearchParams({ regiao: region, categoria: category });
  return request(`/locais?${params}`, { timeoutMs: 30000 });
}

export function getMetrics() {
  return request('/metricas');
}
