"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { Music2, Pause } from "lucide-react";
import { profileData } from "@/lib/profile-data";
import { audioManager } from "@/lib/audio-manager";
import { initialPortraitConversation } from "@/lib/portrait-state";
import ChatPanel from "@/components/chat-panel";

const PortraitStage = dynamic(() => import("@/components/portrait-stage"), {
  ssr: false,
});

const currentRole = profileData.experience[0];
const { booking, email, github, linkedin } = profileData.contact;

export default function PersonalPage({ chatReady }: { chatReady: boolean }) {
  const [conversation, setConversation] = useState(initialPortraitConversation);
  const [playing, setPlaying] = useState(false);

  useEffect(() => audioManager.subscribe((state) => setPlaying(state === "playing")), []);

  return (
    <div className="studio-shell">
      <a className="skip-link" href="#chat-question">
        Jump to chat
      </a>

      <header className="studio-header">
        <div className="brand-group">
          <a className="wordmark" href="/" aria-label="Arthur Zhuk home">
            az<span aria-hidden="true">✷</span>
          </a>
          <span className="brand-divider" aria-hidden="true" />
          <span className="brand-meta">
            <strong>{profileData.name}</strong>
            <span>{currentRole.company}</span>
          </span>
        </div>

        <nav className="utility-links" aria-label="Links">
          <button
            type="button"
            className={`music-toggle ${playing ? "is-playing" : ""}`}
            onClick={() => void audioManager.toggle()}
            aria-label={playing ? "Pause Arthur of Silver Lake" : "Play Arthur of Silver Lake"}
            title={playing ? "Pause Arthur of Silver Lake" : "Play Arthur of Silver Lake"}
          >
            {playing ? <Pause size={13} /> : <Music2 size={13} />}
            <span className="music-label">Silver Lake</span>
          </button>
          <a href="/arthur-zhuk-resume.pdf" target="_blank" rel="noreferrer">
            Résumé
          </a>
          <a href={github} target="_blank" rel="noreferrer">
            GitHub
          </a>
          <a href={linkedin} target="_blank" rel="noreferrer">
            LinkedIn
          </a>
          <a
            className="contact-pill"
            href={booking ?? `mailto:${email}`}
            target={booking ? "_blank" : undefined}
            rel={booking ? "noreferrer" : undefined}
          >
            {booking ? "Book a call" : "Email"}
          </a>
        </nav>
      </header>

      <main className="studio-main" id="main">
        <div className="studio-portrait">
          <PortraitStage conversation={conversation} />
        </div>
        <div className="studio-chat" id="chat">
          <ChatPanel enabled={chatReady} onConversationChange={setConversation} />
        </div>
      </main>
    </div>
  );
}
