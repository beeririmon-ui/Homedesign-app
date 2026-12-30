import { defineConfig, devices } from '@playwright/test';

/**
 * e2e and a11y run against the local production build: `npm run build`, then `npm run preview` (wrangler dev serving
 * web/dist and the Worker API with a local D1, mock payments and mock supplier). No account, no network.
 * Chromium comes from /opt/pw-browsers (never `playwright install` here); CI sets PW_CHROMIUM to its own path.
 */
const executablePath = process.env.PW_CHROMIUM ?? '/opt/pw-browsers/chromium';
const launchOptions = { executablePath, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] };
const BASE = process.env.HD_BASE_URL ?? 'http://127.0.0.1:8788';

export default defineConfig({
  testDir: 'e2e',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : [['list']],
  // MOCK43: HD_E2E_TRACE=off for a machine short of disk (a long spec's trace grows past 1 GB while it runs)
  use: { baseURL: BASE, locale: 'he-IL', trace: process.env.HD_E2E_TRACE === 'off' ? 'off' : 'retain-on-failure', launchOptions },
  webServer: process.env.HD_BASE_URL
    ? undefined
    : { command: 'npm run preview', url: `${BASE}/api/health`, reuseExistingServer: true, timeout: 120_000, stdout: 'ignore' },
  projects: [
    {
      name: 'e2e',
      testMatch:
        /(flow|perf|swap-diff|hotspots|options|test-page|story|system|public-scan|house|wheel|lines|encoding|your-room|operations|copy-seo|mock1|mock2|mock3|mock4|mock5|mock6|mock7|mock8|mock9|mock10|mock11|mock12|mock13|mock22|mock23|mock24|mock25|mock26|mock27|mock28|mock31|mock33|mock34|mock35|mock36|mock37|mock43|mock45|mock48|mock49|mock53|mock55|mock57|mock59|mock65|mock66|whole-room|pdp|fb56|\/s16|\/s18|\/s19|\/s20|\/s21|\/s22|\/s23)\.spec\.ts/,
      use: { ...devices['Desktop Chrome'], launchOptions },
    },
    { name: 'a11y', testMatch: /a11y\.spec\.ts/, use: { ...devices['Desktop Chrome'], launchOptions } },
    // the evidence screenshots of a sprint (e2e/shots-*.spec.ts): only when asked for, with HD_SHOTS_DIR
    { name: 'evidence', testMatch: /shots-.*\.spec\.ts/, use: { ...devices['Desktop Chrome'], launchOptions } },
  ],
});
