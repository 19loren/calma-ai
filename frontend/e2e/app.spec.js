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
