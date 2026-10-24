import assert from "node:assert/strict";
import { test } from "node:test";
import { resolvePortraitPhase } from "../lib/portrait-state";

const idle = {
  status: "ready" as const,
  inputFocused: false,
  hasInput: false,
  hasError: false,
  hasCompleteAnswer: false,
};

test("portrait starts present and listens when the composer is active", () => {
  assert.equal(resolvePortraitPhase(idle), "idle");
  assert.equal(resolvePortraitPhase({ ...idle, inputFocused: true }), "listening");
  assert.equal(resolvePortraitPhase({ ...idle, hasInput: true }), "listening");
});

test("generation states take priority over composer and previous answers", () => {
  const active = { ...idle, inputFocused: true, hasInput: true, hasCompleteAnswer: true };
  assert.equal(resolvePortraitPhase({ ...active, status: "submitted" }), "thinking");
  assert.equal(resolvePortraitPhase({ ...active, status: "streaming" }), "speaking");
});

test("a completed answer lands delighted until the visitor starts typing", () => {
  const answered = { ...idle, inputFocused: true, hasCompleteAnswer: true };
  assert.equal(resolvePortraitPhase(answered), "delighted");
  assert.equal(resolvePortraitPhase({ ...answered, hasInput: true }), "listening");
});

test("errors are visible and a new submission recovers the performance", () => {
  assert.equal(resolvePortraitPhase({ ...idle, hasError: true }), "error");
  assert.equal(resolvePortraitPhase({ ...idle, status: "error" }), "error");
  assert.equal(
    resolvePortraitPhase({ ...idle, status: "submitted", hasError: true }),
    "thinking",
  );
});
