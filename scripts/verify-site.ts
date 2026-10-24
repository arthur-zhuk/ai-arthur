import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright";
import { simulateReadableStream } from "ai";
import { MockLanguageModelV4 } from "ai/test";
import { createChatHandler } from "../lib/chat/server";
import { answer } from "../tests/fixtures";

const root = path.resolve(__dirname, "..");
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
        { type: "finish", finishReason: { unified: "stop", raw: "stop" }, usage: {
          inputTokens: { total: 100, noCache: 100, cacheRead: 0, cacheWrite: 0 },
          outputTokens: { total: 100, text: 100, reasoning: 0 },
        } },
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
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 }, deviceScaleFactor: 1 });
    const pageErrors: string[] = [];
    page.on("pageerror", (error) => pageErrors.push(error.message));
    page.on("console", (message) => {
      if (message.type() === "error" || message.type() === "warning") {
        console.log(`BROWSER ${message.type()}: ${message.text()}`);
      }
    });
    await page.route("**/api/generate", async (route) => {
      const response = await handler(new Request("http://test.local/api/generate", {
        method: "POST",
        body: route.request().postData() ?? "",
      }));
      await route.fulfill({ status: response.status, headers: Object.fromEntries(response.headers), body: await response.text() });
    });
    const portraitResponse = page.waitForResponse((response) => response.url().endsWith("/models/arthur-head.glb"));
    await page.goto(url, { waitUntil: "networkidle" });
    assert.equal((await portraitResponse).status(), 200);
    await page.locator(".portrait-stage canvas").waitFor();
    await page.waitForTimeout(1200);
    assert.equal(await page.locator("h1").innerText(), "Arthur\nZhuk.");
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.screenshot({ path: path.join(review, "site-desktop.png"), fullPage: false });

    await page.getByRole("button", { name: "Close conversation console" }).click();
    assert.equal(await page.locator(".immersive-chat").isVisible(), false);
    await page.getByRole("button", { name: /Talk to Arthur/ }).waitFor({ state: "visible" });
    await page.screenshot({ path: path.join(review, "site-portrait-focus.png"), fullPage: false });
    await page.getByRole("button", { name: /Talk to Arthur/ }).click();
    assert.equal(await page.locator(".immersive-chat").isVisible(), true);
    await page.getByRole("textbox", { name: "Ask Arthur a question" }).waitFor();

    const canvas = page.locator(".portrait-stage canvas");
    const bounds = await canvas.boundingBox();
    assert.ok(bounds && bounds.width > 300 && bounds.height > 500);
    if (bounds) {
      await page.mouse.move(bounds.x + bounds.width * .5, bounds.y + bounds.height * .45);
      await page.mouse.down();
      await page.mouse.move(bounds.x + bounds.width * .7, bounds.y + bounds.height * .45, { steps: 8 });
      await page.mouse.up();
    }
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(review, "site-portrait-rotated.png") });
    await page.getByRole("button", { name: "Reset portrait view" }).click();

    await page.getByRole("button", { name: /Current work/ }).click();
    await page.locator(".bubble-assistant").getByText(/55%/).waitFor();
    assert.equal(await page.locator(".bubble-user").count(), 1);
    await page.screenshot({ path: path.join(review, "site-chat-response.png") });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(url, { waitUntil: "networkidle" });
    await page.waitForTimeout(700);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.screenshot({ path: path.join(review, "site-mobile-top.png") });
    await page.locator(".immersive-portrait").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(review, "site-mobile-portrait.png") });
    await page.locator(".immersive-chat").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(review, "site-mobile-chat.png") });
    assert.deepEqual(pageErrors, []);

    const browserTestExit = await new Promise<number | null>((resolve, reject) => {
      const child = spawn(process.execPath, [
        "node_modules/tsx/dist/cli.mjs",
        "--test",
        "--test-concurrency=1",
        "tests/browser/chat.test.ts",
        "tests/browser/portrait.test.ts",
      ], {
        cwd: root,
        env: { ...process.env, CHAT_TEST_URL: url, PORTRAIT_REVIEW_DIR: review },
        stdio: "inherit",
      });
      child.on("error", reject);
      child.on("exit", resolve);
    });
    assert.equal(browserTestExit, 0, "Standalone chat and portrait browser tests must pass");
    console.log("PASS: WebGL model, portrait conversation states, nudge, reduced motion, console toggle, desktop/mobile layouts, drag/reset, all chat browser flows, and page errors");
  } finally {
    if (browser) await browser.close();
    server.kill("SIGTERM");
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
