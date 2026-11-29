# Arthur Zhuk — Chat with AI Arthur

A single-screen, zero-scroll personal page inspired by Bungie's *Marathon* graphic-realism aesthetic, built around Arthur's studio-lit 3D portrait and an always-ready **AI Arthur** conversation powered by **Gemini 4 Hydrogen** (`gemini-4-hydrogen`, medium thinking).

`/` is the whole site. `/portfolio` permanently redirects to `/`.

## Run locally

```sh
npm ci
npm run dev
```

Open http://localhost:3000 (or `npm run dev:vinext` for Cloudflare Workers Vite dev on port 3001).

## Deploy to Cloudflare Workers

```sh
npm run build:vinext
npx cf deploy
```

The `/api/generate` endpoint uses `GEMINI_API_KEY` (or `GOOGLE_GENERATIVE_AI_API_KEY`) read at request time — never exposed to the browser or committed to git. If missing, requests return an honest 503. See `.env.example` for optional settings (`GEMINI_MODEL`, `NEXT_PUBLIC_BOOKING_URL`, rate limits, Upstash Redis).

### Highlights

- **Single-viewport Marathon UI (`100dvh`)**: Void black, bone white, acid chartreuse (`#D2FF00`), cyber cyan / vermilion state signals, crisp Swiss-brutalist framing, and zero scrolling noise.
- **Interactive 3D portrait (`components/portrait-stage.tsx`)**: `public/models/arthur-head.glb` with crisp studio key + chartreuse rear rim lighting, window-level gaze tracking, conversational state reactions (`idle`, `listening`, `thinking`, `speaking`, `delighted`), drag-to-orbit + double-click reset, tap whispers, and subtle audio reactivity when playing *Arthur of Silver Lake*.
- **AI Arthur (`lib/chat/server.ts`)**: AI SDK 7 + `@ai-sdk/google` running `gemini-4-hydrogen` (`thinkingLevel: "medium"`) with strict Zod structured output streaming, role-fit prompt composition, follow-ups, cancel/retry/reset, inline résumé preview, and Cloudflare-aware IP rate limiting (`cf-connecting-ip`).

### Validation

```sh
npm test
npm run build
npx cf deploy --dry-run
npx tsx scripts/verify-site.ts
```
