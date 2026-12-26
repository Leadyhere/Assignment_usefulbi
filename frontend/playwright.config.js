import { defineConfig } from "@playwright/test";
const apiPort = process.env.PW_API_PORT || "8000";
const webPort = process.env.PW_WEB_PORT || "5173";
const python = process.env.PW_PYTHON || (process.platform === "win32" ? ".venv\\Scripts\\python.exe" : "python");
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 60000,
  expect: { timeout: 10000 },
  retries: 0,
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: `http://127.0.0.1:${webPort}`,
    viewport: { width: 1280, height: 900 },
    ...(process.env.CI ? {} : { channel: "chrome" }),
  },
  reporter: [["list"], ["junit", { outputFile: "test-results/browser.xml" }]],
  webServer: [
    {
      command: `${python} -m uvicorn backend.main:app --host 127.0.0.1 --port ${apiPort}`,
      cwd: "..",
      url: `http://127.0.0.1:${apiPort}/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 60000,
    },
    {
      command: `npm run dev -- --strictPort --port ${webPort}`,
      url: `http://127.0.0.1:${webPort}`,
      reuseExistingServer: !process.env.CI,
      timeout: 60000,
    },
  ],
});
