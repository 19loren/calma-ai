export const subjectProgress = {
  matematica: {
    name: 'Matemática',
    status: 'available',
    currentUnit: 3,
    totalUnits: 5,
    completedUnits: 2,
    progress: 60,
    unitTitle: 'Porcentagem no dia a dia',
    description: 'Resolva situações práticas com dinheiro, medidas e proporções.',
  },
  portugues: {
    name: 'Português',
    status: 'available',
    currentUnit: 1,
    totalUnits: 5,
    completedUnits: 0,
    progress: 20,
    unitTitle: 'Leitura e interpretação',
    description: 'Explore textos, mensagens e histórias que fazem parte da sua rotina.',
  },
  ciencias: {
    name: 'Ciências',
    status: 'locked',
    currentUnit: 0,
    totalUnits: 5,
    completedUnits: 0,
    progress: 0,
    unitTitle: 'Uma nova jornada está por vir',
    description: 'Complete a Unidade 2 de Português para desbloquear esta matéria.',
  },
};

export const completedMilestone = {
  title: 'Primeiros passos',
  description: 'Você concluiu sua trilha de boas-vindas ao Calma.AI.',
};

export const portugueseActivities = [
  {
    id: 'leitura',
    unit: 1,
    title: 'Leitura e interpretação',
    description: 'Descubra as informações importantes de um recado do dia a dia.',
    passage:
      '“Neste sábado, às 8h, vamos fazer um mutirão para cuidar da praça do bairro. Quem puder participar, pode trazer luvas. Esperamos vocês!”',
    source: 'Associação de moradores',
    question: 'Quando acontecerá o mutirão na praça?',
    choices: [
      { value: 'sexta', label: 'Na sexta-feira, às 8h.' },
      { value: 'sabado', label: 'No sábado, às 8h.' },
      { value: 'domingo', label: 'No domingo, às 8h.' },
    ],
    correctAnswer: 'sabado',
    success:
      'Isso mesmo! O recado informa que o mutirão será neste sábado, às 8h.',
    hint: 'Quase! Volte ao recado e procure o dia e o horário do encontro.',
  },
  {
    id: 'escrita',
    unit: 2,
    title: 'Escrita com propósito',
    description: 'Organize suas ideias para escrever uma mensagem clara.',
    passage:
      'Você vai avisar à equipe do trabalho que chegará alguns minutos atrasado por causa de um imprevisto.',
    source: 'Uma situação do dia a dia',
    question: 'Qual mensagem explica a situação com mais clareza e respeito?',
    choices: [
      { value: 'depois', label: '“Depois eu chego aí.”' },
      { value: 'claro', label: '“Bom dia! Tive um imprevisto e vou me atrasar alguns minutos. Aviso quando estiver a caminho.”' },
      { value: 'nada', label: '“Não vou conseguir.”' },
    ],
    correctAnswer: 'claro',
    success:
      'Muito bem! Uma mensagem clara explica o imprevisto e mantém a equipe informada.',
    hint: 'Pense em qual mensagem informa o que aconteceu e o que a pessoa fará em seguida.',
  },
  {
    id: 'palavras',
    unit: 3,
    title: 'Palavras e sentidos',
    description: 'Explore novas palavras e seus significados.',
    passage:
      'Com a feira mais barata esta semana, Joana conseguiu economizar parte do dinheiro.',
    source: 'Uma frase do cotidiano',
    question: 'Nessa frase, o que significa “economizar”?',
    choices: [
      { value: 'guardar', label: 'Gastar menos e guardar uma parte do dinheiro.' },
      { value: 'emprestar', label: 'Pedir dinheiro emprestado a alguém.' },
      { value: 'comprar', label: 'Comprar mais coisas na feira.' },
    ],
    correctAnswer: 'guardar',
    success:
      'Isso mesmo! Economizar é gastar menos e poder guardar uma parte do dinheiro.',
    hint: 'Observe a relação entre a feira mais barata e o dinheiro que sobrou.',
  },
];
