import { defineConfig } from "@playwright/test"
export default defineConfig({
  testDir: "./tests", testMatch: "**/*.spec.ts", timeout: 120000,
  use: { baseURL: process.env.WEB_ORIGIN || "http://localhost:3000", trace: "off" },
  expect: { timeout: 20000 }, workers: 1
})
