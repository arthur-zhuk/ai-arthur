"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { ArrowUpRight, Music2, Pause } from "lucide-react";
import { profileData } from "@/lib/profile-data";
import { audioManager } from "@/lib/audio-manager";
import { initialPortraitConversation } from "@/lib/portrait-state";
import ChatPanel from "@/components/chat-panel";
import type { RunnerTheme } from "@/components/portrait-stage";

const PortraitStage = dynamic(() => import("@/components/portrait-stage"), {
  ssr: false,
});

const currentRole = profileData.experience[0];
const { booking, email, github, linkedin } = profileData.contact;

const themes: { id: RunnerTheme; label: string }[] = [
  { id: "acid", label: "ACID" },
  { id: "cyan", label: "CYAN" },
  { id: "vermilion", label: "VERMILION" },
];

export default function PersonalPage({ chatReady }: { chatReady: boolean }) {
  const [conversation, setConversation] = useState(initialPortraitConversation);
  const [playing, setPlaying] = useState(false);
  const [theme, setTheme] = useState<RunnerTheme>("acid");

  useEffect(() => audioManager.subscribe((state) => setPlaying(state === "playing")), []);

  return (
    <div className="studio-shell" data-theme={theme}>
      <a className="skip-link" href="#chat-question">
        Jump to chat
      </a>

      <header className="studio-header">
        <div className="brand-group">
          <a className="wordmark" href="/" aria-label="Arthur Zhuk home">
            AZ
          </a>
          <span className="hazard-chip" aria-hidden="true" />
          <span className="brand-meta">
            <strong>{profileData.name}</strong>
            <span>// {currentRole.company}</span>
          </span>
        </div>

        <nav className="utility-links" aria-label="Links">
          <div className="theme-switcher" role="group" aria-label="Marathon colorway">
            {themes.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`theme-swatch swatch-${item.id} ${theme === item.id ? "is-active" : ""}`}
                onClick={() => setTheme(item.id)}
                aria-label={`Switch to ${item.label} colorway`}
                aria-pressed={theme === item.id}
                title={`${item.label} colorway`}
              />
            ))}
          </div>
          <button
            type="button"
            className={`music-toggle ${playing ? "is-playing" : ""}`}
            onClick={() => void audioManager.toggle()}
            aria-label={playing ? "Pause Arthur of Silver Lake" : "Play Arthur of Silver Lake"}
            title={playing ? "Pause Arthur of Silver Lake" : "Play Arthur of Silver Lake"}
          >
            {playing ? <Pause size={12} /> : <Music2 size={12} />}
            <span className="music-label">SILVER LAKE</span>
          </button>
          <a href="/arthur-zhuk-resume.pdf" target="_blank" rel="noreferrer">
            RÉSUMÉ
          </a>
          <a href={github} target="_blank" rel="noreferrer">
            GITHUB
          </a>
          <a href={linkedin} target="_blank" rel="noreferrer">
            LINKEDIN
          </a>
          <a
            className="contact-pill"
            href={booking ?? `mailto:${email}`}
            target={booking ? "_blank" : undefined}
            rel={booking ? "noreferrer" : undefined}
          >
            {booking ? "BOOK CALL" : "EMAIL"}
            <ArrowUpRight size={13} strokeWidth={2.2} />
          </a>
        </nav>
      </header>

      <main className="studio-main" id="main">
        <div className="studio-portrait">
          <PortraitStage conversation={conversation} theme={theme} />
        </div>
        <div className="studio-chat" id="chat">
          <ChatPanel enabled={chatReady} onConversationChange={setConversation} />
        </div>
      </main>

      <footer className="telemetry-rail" aria-hidden="true">
        <div className="telemetry-left">
          <span className="telemetry-tag">RUNNER // AZ-01</span>
          <span>SECTOR: {currentRole.company.toUpperCase()}</span>
          <span className="telemetry-hide-sm">SHELL: SYNTHETIC BUST</span>
        </div>
        <div className="telemetry-right">
          <span className="telemetry-hide-sm">MODEL: GEMINI-4-HYDROGEN</span>
          <span className="telemetry-live">
            <i /> UPLINK ONLINE
          </span>
        </div>
      </footer>
    </div>
  );
}
