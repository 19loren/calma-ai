import { expect, test } from '@playwright/test';

// Cada teste usa um estudante próprio para não depender da ordem dos testes.
test.beforeEach(async ({ page }, testInfo) => {
  const id = `e2e-${testInfo.project.name}-${testInfo.title.replace(/\W+/g, '-').slice(0, 30)}`;
  await page.addInitScript((studentId) => {
    window.localStorage.setItem('calma.studentId', studentId);
  }, id);
});

function collectErrors(page) {
  const errors = [];
  page.on('pageerror', (error) => errors.push(String(error)));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  return errors;
}

test('abre a interface e conecta à API sem erros', async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto('/');

  await expect(page.getByRole('heading', { name: 'O que vamos estudar hoje?' })).toBeVisible();
  await expect(page.getByRole('status').first()).toHaveText(/Tutor conectado/);
  expect(errors).toEqual([]);
});

test('estudante envia uma tentativa e recebe orientação do tutor', async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Continuar estudando' }).first().click();

  await page.getByPlaceholder('Ex.: Primeiro calculei').fill('Calculei 10% de 28 que dá 2,80. E agora?');
  const resposta = page.waitForResponse((r) => r.url().endsWith('/api/chat') && r.request().method() === 'POST');
  await page.getByRole('button', { name: /Enviar minha tentativa/ }).click();
  const corpo = await (await resposta).json();

  expect(corpo.origem).toBe('basico');
  expect(corpo.resposta).toContain('?');
  await expect(page.getByText(corpo.resposta.slice(0, 40), { exact: false })).toBeVisible();
  expect(errors).toEqual([]);
});

test('pedir a resposta pronta é recusado pelo agente reflexivo', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Continuar estudando' }).first().click();
  const resposta = page.waitForResponse((r) => r.url().endsWith('/api/chat'));
  await page.getByRole('button', { name: 'Me dá a resposta logo' }).click();
  const corpo = await (await resposta).json();

  expect(['reflexo', 'basico']).toContain(corpo.origem);
  expect(corpo.regra_reflexa).toBe('R5');
});

test('trilha da API carrega aulas e registra a nota', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Continuar estudando' }).first().click();
  await page.getByRole('tab', { name: 'Questões da trilha da API' }).click();

  await expect(page.getByRole('navigation', { name: 'Aulas da trilha de Matemática' })).toBeVisible();
  await page.getByRole('button', { name: /O que é porcentagem e descontos/ }).click();
  await page.getByLabel('R$ 85,00').check();
  await page.getByLabel('R$ 120,00').check();
  await page.getByRole('button', { name: 'Enviar respostas da aula' }).click();

  await expect(page.getByText('2 de 2 corretas.')).toBeVisible();
  await expect(page.getByText('Aula aprovada! Seu progresso foi salvo.')).toBeVisible();
});

test('painel de métricas mostra uso, latência, tokens e custo', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Continuar estudando' }).first().click();
  await page.getByPlaceholder('Ex.: Primeiro calculei').fill('Não entendi porcentagem');
  const resposta = page.waitForResponse((r) => r.url().endsWith('/api/chat'));
  await page.getByRole('button', { name: /Enviar minha tentativa/ }).click();
  await resposta;

  await page.getByRole('button', { name: 'Abrir métricas' }).click();
  const tiles = page.getByTestId('metrics-tiles');
  for (const label of ['Turnos atendidos', 'Estudantes únicos', 'Latência do turno (p50)', 'Tokens consumidos', 'Custo estimado']) {
    await expect(tiles.getByText(label)).toBeVisible();
  }
  await expect(page.getByRole('heading', { name: 'Turnos por dia' })).toBeVisible();
  await expect(page.getByRole('cell', { name: 'POST /chat' })).toBeVisible();

  await page.getByRole('button', { name: 'Ver como tabela' }).click();
  await expect(page.getByRole('columnheader', { name: 'Dia' })).toBeVisible();
  await page.getByRole('button', { name: 'Fechar' }).click();
  await expect(tiles).toBeHidden();
});

test('canal de apoio abre com o CVV', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Preciso de apoio agora' }).click();
  await expect(page.getByRole('dialog')).toContainText('188');
});

test('sem chave do Geoapify o botão "Onde estudar" não aparece', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('status').first()).toHaveText(/Tutor conectado/);
  await expect(page.getByRole('button', { name: /Onde estudar/ })).toHaveCount(0);
});

test('"Onde estudar" busca locais e mostra o link do mapa', async ({ page }) => {
  const errors = collectErrors(page);
  // Simula um servidor com GEOAPIFY_API_KEY: a rota real é testada no pytest.
  await page.route('**/api/health', async (route) => {
    const resposta = await route.fetch();
    await route.fulfill({ response: resposta, json: { ...(await resposta.json()), localizacao_configurada: true } });
  });
  const pedidos = [];
  await page.route('**/api/locais?*', (route) => {
    pedidos.push(new URL(route.request().url()).searchParams);
    return route.fulfill({
      json: {
        regiao: 'Campinas, SP',
        fonte: 'Geoapify (dados do OpenStreetMap)',
        aviso: 'Confirme horário de funcionamento e se é gratuito antes de ir.',
        categorias: [
          {
            categoria: 'biblioteca',
            rotulo: 'Bibliotecas públicas',
            locais: [{
              nome: 'Biblioteca Municipal',
              endereco: 'Rua A, 10, Campinas',
              mapa_url: 'https://www.google.com/maps/search/?api=1&query=Biblioteca+Municipal',
            }],
          },
        ],
      },
    });
  });

  await page.goto('/');
  await page.getByRole('button', { name: /Onde estudar/ }).click();
  await page.getByLabel('Cidade ou bairro').fill('Campinas, SP');
  await page.getByRole('radio', { name: 'Bibliotecas' }).click();
  await page.getByRole('button', { name: 'Procurar lugares' }).click();

  await expect(page.getByText('Biblioteca Municipal')).toBeVisible();
  await expect(page.getByRole('link', { name: 'Ver no mapa' })).toHaveAttribute('href', /google\.com\/maps/);
  await expect(page.getByText(/Confirme horário/)).toBeVisible();
  expect(pedidos.at(-1).get('regiao')).toBe('Campinas, SP');
  expect(pedidos.at(-1).get('categoria')).toBe('biblioteca');
  expect(errors).toEqual([]);
});

test('"Onde estudar" mostra o erro do servidor sem travar', async ({ page }) => {
  await page.route('**/api/health', async (route) => {
    const resposta = await route.fetch();
    await route.fulfill({ response: resposta, json: { ...(await resposta.json()), localizacao_configurada: true } });
  });
  await page.route('**/api/locais?*', (route) =>
    route.fulfill({ status: 404, json: { detail: 'Não encontrei "Xyzlândia".' } }),
  );

  await page.goto('/');
  await page.getByRole('button', { name: /Onde estudar/ }).click();
  await page.getByLabel('Cidade ou bairro').fill('Xyzlândia');
  await page.getByRole('button', { name: 'Procurar lugares' }).click();
  await expect(page.getByRole('alert')).toHaveText(/Xyzlândia/);
  await expect(page.getByRole('button', { name: 'Procurar lugares' })).toBeEnabled();
});
