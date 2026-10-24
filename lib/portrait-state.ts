export type PortraitPhase =
  | "idle"
  | "listening"
  | "thinking"
  | "speaking"
  | "delighted"
  | "error";

export type PortraitConversationState = {
  phase: PortraitPhase;
  turnCount: number;
  replyCount: number;
};

export const initialPortraitConversation: PortraitConversationState = {
  phase: "idle",
  turnCount: 0,
  replyCount: 0,
};

export function resolvePortraitPhase({
  status,
  inputFocused,
  hasInput,
  hasError,
  hasCompleteAnswer,
}: {
  status: "ready" | "submitted" | "streaming" | "error";
  inputFocused: boolean;
  hasInput: boolean;
  hasError: boolean;
  hasCompleteAnswer: boolean;
}): PortraitPhase {
  if (status === "submitted") return "thinking";
  if (status === "streaming") return "speaking";
  if (hasError || status === "error") return "error";
  if (hasInput) return "listening";
  if (hasCompleteAnswer) return "delighted";
  if (inputFocused) return "listening";
  return "idle";
}
