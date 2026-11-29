# Arthur Zhuk — Chat with AI Arthur

A single-screen, zero-scroll personal page built around Arthur's studio-lit 3D portrait and an always-ready **AI Arthur** conversation.

`/` is the whole site. `/portfolio` permanently redirects to `/`.

## Run locally

```sh
npm ci
npm run dev
```

Open http://localhost:3000.

## Production build

```sh
npm run build
npm start
```

The `/api/generate` endpoint uses the server-side `OPENAI_API_KEY` environment variable (see `.env.example`). If credentials are missing, requests return an honest 503.

### Highlights

- **Single-viewport studio (`100dvh`)**: Zero scrolling portfolio noise — just Arthur's interactive 3D portrait (`public/models/arthur-head.glb`) paired directly with the chat.
- **Living portrait (`components/portrait-stage.tsx`)**: Warm studio lighting harmonized with the obsidian-and-gold palette, window-level subtle gaze tracking, conversational state reactions (`idle`, `listening`, `thinking`, `speaking`, `delighted`), drag-to-orbit with double-click/reset, tap-to-nod whispers, and subtle audio-reactive lighting when playing *Arthur of Silver Lake*.
- **AI Arthur (`components/chat-panel.tsx` + `lib/chat/server.ts`)**: AI SDK 7 + OpenAI Responses API with structured output streaming, role-fit prompt composition, follow-ups, cancel/retry/reset, inline résumé PDF preview, and per-visitor + site-wide rate limiting (`lib/chat/rate-limit.ts`).

### Validation

```sh
npm test
npm run build
npx tsx scripts/verify-site.ts
```

## Editing content

| To change | Edit |
| --- | --- |
| Career facts, links, skills, interests (what AI Arthur knows) | `lib/profile-data.ts` |
| Add a "Book a call" link in the header & AI responses | set `NEXT_PUBLIC_BOOKING_URL` |
| Layout and styling | `app/globals.css` |
| 3D portrait lighting & behavior | `components/portrait-stage.tsx` |
