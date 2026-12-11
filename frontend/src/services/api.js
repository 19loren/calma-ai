const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || '/api'
).replace(/\/+$/, '');

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...options.headers,
      },
    });
  } catch {
    throw new Error(
      `Não foi possível conectar à API em ${API_BASE_URL}. Verifique se o servidor está em execução.`,
    );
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
    body: JSON.stringify({
      student_id: studentId,
      mensagem: message,
      subject,
      everyday_context: everydayContext,
      materia,
    }),
  });
}
