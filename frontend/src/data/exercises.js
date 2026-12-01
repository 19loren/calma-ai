    export const exerciseBank = {
      'porcentagem|mercado': [
        {
          id: 'porc_merc_1',
          numero: 1,
          titulo: 'Desconto no Pix no pacote de arroz',
          status: 'em_andamento',
          enunciadoHTML: 'Um saco de arroz de 5 kg custa <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 28,00</strong>. Pagando no Pix você ganha <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">15% de desconto</strong>. Quanto você vai economizar e quanto vai pagar no final?',
          dicaVisual: {
            titulo: 'Quebrando 15% de R$ 28,00 em duas partes fáceis:',
            texto: '10% de R$ 28,00 é só andar uma casa com a vírgula (R$ 2,80). Os outros 5% são exatamente a metade de R$ 2,80!',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-2/3 bg-teal-600 text-white flex items-center justify-center">10% = R$ 2,80</div>
                <div class="w-1/3 bg-teal-200 dark:bg-teal-800 text-teal-950 dark:text-teal-100 flex items-center justify-center">5% = metade (R$ 1,40)</div>
              </div>
            `
          },
          perguntaInicial: 'Para achar 15% de R$ 28,00 sem complicação, que tal começar descobrindo quanto vale apenas 10% de R$ 28,00?',
          primeiroMicropasso: 'Vamos começar bem devagar: se você dividir R$ 28,00 por 10 (basta andar a vírgula uma casa para a esquerda), quanto dá 10% de R$ 28,00?',
          parciais: [
            {
              valores: ['2,8', '2.8', '2,80', '2.80'],
              diagnostico: 'Primeiro passo certo! ✓',
              explicacao: 'Isso mesmo! 10% de R$ 28,00 dá R$ 2,80.',
              proximaPergunta: 'Agora que você já tem os 10% (R$ 2,80), quanto vale a metade disso para completar os 5% que faltam?'
            },
            {
              valores: ['1,4', '1.4', '1,40', '1.40'],
              diagnostico: 'Cálculo dos 5% validado! ✓',
              explicacao: 'Muito bem! A metade de R$ 2,80 é R$ 1,40.',
              proximaPergunta: 'Juntando R$ 2,80 + R$ 1,40 você acha o desconto total. Somando isso e tirando de R$ 28,00, quanto fica o valor final no Pix?'
            },
            {
              valores: ['4,2', '4.2', '4,20', '4.20'],
              diagnostico: 'Valor do desconto exato! ✓',
              explicacao: 'Perfeito! Você vai economizar R$ 4,20 no desconto.',
              proximaPergunta: 'Agora falta só o último passo: tirando esses R$ 4,20 dos R$ 28,00 originais, quanto você vai pagar no caixa?'
            }
          ],
          finais: ['23,8', '23.8', '23,80', '23.80'],
          resumoConclusao: 'Você calculou os 15% de desconto (R$ 4,20) e encontrou o valor final de R$ 23,80 no Pix!'
        },
        {
          id: 'porc_merc_2',
          numero: 2,
          titulo: 'Compra mensal com vale-alimentação',
          status: 'nao_iniciado',
          enunciadoHTML: 'Você tem <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 200,00</strong> no cartão alimentação e já gastou <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">40%</strong> desse valor na feira. Quantos reais ainda sobram no cartão?',
          dicaVisual: {
            titulo: 'Visualizando 40% gastos de R$ 200,00:',
            texto: 'Cada 10% de R$ 200,00 vale R$ 20,00. Se você gastou 40% (quatro blocos de 10%), quanto foi gasto e quanto sobrou?',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-2/5 bg-amber-500 text-white flex items-center justify-center">40% Gasto</div>
                <div class="w-3/5 bg-teal-600 text-white flex items-center justify-center">60% Sobra no cartão</div>
              </div>
            `
          },
          perguntaInicial: 'Para saber quanto sobrou, primeiro podemos descobrir quanto vale 10% de R$ 200,00. Quanto dá?',
          primeiroMicropasso: 'Divida R$ 200,00 em 10 partes iguais (tire um zero do 200). Quanto vale cada parte de 10%?',
          parciais: [
            {
              valores: ['20', '20,00', '20.00'],
              diagnostico: '10% calculado com sucesso! ✓',
              explicacao: 'Exato! 10% de R$ 200,00 são R$ 20,00.',
              proximaPergunta: 'Como foram gastos 40% (4 vezes 10%), quanto dá 4 × R$ 20,00 e quanto sobra dos R$ 200,00?'
            },
            {
              valores: ['80', '80,00', '80.00'],
              diagnostico: 'Valor gasto encontrado! ✓',
              explicacao: 'Isso mesmo, você gastou R$ 80,00 na feira.',
              proximaPergunta: 'Tirando esses R$ 80,00 gastos dos R$ 200,00 iniciais, quantos reais ainda restam no cartão?'
            }
          ],
          finais: ['120', '120,00', '120.00'],
          resumoConclusao: 'Você descobriu que R$ 80,00 foram gastos (40%) e restam R$ 120,00 no cartão!'
        },
        {
          id: 'porc_merc_3',
          numero: 3,
          titulo: 'Aumento no preço do café',
          status: 'concluido',
          enunciadoHTML: 'O pacote de café custava <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 16,00</strong> e teve um reajuste de <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">25%</strong>. Qual passou a ser o novo preço do café?',
          dicaVisual: {
            titulo: '25% é o mesmo que dividir em 4 partes iguais (um quarto):',
            texto: 'Dividindo R$ 16,00 por 4, cada parte vale R$ 4,00.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-4/5 bg-slate-700 text-white flex items-center justify-center">Preço antigo: R$ 16,00</div>
                <div class="w-1/5 bg-amber-500 text-white flex items-center justify-center">+25%</div>
              </div>
            `
          },
          perguntaInicial: 'Lembrando que 25% é um quarto (dividir por 4), quanto dá 25% de R$ 16,00?',
          primeiroMicropasso: 'Divida R$ 16,00 por 4 para descobrir quanto aumentou o café.',
          parciais: [
            {
              valores: ['4', '4,00', '4.00'],
              diagnostico: 'Valor do aumento certo! ✓',
              explicacao: 'Isso! Aumentou R$ 4,00.',
              proximaPergunta: 'Somando R$ 16,00 + R$ 4,00, qual é o novo preço?'
            }
          ],
          finais: ['20', '20,00', '20.00'],
          resumoConclusao: 'Exercício concluído! O novo preço do café é R$ 20,00.'
        }
      ],

      'porcentagem|casa': [
        {
          id: 'porc_casa_1',
          numero: 1,
          titulo: 'Multa de atraso na conta de luz',
          status: 'em_andamento',
          enunciadoHTML: 'A conta de energia veio <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 150,00</strong>, mas passou do vencimento e terá um acréscimo de <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">10%</strong>. Qual será o novo valor da conta?',
          dicaVisual: {
            titulo: 'Conta original + 10% de acréscimo:',
            texto: '10% de R$ 150,00 é R$ 15,00. Como é um acréscimo, somamos ao valor original.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-4/5 bg-teal-600 text-white flex items-center justify-center">Conta: R$ 150,00</div>
                <div class="w-1/5 bg-amber-500 text-white flex items-center justify-center">+10%</div>
              </div>
            `
          },
          perguntaInicial: 'Qual é o primeiro passo para descobrir quanto vale 10% de R$ 150,00?',
          primeiroMicropasso: 'Para calcular 10% de R$ 150,00, divida 150 por 10. Quanto dá?',
          parciais: [
            {
              valores: ['15', '15,00', '15.00'],
              diagnostico: 'Valor do acréscimo encontrado! ✓',
              explicacao: 'Perfeito! Os 10% dão R$ 15,00.',
              proximaPergunta: 'Agora some R$ 150,00 + R$ 15,00. Qual será o total a pagar?'
            }
          ],
          finais: ['165', '165,00', '165.00'],
          resumoConclusao: 'Você calculou os 10% (R$ 15,00) e somou corretamente para chegar a R$ 165,00!'
        },
        {
          id: 'porc_casa_2',
          numero: 2,
          titulo: 'Desconto na quitação do aluguel',
          status: 'nao_iniciado',
          enunciadoHTML: 'O aluguel mensal é <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 800,00</strong>. Pagando até o dia 5, há <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">5% de desconto</strong>. Quanto você paga pagando em dia?',
          dicaVisual: {
            titulo: 'Achando 5% através de 10%:',
            texto: '10% de R$ 800,00 = R$ 80,00. Como 5% é a metade de 10%, o desconto será R$ 40,00.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-4/5 bg-teal-600 text-white flex items-center justify-center">Valor a pagar (95%)</div>
                <div class="w-1/5 bg-amber-500 text-white flex items-center justify-center">-5%</div>
              </div>
            `
          },
          perguntaInicial: 'Se 10% de R$ 800,00 vale R$ 80,00, quanto vale a metade disso (5%)?',
          primeiroMicropasso: 'Divida R$ 80,00 por 2 para achar o desconto de 5%.',
          parciais: [
            {
              valores: ['40', '40,00', '40.00'],
              diagnostico: 'Desconto de 5% certo! ✓',
              explicacao: 'Isso! O desconto é de R$ 40,00.',
              proximaPergunta: 'Subtraindo R$ 40,00 de R$ 800,00, quanto você paga de aluguel?'
            }
          ],
          finais: ['760', '760,00', '760.00'],
          resumoConclusao: 'Com R$ 40,00 de desconto, o aluguel fica em R$ 760,00!'
        },
        {
          id: 'porc_casa_3',
          numero: 3,
          titulo: 'Reserva para manutenção da casa',
          status: 'nao_iniciado',
          enunciadoHTML: 'De uma renda mensal de <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 1.800,00</strong>, você decidiu guardar <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">10%</strong> para emergências. Quanto vai guardar por mês?',
          dicaVisual: {
            titulo: '10% é um décimo do valor:',
            texto: 'Basta dividir R$ 1.800,00 por 10.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-1/6 bg-emerald-600 text-white flex items-center justify-center">10% Reserva</div>
                <div class="w-5/6 bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-slate-200 flex items-center justify-center">90% Despesas</div>
              </div>
            `
          },
          perguntaInicial: 'Como você calcula 10% de R$ 1.800,00?',
          primeiroMicropasso: 'Tire um zero do final de 1.800 para dividir por 10.',
          parciais: [],
          finais: ['180', '180,00', '180.00'],
          resumoConclusao: 'Você vai guardar R$ 180,00 por mês para emergências!'
        }
      ],

      'porcentagem|trabalho': [
        {
          id: 'porc_trab_1',
          numero: 1,
          titulo: 'Valor da hora extra com adicional de 50%',
          status: 'em_andamento',
          enunciadoHTML: 'Sua hora normal de trabalho vale <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 14,00</strong>. A hora extra paga <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">50% a mais</strong>. Quanto você recebe por 1 hora extra?',
          dicaVisual: {
            titulo: '50% significa exatamente a metade:',
            texto: '1 hora extra = R$ 14,00 (hora normal) + metade de R$ 14,00.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-2/3 bg-teal-600 text-white flex items-center justify-center">Hora normal: R$ 14,00</div>
                <div class="w-1/3 bg-amber-500 text-white flex items-center justify-center">+50% (metade)</div>
              </div>
            `
          },
          perguntaInicial: 'Quanto vale o adicional de 50% (a metade) sobre R$ 14,00?',
          primeiroMicropasso: 'Calcule primeiro a metade de R$ 14,00.',
          parciais: [
            {
              valores: ['7', '7,00', '7.00'],
              diagnostico: 'Adicional de 50% certo! ✓',
              explicacao: 'Isso mesmo! O adicional vale R$ 7,00.',
              proximaPergunta: 'Somando R$ 14,00 + R$ 7,00, quanto dá o valor total de 1 hora extra?'
            }
          ],
          finais: ['21', '21,00', '21.00'],
          resumoConclusao: 'Cada hora extra com 50% de adicional vale R$ 21,00!'
        },
        {
          id: 'porc_trab_2',
          numero: 2,
          titulo: 'Comissão de vendas da semana',
          status: 'nao_iniciado',
          enunciadoHTML: 'Você vendeu <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 1.200,00</strong> em produtos e ganha <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">5% de comissão</strong>. Quanto vai receber de comissão?',
          dicaVisual: {
            titulo: '5% é a metade de 10%:',
            texto: '10% de R$ 1.200,00 = R$ 120,00. A metade disso é a sua comissão.',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-1/2 bg-teal-600 text-white flex items-center justify-center">10% = R$ 120,00</div>
                <div class="w-1/2 bg-amber-500 text-white flex items-center justify-center">5% = metade</div>
              </div>
            `
          },
          perguntaInicial: 'Quanto vale 10% de R$ 1.200,00 para usarmos de base?',
          primeiroMicropasso: 'Divida 1.200 por 10 primeiro.',
          parciais: [
            {
              valores: ['120', '120,00', '120.00'],
              diagnostico: 'Base de 10% encontrada! ✓',
              explicacao: 'Exato, 10% é R$ 120,00.',
              proximaPergunta: 'Agora pegue a metade de R$ 120,00 para achar os 5% de comissão.'
            }
          ],
          finais: ['60', '60,00', '60.00'],
          resumoConclusao: 'Sua comissão de 5% sobre R$ 1.200,00 é de R$ 60,00!'
        },
        {
          id: 'porc_trab_3',
          numero: 3,
          titulo: 'Desconto de vale-transporte no salário',
          status: 'nao_iniciado',
          enunciadoHTML: 'Sobre um salário de <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">R$ 1.500,00</strong>, a empresa desconta <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">6%</strong> de vale-transporte. Qual é o valor desse desconto?',
          dicaVisual: {
            titulo: 'Calculando 1% e multiplicando por 6:',
            texto: '1% de R$ 1.500,00 vale R$ 15,00. Se 1% é R$ 15,00, quanto dá 6% (6 × 15)?',
            barraHTML: `
              <div class="flex w-full h-8 rounded-xl overflow-hidden border border-teal-300 dark:border-teal-700 text-xs font-semibold">
                <div class="w-1/5 bg-amber-500 text-white flex items-center justify-center">6% VT</div>
                <div class="w-4/5 bg-teal-600 text-white flex items-center justify-center">Salário base: R$ 1.500,00</div>
              </div>
            `
          },
          perguntaInicial: 'Se 1% de R$ 1.500,00 é R$ 15,00, quanto dá 6 vezes R$ 15,00?',
          primeiroMicropasso: 'Multiplique R$ 15,00 por 6 (ou some 15 seis vezes).',
          parciais: [
            {
              valores: ['15', '15,00'],
              diagnostico: '1% identificado! ✓',
              explicacao: 'Isso, 1% é R$ 15,00.',
              proximaPergunta: 'Agora multiplique R$ 15,00 por 6.'
            }
          ],
          finais: ['90', '90,00', '90.00'],
          resumoConclusao: 'O desconto de 6% de vale-transporte é R$ 90,00!'
        }
      ],

      'regra_de_tres|mercado': [
        {
          id: 'r3_merc_1',
          numero: 1,
          titulo: 'Proporção no preço da carne moída',
          status: 'em_andamento',
          enunciadoHTML: 'Se <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">2 kg</strong> de carne moída custam <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">R$ 54,00</strong>, quanto você vai pagar por <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">3 kg</strong>?',
          dicaVisual: {
            titulo: 'Descobrindo o preço de 1 kg primeiro:',
            texto: 'Se 2 kg custam R$ 54,00, 1 kg custa a metade (R$ 27,00). Depois é só multiplicar por 3!',
            barraHTML: `
              <div class="grid grid-cols-3 gap-1.5 text-center text-xs font-semibold">
                <div class="p-2 rounded-xl bg-teal-600 text-white">1 kg = R$ 27</div>
                <div class="p-2 rounded-xl bg-teal-600 text-white">1 kg = R$ 27</div>
                <div class="p-2 rounded-xl bg-amber-500 text-white">+ 1 kg = ?</div>
              </div>
            `
          },
          perguntaInicial: 'Antes de calcular 3 kg, quanto custa apenas 1 kg dessa carne?',
          primeiroMicropasso: 'Divida R$ 54,00 por 2 para achar o preço de 1 kg.',
          parciais: [
            {
              valores: ['27', '27,00', '27.00'],
              diagnostico: 'Preço de 1 kg certo! ✓',
              explicacao: 'Muito bem! 1 kg custa R$ 27,00.',
              proximaPergunta: 'Agora que você sabe que 1 kg é R$ 27,00, quanto custam 3 kg (27 × 3 ou 54 + 27)?'
            }
          ],
          finais: ['81', '81,00', '81.00'],
          resumoConclusao: '3 kg de carne moída custam R$ 81,00!'
        },
        {
          id: 'r3_merc_2',
          numero: 2,
          titulo: 'Rendimento de suco concentrado',
          status: 'nao_iniciado',
          enunciadoHTML: 'Uma garrafa de <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">500 ml</strong> de suco rende <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">4 litros</strong> de refresco. Quantos litros rendem <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">1.500 ml</strong> (3 garrafas)?',
          dicaVisual: {
            titulo: 'Proporção direta:',
            texto: '1.500 ml é exatamente 3 vezes 500 ml.',
            barraHTML: `
              <div class="grid grid-cols-3 gap-1.5 text-center text-xs font-semibold">
                <div class="p-2 rounded-xl bg-teal-600 text-white">500 ml → 4 L</div>
                <div class="p-2 rounded-xl bg-teal-600 text-white">500 ml → 4 L</div>
                <div class="p-2 rounded-xl bg-teal-600 text-white">500 ml → 4 L</div>
              </div>
            `
          },
          perguntaInicial: 'Se 500 ml rendem 4 litros, quanto rendem 3 garrafas iguais?',
          primeiroMicropasso: 'Multiplique 4 litros por 3 garrafas.',
          parciais: [],
          finais: ['12', '12 litros', '12l'],
          resumoConclusao: '1.500 ml rendem 12 litros de suco!'
        },
        {
          id: 'r3_merc_3',
          numero: 3,
          titulo: 'Bandeja de ovos na promoção',
          status: 'nao_iniciado',
          enunciadoHTML: 'Uma cartela com <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">30 ovos</strong> custa <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">R$ 21,00</strong>. Mantendo a mesma proporção, quanto custam <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">10 ovos</strong>?',
          dicaVisual: {
            titulo: '10 ovos é um terço de 30 ovos:',
            texto: 'Dividindo 30 por 3 dá 10. Então dividimos R$ 21,00 por 3 também!',
            barraHTML: `
              <div class="grid grid-cols-3 gap-1.5 text-center text-xs font-semibold">
                <div class="p-2 rounded-xl bg-amber-500 text-white">10 ovos = ?</div>
                <div class="p-2 rounded-xl bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-200">10 ovos</div>
                <div class="p-2 rounded-xl bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-200">10 ovos</div>
              </div>
            `
          },
          perguntaInicial: 'Como 10 ovos é a terça parte de 30 ovos, por quanto devemos dividir R$ 21,00?',
          primeiroMicropasso: 'Divida R$ 21,00 por 3.',
          parciais: [],
          finais: ['7', '7,00', '7.00'],
          resumoConclusao: '10 ovos saem por R$ 7,00 na mesma proporção!'
        }
      ],

      'fracoes_medidas|casa': [
        {
          id: 'frac_casa_1',
          numero: 1,
          titulo: 'Mistura de tinta para pintar a parede',
          status: 'em_andamento',
          enunciadoHTML: 'A lata pede para misturar <strong class="px-1.5 py-0.5 rounded bg-teal-50 dark:bg-teal-950 text-teal-800 dark:text-teal-200">1/4 de litro</strong> (250 ml) de água para cada galão de tinta. Se você vai usar <strong class="px-1.5 py-0.5 rounded bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200">3 galões</strong>, quantos ml de água vai precisar?',
          dicaVisual: {
            titulo: 'Somando 3 partes de 250 ml:',
            texto: '1/4 de litro = 250 ml. Para 3 galões, somamos 250 ml três vezes.',
            barraHTML: `
              <div class="grid grid-cols-4 gap-1.5 text-center text-xs font-semibold">
                <div class="p-2 rounded-xl bg-teal-600 text-white">250 ml</div>
                <div class="p-2 rounded-xl bg-teal-600 text-white">250 ml</div>
                <div class="p-2 rounded-xl bg-teal-600 text-white">250 ml</div>
                <div class="p-2 rounded-xl bg-slate-200 dark:bg-slate-700 text-slate-500">1 Litro</div>
              </div>
            `
          },
          perguntaInicial: 'Se cada galão leva 250 ml de água, quanto dá 3 vezes 250 ml?',
          primeiroMicropasso: 'Some 250 + 250 (dá 500 ml para 2 galões) e junte mais 250 ml.',
          parciais: [
            {
              valores: ['500'],
              diagnostico: '2 galões calculados! ✓',
              explicacao: 'Isso, 2 galões usam 500 ml.',
              proximaPergunta: 'Agora adicione mais 250 ml para o 3º galão.'
            }
          ],
          finais: ['750', '750 ml', '750ml', '0,75'],
          resumoConclusao: 'Você vai precisar de 750 ml (3/4 de litro) de água!'
        }
      ]
    };

