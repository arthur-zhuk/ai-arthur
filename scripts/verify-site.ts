import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";
import { simulateReadableStream } from "ai";
import { MockLanguageModelV4 } from "ai/test";
import { createChatHandler } from "../lib/chat/server";
import { answer } from "../tests/fixtures";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const review = path.join(root, "docs", "review");
const url = "http://127.0.0.1:3002";
const server = spawn(process.execPath, ["node_modules/next/dist/bin/next", "dev", "--port", "3002"], {
  cwd: root,
  stdio: ["ignore", "pipe", "pipe"],
});
server.stdout.on("data", () => {});
server.stderr.on("data", (chunk) => process.stderr.write(chunk));

async function waitForServer() {
  for (let attempt = 0; attempt < 90; attempt += 1) {
    try {
      const response = await fetch(url);
      if (response.ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error("Next.js did not start");
}

const model = new MockLanguageModelV4({
  doStream: async () => ({
    stream: simulateReadableStream({
      initialDelayInMs: 0,
      chunkDelayInMs: 0,
      chunks: [
        { type: "stream-start", warnings: [] },
        { type: "text-start", id: "text" },
        { type: "text-delta", id: "text", delta: JSON.stringify(answer) },
        { type: "text-end", id: "text" },
        {
          type: "finish",
          finishReason: { unified: "stop", raw: "stop" },
          usage: {
            inputTokens: { total: 100, noCache: 100, cacheRead: 0, cacheWrite: 0 },
            outputTokens: { total: 100, text: 100, reasoning: 0 },
          },
        },
      ],
    }),
  }),
});
const handler = createChatHandler({ model, hasApiKey: () => true });

async function main() {
  let browser;
  try {
    await mkdir(review, { recursive: true });
    await waitForServer();
    browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
    const pageErrors: string[] = [];
    page.on("pageerror", (error) => pageErrors.push(error.message));
    page.on("console", (message) => {
      if (message.type() === "error" || message.type() === "warning") {
        console.log(`BROWSER ${message.type()}: ${message.text()}`);
      }
    });
    await page.route("**/api/generate", async (route) => {
      const response = await handler(
        new Request("http://test.local/api/generate", {
          method: "POST",
          body: route.request().postData() ?? "",
        }),
      );
      await route.fulfill({
        status: response.status,
        headers: Object.fromEntries(response.headers),
        body: await response.text(),
      });
    });

    const portraitResponse = page.waitForResponse((response) =>
      response.url().endsWith("/models/arthur-head.glb"),
    );
    await page.goto(url, { waitUntil: "networkidle" });
    assert.equal((await portraitResponse).status(), 200);
    await page.locator(".portrait-stage canvas").waitFor();
    await page.locator(".chat-stage").waitFor();
    await page.waitForTimeout(1100);
    assert.match(await page.locator("h1").innerText(), /^chat with arthur\.$/i);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    assert.equal(await page.evaluate(() => document.documentElement.scrollHeight > innerHeight), false);
    await page.screenshot({ path: path.join(review, "site-desktop.png"), fullPage: false });

    const input = page.getByRole("textbox", { name: "Ask Arthur a question" });
    await input.focus();
    assert.equal(await page.locator(".portrait-stage").getAttribute("data-portrait-phase"), "listening");

    await page.getByRole("button", { name: /Current work/ }).click();
    await page.locator(".bubble-assistant").getByText(/55%/).waitFor();
    await page.waitForTimeout(300);
    assert.equal(await page.locator(".bubble-user").count(), 1);
    assert.equal(await page.locator(".portrait-stage").getAttribute("data-portrait-phase"), "delighted");
    await page.screenshot({ path: path.join(review, "site-chat-response.png") });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(url, { waitUntil: "networkidle" });
    await page.locator(".portrait-stage canvas").waitFor();
    await page.waitForTimeout(900);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.screenshot({ path: path.join(review, "site-mobile-top.png") });
    assert.deepEqual(pageErrors, []);

    const browserTestExit = await new Promise<number | null>((resolve, reject) => {
      const child = spawn(
        process.execPath,
        ["node_modules/tsx/dist/cli.mjs", "--test", "--test-concurrency=1", "tests/browser/chat.test.ts"],
        {
          cwd: root,
          env: { ...process.env, CHAT_TEST_URL: url },
          stdio: "inherit",
        },
      );
      child.on("error", reject);
      child.on("exit", resolve);
    });
    assert.equal(browserTestExit, 0, "Standalone chat browser tests must pass");
    console.log("PASS: Single-screen 3D portrait, chat states, desktop/mobile layouts, and zero page errors");
  } finally {
    if (browser) await browser.close();
    server.kill("SIGTERM");
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
