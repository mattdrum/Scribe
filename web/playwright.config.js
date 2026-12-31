import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./smoke",
  timeout: 60000,
  globalTimeout: 12 * 60 * 1000,
  workers: 1,
  reporter: process.env.GITHUB_ACTIONS ? [["dot"], ["github"]] : "line",
  use: {
    baseURL: "http://127.0.0.1:4173",
    storageState: {
      cookies: [],
      origins: [{
        origin: "http://127.0.0.1:4173",
        localStorage: [{ name: "scribe.station.v1", value: "{}" }],
      }],
    },
    actionTimeout: 15000,
    navigationTimeout: 30000,
    launchOptions: {
      timeout: 60000,
      args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-features=FileSystemAccessAPI,FileSystemAccessLocal"],
    },
  },
  webServer: [{
    command: "python3 -u -m http.server 4173 --bind 127.0.0.1 -d dist",
    url: "http://127.0.0.1:4173",
    reuseExistingServer: !process.env.CI,
    timeout: 20000,
    stdout: "ignore",
    // The Python server logs every request here. Keep CI logs small enough to read.
    stderr: process.env.GITHUB_ACTIONS ? "ignore" : "pipe",
  }, {
    command: "python3 -u -m http.server 4187 --bind 127.0.0.1 -d ../app/web",
    url: "http://127.0.0.1:4187",
    reuseExistingServer: !process.env.CI,
    timeout: 20000,
  }],
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
