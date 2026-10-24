import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { test } from "node:test";
import { chromium } from "playwright";
import { simulateReadableStream } from "ai";
import { MockLanguageModelV4 } from "ai/test";
import { createChatHandler } from "../../lib/chat/server";
import { answer } from "../fixtures";

const url = process.env.CHAT_TEST_URL ?? "http://127.0.0.1:3002";

test(
  "portrait listens, thinks, responds, lands, and accepts a nudge",
  { timeout: 120_000 },
  async () => {
    const review = process.env.PORTRAIT_REVIEW_DIR;
    if (review) await mkdir(review, { recursive: true });
    const browser = await chromium.launch({
      executablePath:
        process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ??
        (existsSync("/usr/bin/chromium") ? "/usr/bin/chromium" : undefined),
    });
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
    const pageErrors: string[] = [];
    page.on("pageerror", (error) => pageErrors.push(error.message));
    const payload = JSON.stringify(answer);
    const splitAt = Math.floor(payload.length * 0.45);
    const model = new MockLanguageModelV4({
      doStream: async () => ({
        stream: simulateReadableStream({
          initialDelayInMs: 120,
          chunkDelayInMs: 240,
          chunks: [
            { type: "stream-start", warnings: [] },
            { type: "text-start", id: "text" },
            { type: "text-delta", id: "text", delta: payload.slice(0, splitAt) },
            { type: "text-delta", id: "text", delta: payload.slice(splitAt) },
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
    const response = await handler(
      new Request("http://test.local/api/generate", {
        method: "POST",
        body: JSON.stringify({
          messages: [{ role: "user", parts: [{ type: "text", text: "What did Arthur do at Insight Rx?" }] }],
        }),
      }),
    );
    const streamFixture = {
      body: await response.text(),
      headers: Object.fromEntries(response.headers),
      status: response.status,
    };
    try {
      await page.addInitScript((fixture) => {
        const nativeFetch = window.fetch.bind(window);
        window.fetch = async (input, init) => {
          const requestUrl = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
          if (requestUrl.includes("/api/generate")) {
            await new Promise<void>((resolve) => {
              (window as unknown as { __releasePortraitStream: () => void }).__releasePortraitStream = resolve;
            });
            const encoder = new TextEncoder();
            const stream = new ReadableStream<Uint8Array>({
              async start(controller) {
                const size = Math.ceil(fixture.body.length / 14);
                for (let offset = 0; offset < fixture.body.length; offset += size) {
                  controller.enqueue(encoder.encode(fixture.body.slice(offset, offset + size)));
                  await new Promise((resolve) => setTimeout(resolve, 100));
                }
                controller.close();
              },
            });
            return new Response(stream, { status: fixture.status, headers: fixture.headers });
          }
          return nativeFetch(input, init);
        };
      }, streamFixture);
      await page.goto(url, { waitUntil: "networkidle" });
      const stage = page.locator(".portrait-stage");
      await stage.waitFor();
      await page.locator(".portrait-stage canvas").waitFor();
      assert.equal(await stage.getAttribute("data-portrait-phase"), "idle");

      await page.getByRole("button", { name: "Nudge Arthur" }).click();
      await page.locator(".portrait-whisper").waitFor();
      assert.match(await page.locator(".portrait-whisper").innerText(), /résumé/);

      const input = page.getByRole("textbox", { name: "Ask Arthur a question" });
      await input.fill("What did Arthur do at Insight Rx?");
      await page.locator('.portrait-stage[data-portrait-phase="listening"]').waitFor();
      assert.equal(await stage.getAttribute("data-portrait-phase"), "listening");
      if (review) await page.screenshot({ path: path.join(review, "portrait-listening.png") });

      await input.press("Enter");
      await page.locator('.portrait-stage[data-portrait-phase="thinking"]').waitFor();
      assert.equal(await stage.getAttribute("data-portrait-phase"), "thinking");
      if (review) await page.screenshot({ path: path.join(review, "portrait-thinking.png") });
      await page.evaluate(() => {
        (window as unknown as { __releasePortraitStream: () => void }).__releasePortraitStream();
      });

      await page.locator('.portrait-stage[data-portrait-phase="speaking"]').waitFor();
      assert.equal(await stage.getAttribute("data-portrait-phase"), "speaking");
      if (review) await page.screenshot({ path: path.join(review, "portrait-speaking.png") });
      await page.locator(".bubble-assistant").getByText(/55%/).waitFor();
      await page.locator('.portrait-stage[data-portrait-phase="delighted"]').waitFor();
      assert.equal(await stage.getAttribute("data-portrait-phase"), "delighted");
      if (review) await page.screenshot({ path: path.join(review, "portrait-delighted.png") });

      await page.setViewportSize({ width: 390, height: 844 });
      await page.locator(".immersive-portrait").scrollIntoViewIfNeeded();
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),
        false,
      );
      const nudgeBounds = await page.getByRole("button", { name: "Nudge Arthur" }).boundingBox();
      assert.ok(nudgeBounds && nudgeBounds.x >= 0 && nudgeBounds.x + nudgeBounds.width <= 390);
      if (review) await page.screenshot({ path: path.join(review, "portrait-mobile-delighted.png") });

      await page.emulateMedia({ reducedMotion: "reduce" });
      assert.equal(
        await page.locator(".portrait-orbit").first().evaluate((element) => getComputedStyle(element).animationName),
        "none",
      );
      assert.deepEqual(pageErrors, []);
    } finally {
      await browser.close();
    }
  },
);
