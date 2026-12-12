// Testes ponta a ponta: sobem a API real servindo o build do frontend
// (mesmo arranjo do servidor de produção) e usam a interface como um estudante.
// Rodar: npm run build && npm run e2e
import os from 'node:os';
import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';

const PORT = Number(process.env.E2E_PORT || 8765);
const dados = path.join(os.tmpdir(), `calma-e2e-${process.pid}`);

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI
    ? [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }], ['junit', { outputFile: 'playwright-report/junit.xml' }]]
    : 'list',
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    ...(process.env.PLAYWRIGHT_CHROMIUM_PATH
      ? { launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } }
      : {}),
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'celular', use: { ...devices['Pixel 7'] } },
  ],
  webServer: {
    command: 'uv run api',
    cwd: '..',
    url: `http://127.0.0.1:${PORT}/api/health`,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
    env: {
      CALMA_PORT: String(PORT),
      // Sem chave: o tutor roda no modo básico, determinístico e sem custo.
      GROQ_API_KEY: '',
      CALMA_AQUECER_MODELOS: '0',
      CALMA_DATA_DIR: path.join(dados, 'estudantes'),
      CALMA_METRICAS_DIR: path.join(dados, 'metricas'),
      MONGODB_URI: '',
      QDRANT_URL: '',
    },
  },
});
