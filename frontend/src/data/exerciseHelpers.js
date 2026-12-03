const topicLabels = {
  porcentagem: 'Porcentagem',
  regra_de_tres: 'Regra de Três',
  fracoes_medidas: 'Frações e Medidas',
};

const contextLabels = {
  mercado: 'Compras no Mercado',
  casa: 'Contas da Casa',
  trabalho: 'Salário e Trabalho',
};

export function getExerciseKey(topic, context) {
  return `${topic}|${context}`;
}

export function createFallbackExercises(topic, context) {
  const topicLabel = topicLabels[topic];
  const contextLabel = contextLabels[context];
  const valueClass =
    'px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200';
  const amountClass =
    'px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200';

  return [
    {
      id: `${topic}|${context}_1`,
      numero: 1,
      titulo: `Situação prática de ${topicLabel} (${contextLabel})`,
      status: 'em_andamento',
      enunciadoHTML: `No contexto de <strong>${contextLabel}</strong>: se <strong class="${valueClass}">4 unidades</strong> custam <strong class="${amountClass}">R$ 48,00</strong>, quanto custam <strong class="${valueClass}">6 unidades</strong>?`,
      dicaVisual: {
        titulo: 'Achando o valor unitário primeiro:',
        texto: 'Divida R$ 48,00 por 4 para descobrir quanto custa 1 unidade (R$ 12,00).',
        barraHTML:
          '<div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold"><div class="w-2/3 bg-teal-600 text-white flex items-center justify-center">4 unid. = R$ 48,00</div><div class="w-1/3 bg-amber-500 text-white flex items-center justify-center">+ 2 unid. = ?</div></div>',
      },
      perguntaInicial: 'Qual é o valor de apenas 1 unidade dividindo R$ 48,00 por 4?',
      primeiroMicropasso: 'Divida 48 por 4 para achar o valor de cada unidade.',
      parciais: [
        {
          valores: ['12', '12,00', '12.00'],
          diagnostico: 'Valor unitário certo! ✓',
          explicacao: 'Isso mesmo! Cada unidade vale R$ 12,00.',
          proximaPergunta: 'Agora multiplique R$ 12,00 por 6 unidades.',
        },
      ],
      finais: ['72', '72,00', '72.00'],
      resumoConclusao: '6 unidades custam R$ 72,00!',
    },
    {
      id: `${topic}|${context}_2`,
      numero: 2,
      titulo: `Divisão proporcional em ${contextLabel}`,
      status: 'nao_iniciado',
      enunciadoHTML: `Uma despesa de <strong class="${valueClass}">R$ 180,00</strong> será dividida igualmente entre <strong class="${amountClass}">3 partes</strong>. Quanto cabe a cada parte?`,
      dicaVisual: {
        titulo: 'Dividindo 180 em 3 partes:',
        texto: 'Pense em 18 dividido por 3 (que dá 6) e coloque o zero de volta (60).',
        barraHTML:
          '<div class="grid grid-cols-3 gap-1.5 text-center text-xs font-semibold"><div class="p-2 rounded-xl bg-teal-600 text-white">Parte 1</div><div class="p-2 rounded-xl bg-teal-600 text-white">Parte 2</div><div class="p-2 rounded-xl bg-teal-600 text-white">Parte 3</div></div>',
      },
      perguntaInicial: 'Quanto dá R$ 180,00 dividido por 3?',
      primeiroMicropasso: 'Divida 18 por 3 e acrescente um zero.',
      parciais: [],
      finais: ['60', '60,00', '60.00'],
      resumoConclusao: 'Cada parte fica com R$ 60,00!',
    },
  ];
}

export function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (character) => {
    const entities = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    };
    return entities[character];
  });
}
