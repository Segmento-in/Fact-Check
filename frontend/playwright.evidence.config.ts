import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e-evidence',
  retries: 0,
  workers: 1,
  use: { baseURL: 'http://localhost:3001', viewport: { width: 1280, height: 900 } },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    command: 'npm run dev -- --port 3001',
    url: 'http://localhost:3001',
    reuseExistingServer: false,
    timeout: 120_000,
    env: { NEXT_PUBLIC_DATA_SOURCE: 'live', NEXT_PUBLIC_API_BASE_URL: 'http://localhost:8000', NEXT_TELEMETRY_DISABLED: '1' },
  },
});
