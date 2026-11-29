import { defineConfig, devices } from '@playwright/test';
import { AUTH_FILE } from './specs/helpers';

// Starts its own copy of the app (backend + frontend) on ports 8001/5174 with a fresh, seeded
// test database in tests/e2e/.data/ (see scripts/e2e-server.mjs). Your `npm run dev` on 5173
// and data/rafeqi.db are never touched, and both can run at the same time.
// E2E_WEB_PORT (and E2E_API_PORT in the server script) change the ports, so two checkouts can run at once.
const WEB = `http://localhost:${process.env.E2E_WEB_PORT ?? 5174}`;

export default defineConfig({
  testDir: './specs',
  fullyParallel: true,
  // Each test builds plans on one local API; more than ~2 at once overloads a normal PC and gives 500s and timeouts
  // (seen 2026-11-21 and 2026-11-29). E2E_WORKERS raises it on a bigger machine.
  workers: Number(process.env.E2E_WORKERS ?? 2),
  retries: 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  // PW_CHROMIUM_PATH: use an already-installed Chromium instead of Playwright's own download (e.g. a cloud machine).
  use: { baseURL: WEB, trace: 'retain-on-failure', launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {} },
  webServer: {
    command: 'node scripts/e2e-server.mjs',
    cwd: '../..',
    // Wait for the API too (through the web server's proxy), not just the web page: the web server is often ready
    // first, and the setup's sign-up then got a 500 from the proxy (seen 2026-11-21).
    url: `${WEB}/api/health`,
    // Always start fresh, so every run gets a new empty database.
    reuseExistingServer: false,
    timeout: 180_000,
  },
  projects: [
    // Logs in once and saves the session; every other test starts already signed in.
    { name: 'setup', testMatch: /.*\.setup\.ts/ },
    { name: 'desktop', use: { ...devices['Desktop Chrome'], storageState: AUTH_FILE }, dependencies: ['setup'] },
    { name: 'mobile', use: { ...devices['Pixel 7'], storageState: AUTH_FILE }, dependencies: ['setup'] },
  ],
});
