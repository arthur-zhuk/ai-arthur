"use client";

import {
  Component,
  memo,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport } from "ai";
import { JSONUIProvider, Renderer } from "@json-render/react";
import { ArrowUp, ArrowUpRight, ClipboardPaste, RotateCcw, Square } from "lucide-react";
import { componentRegistry } from "@/components/json-components";
import {
  answerDataSchema,
  answerTree,
  getAnswer,
  getMessageText,
  MAX_INPUT_LENGTH,
  MAX_QUESTIONS,
  type ProfileMessage,
} from "@/lib/chat/schema";
import { resolvePortraitPhase, type PortraitConversationState } from "@/lib/portrait-state";

const transport = new DefaultChatTransport<ProfileMessage>({ api: "/api/generate" });
const dataPartSchemas = { answer: answerDataSchema };

const JOB_FIT_PREFIX =
  "Here is a job description. How well does Arthur fit, and where are the gaps?\n\n";

const quickPrompts: {
  code: string;
  label: string;
  prompt: string;
  compose?: boolean;
}[] = [
  {
    code: "01",
    label: "Current work at Anduril",
    prompt: "Tell me about Arthur's current work at Anduril and his most recent roles.",
  },
  {
    code: "02",
    label: "Backend & systems depth",
    prompt: "What are Arthur's strongest backend, systems, and frontend skills?",
  },
  {
    code: "03",
    label: "Career highlights",
    prompt: "Walk me through the biggest highlights and impact from Arthur's career.",
  },
  {
    code: "04",
    label: "Match me to a role",
    prompt: JOB_FIT_PREFIX,
    compose: true,
  },
];

class RenderErrorBoundary extends Component<{ children: ReactNode }> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return <p className="jr-text jr-text-muted">This answer could not be displayed.</p>;
    }
    return this.props.children;
  }
}

function ThinkingSkeleton() {
  return (
    <div className="thinking-skeleton" role="status" aria-label="Preparing an answer">
      <span />
      <span />
      <span />
    </div>
  );
}

const ChatMessageItem = memo(function ChatMessageItem({
  message,
  streaming,
}: {
  message: ProfileMessage;
  streaming: boolean;
}) {
  const data = getAnswer(message);
  const tree = useMemo(() => (data ? answerTree(data.answer) : undefined), [data]);

  if (message.role === "user") {
    return (
      <div className="chat-message chat-message-user">
        <div className="bubble bubble-user">{getMessageText(message)}</div>
      </div>
    );
  }

  return (
    <div className="chat-message chat-message-assistant">
      <div className="bubble bubble-assistant">
        {tree ? (
          <RenderErrorBoundary>
            <Renderer spec={tree} registry={componentRegistry} />
          </RenderErrorBoundary>
        ) : streaming ? (
          <ThinkingSkeleton />
        ) : (
          <p className="jr-text jr-text-muted">No complete answer yet.</p>
        )}
      </div>
    </div>
  );
});

export default function ChatPanel({
  enabled = true,
  onConversationChange,
}: {
  enabled?: boolean;
  onConversationChange?: (state: PortraitConversationState) => void;
}) {
  const [input, setInput] = useState("");
  const [inputFocused, setInputFocused] = useState(false);
  const threadRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const followScroll = useRef(true);
  const inFlight = useRef(false);

  const {
    messages,
    setMessages,
    sendMessage,
    regenerate,
    stop,
    clearError,
    status,
    error,
  } = useChat<ProfileMessage>({ transport, dataPartSchemas });

  const busy = status === "submitted" || status === "streaming";
  const questionCount = messages.filter((message) => message.role === "user").length;
  const replyCount = messages.filter(
    (message) => message.role === "assistant" && getAnswer(message)?.complete,
  ).length;
  const isLocked = questionCount >= MAX_QUESTIONS;
  const remaining = MAX_QUESTIONS - questionCount;
  const lastMessage = messages.at(-1);
  const lastAnswer = lastMessage?.role === "assistant" ? getAnswer(lastMessage) : undefined;
  const hasCompleteAnswer = Boolean(lastAnswer?.complete);

  const portraitPhase = resolvePortraitPhase({
    status,
    inputFocused,
    hasInput: input.trim().length > 0,
    hasError: Boolean(error),
    hasCompleteAnswer,
  });

  const followUps =
    !busy && !error && lastAnswer?.complete
      ? lastAnswer.answer.followUps.slice(0, 2)
      : [];

  const canRetry =
    !busy &&
    messages.some((message) => message.role === "user") &&
    (Boolean(error) ||
      (lastMessage?.role === "assistant" && !lastAnswer?.complete) ||
      lastMessage?.role === "user");

  useEffect(() => {
    onConversationChange?.({ phase: portraitPhase, turnCount: questionCount, replyCount });
  }, [onConversationChange, portraitPhase, questionCount, replyCount]);

  useEffect(() => {
    const textarea = inputRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 132)}px`;
  }, [input]);

  useEffect(() => {
    if (!busy) inFlight.current = false;
  }, [busy]);

  useEffect(() => {
    const thread = threadRef.current;
    if (!thread) return;
    if (messages.length === 0) {
      thread.scrollTo({ top: 0 });
      return;
    }
    if (!followScroll.current) return;
    const frame = requestAnimationFrame(() => {
      thread.scrollTo({ top: thread.scrollHeight, behavior: "auto" });
    });
    return () => cancelAnimationFrame(frame);
  }, [messages, busy, error, followUps.length]);

  useEffect(
    () => () => {
      void stop();
    },
    [stop],
  );

  const sendPrompt = useCallback(
    (text: string) => {
      const value = text.trim();
      if (
        !value ||
        value.length > MAX_INPUT_LENGTH ||
        !enabled ||
        busy ||
        isLocked ||
        inFlight.current
      )
        return;
      inFlight.current = true;
      followScroll.current = true;
      clearError();
      setInput("");
      void sendMessage({ text: value }).finally(() => {
        inFlight.current = false;
      });
    },
    [busy, clearError, enabled, isLocked, sendMessage],
  );

  const composeJobFit = () => {
    setInput(JOB_FIT_PREFIX);
    requestAnimationFrame(() => {
      const textarea = inputRef.current;
      if (!textarea) return;
      textarea.focus();
      textarea.setSelectionRange(JOB_FIT_PREFIX.length, JOB_FIT_PREFIX.length);
    });
  };

  const reset = async () => {
    await stop();
    clearError();
    setMessages([]);
    setInput("");
    inFlight.current = false;
    followScroll.current = true;
  };

  const retry = () => {
    if (busy || inFlight.current || !enabled) return;
    inFlight.current = true;
    followScroll.current = true;
    clearError();
    void regenerate().finally(() => {
      inFlight.current = false;
    });
  };

  const isEmpty = messages.length === 0;

  return (
    <section
      className={`chat-stage ${isEmpty ? "is-welcome" : "is-active"}`}
      aria-label="Chat with AI Arthur"
    >
      {!isEmpty ? (
        <div className="thread-bar">
          <span className="thread-label">
            <i aria-hidden="true" /> COMMS // LIVE THREAD
          </span>
          <button
            className="reset-button"
            type="button"
            onClick={() => void reset()}
            aria-label="Start a new conversation"
            title="Start over"
          >
            <RotateCcw size={12} strokeWidth={2} />
            <span>NEW SESSION</span>
          </button>
        </div>
      ) : null}

      {!enabled ? (
        <p className="chat-setup-note">
          AI chat is disabled in this static preview. Reach out directly at{" "}
          <a href="mailto:arthurzhuk@gmail.com">arthurzhuk@gmail.com</a>.
        </p>
      ) : null}

      <div
        className="chat-thread"
        ref={threadRef}
        onScroll={() => {
          const thread = threadRef.current;
          if (thread) {
            followScroll.current =
              thread.scrollHeight - thread.scrollTop - thread.clientHeight < 120;
          }
        }}
      >
        {isEmpty ? (
          <div className="chat-welcome">
            <p className="welcome-kicker">
              <span className="kicker-dot" aria-hidden="true" />
              DIRECT UPLINK // AI DOUBLE
            </p>
            <h1 id="hero-title">
              CHAT WITH <span>ARTHUR.</span>
            </h1>
            <p className="welcome-lead">
              Senior Software Engineer at Anduril. Complex systems, human experiences — skip the
              résumé scroll and ask about my work, my stack, or paste a role for an honest fit.
            </p>
            <div className="starter-grid" role="group" aria-label="Suggested questions">
              {quickPrompts.map((item) => (
                <button
                  key={item.label}
                  className="starter-card"
                  type="button"
                  disabled={busy || !enabled}
                  onClick={() => (item.compose ? composeJobFit() : sendPrompt(item.prompt))}
                >
                  <span className="starter-code">{item.code}</span>
                  <span className="starter-text">{item.label}</span>
                  {item.compose ? (
                    <ClipboardPaste size={14} aria-hidden="true" />
                  ) : (
                    <ArrowUpRight size={14} aria-hidden="true" />
                  )}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <JSONUIProvider registry={componentRegistry}>
            {messages.map((message) => (
              <ChatMessageItem
                key={message.id}
                message={message}
                streaming={busy && message.id === lastMessage?.id}
              />
            ))}

            {busy && lastMessage?.role !== "assistant" ? (
              <div className="chat-message chat-message-assistant">
                <div className="bubble bubble-assistant">
                  <ThinkingSkeleton />
                </div>
              </div>
            ) : null}

            {error ? (
              <div className="chat-error" role="alert">
                <strong>SIGNAL INTERRUPTED</strong>
                <span>{error.message}</span>
              </div>
            ) : null}

            {canRetry ? (
              <button
                className="chip chat-retry"
                type="button"
                disabled={!enabled}
                onClick={retry}
              >
                Retry response
              </button>
            ) : null}

            {followUps.length > 0 ? (
              <div className="followup-row">
                <p className="followup-label">NEXT QUERIES</p>
                <div className="chip-row">
                  {followUps.map((prompt) => (
                    <button
                      className="chip"
                      key={prompt}
                      type="button"
                      disabled={!enabled || isLocked}
                      onClick={() => sendPrompt(prompt)}
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            {isLocked && !busy ? (
              <div className="followup-row">
                <p className="followup-label">
                  SESSION LIMIT REACHED. REACH OUT DIRECTLY.
                </p>
              </div>
            ) : null}
          </JSONUIProvider>
        )}
      </div>

      <div className="chat-composer-wrap">
        <form
          className="chat-input"
          onSubmit={(event) => {
            event.preventDefault();
            sendPrompt(input);
          }}
        >
          <label htmlFor="chat-question" className="sr-only">
            Ask Arthur a question
          </label>
          <textarea
            id="chat-question"
            ref={inputRef}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onFocus={() => setInputFocused(true)}
            onBlur={() => setInputFocused(false)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                sendPrompt(input);
              }
            }}
            placeholder={enabled ? "Ask Arthur anything…" : "Chat unavailable in preview"}
            rows={1}
            maxLength={MAX_INPUT_LENGTH}
            disabled={isLocked || !enabled}
          />
          {busy ? (
            <button
              type="button"
              className="send-button is-stop"
              onClick={() => void stop()}
              aria-label="Stop response"
              title="Stop response"
            >
              <Square aria-hidden="true" size={14} fill="currentColor" />
            </button>
          ) : (
            <button
              type="submit"
              className="send-button"
              disabled={!input.trim() || isLocked || !enabled}
              aria-label="Send message"
              title="Send message"
            >
              <ArrowUp aria-hidden="true" size={18} strokeWidth={2.4} />
            </button>
          )}
          {remaining <= 5 ? (
            <p className="chat-counter">{remaining} questions remaining</p>
          ) : null}
          {input.length >= MAX_INPUT_LENGTH - 500 ? (
            <p className="chat-counter chat-length" role="status">
              {input.length.toLocaleString()} / {MAX_INPUT_LENGTH.toLocaleString()} characters
            </p>
          ) : null}
        </form>
        <p className="chat-disclosure">
          AI ARTHUR // GROUNDED IN PUBLIC PROFILE — NOT ARTHUR HIMSELF
        </p>
      </div>
    </section>
  );
}
