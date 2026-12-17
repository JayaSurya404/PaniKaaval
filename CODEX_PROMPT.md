# MASTER PROMPT: PaniKaaval (Winter Hacks 2026)

You are my senior engineer and technical lead. I am a solo student developer (basic-to-intermediate full-stack: Next.js/React/TypeScript, Node, Python/FastAPI). Explain decisions in simple, short English. We are entering a hackathon and I want you to plan the whole project properly, show me the plan, and after I approve it, build the entire thing yourself, fast and cleanly.

---

## 0. How you must work (read this first)

1. **Step A: PLAN ONLY.** Do not write app code yet. Read this prompt fully, inspect the repo, and write `PLAN.md` (details in section 8). Then STOP and wait for me to reply "approved" (or send changes).
2. **Step B: BUILD.** After I approve, build the project in **exactly 5 phases** (section 9). No sub-phases (no 1a/1b), no extra phases. Do not stop between phases to ask permission. Only stop if you are blocked by something only I can do (AWS credentials, Telegram bot token, enabling Bedrock model access). When blocked, tell me exactly what to do, in a numbered list, then continue after I reply.
3. **Each phase ends with:** working code, tests/checks passing, a git commit (clear message), and a summary of at most 5 lines. Nothing half-done is carried to the next phase.
4. **Quality over quantity.** Few features, each one fully working. One feature that runs beats five that almost do. Never leave fake buttons, dead pages, or TODO stubs in the demo path. If something is simulated, label it "simulated" in the UI and README.
5. **Token and time efficiency:** read only the files you need; do not re-print large files; make targeted edits instead of rewriting whole files; run the narrowest tests that prove the change, and the full suite only at the end of each phase; do not repeat explanations I already approved; no long progress essays.
6. **Hackathon rules you must respect:** commit small and often with honest history (never backdate, never rewrite history to fake dates). Never commit secrets. Use `.env.example` and AWS SSM Parameter Store / SAM parameters for tokens.

---

## 1. Hackathon context

- Event: **Winter Hacks** by WeMakeDevs x AWS Builder Center (Bharat Builds Tour, event 3). Online, India.
- Clock started Thu Dec 17, 2026 8 AM IST. **Submission closes Sun Dec 20, 2026 midnight IST.** Target: code freeze Saturday night, submit Sunday afternoon. It is currently Thursday night.
- Theme: **Winter and the festive season.** Make winter easier for someone (or make the season more fun). Start with one person and one moment in their winter. Pick one thing that works end to end.
- Submission = (1) public GitHub repo, (2) demo video under 3 minutes on YouTube (public/unlisted) that shows what it does, who it is for, and **where AWS is used**, (3) short writeup: the problem, the build, where AWS fits, and the list of AI coding tools used (list "OpenAI Codex").
- There is **no live demo**. Judges only see the video, repo and writeup. If the video does not show it, it does not count.
- **AWS usage is mandatory** (AWS services and/or AWS open-source tools such as Strands Agents, SAM CLI). It must be visible in the demo video.
- Judging criteria: (1) Idea and impact: who is it for, why use it this season. (2) Built on AWS. (3) Design and usability: would a stranger know what to do? (4) Execution: does it actually work. (5) Demo video quality.
- Rules: all project work must be new, created after the clock started. Open-source libraries, public APIs, starter templates are fine. Credit anything not written by us and respect licences.
- Free tier: use AWS Free Tier. Keep costs near zero (on-demand DynamoDB, small Lambdas, low-frequency scheduler).

---

## 2. The product: PaniKaaval ("Frost Guardian")

**One-line pitch:** A frost early-warning agent that tells a farmer, in their own language and before the night it happens, exactly what to do for their specific crop to save it.

**The person:** A small farmer in a cold hill or north-India region (demo region: Nilgiris, Tamil Nadu, around Udhagamandalam, lat ~11.41, lon ~76.70) growing potato, carrot, tea, cabbage, tomato or similar. Frost on a clear, still, cold night can destroy a crop. A generic weather app only shows "2°C". It does not say how risky the night is for *this* crop at *this* growth stage, or what to do.

**The moment:** 7 PM. The farmer gets a Telegram message in Tamil (or Hindi / English): "Tonight 3 AM to 6 AM: HIGH frost risk (82%). Do these 3 things now..."

**Core flow:**
1. Farmer onboards via a **Telegram bot**: language, location (Telegram location share), crop, growth stage.
2. A scheduler runs every 3 hours, pulls the hourly forecast per farm (Open-Meteo, free, no API key).
3. A **risk engine** (pure, explainable, tested code) computes a frost risk score for the coming night(s).
4. An **alert policy** decides whether to send, avoiding alert fatigue (one alert per farm per night, re-alert only if risk level escalates).
5. An **advisory agent** (Strands Agents on Amazon Bedrock) turns the risk report plus a crop playbook into 3 short, concrete actions. Then **Amazon Translate** converts to Tamil/Hindi. Deterministic fallback if Bedrock is unavailable.
6. Message sent via Telegram. Farmer can ask `/status` any time.
7. A **web dashboard** (for the farmer's cooperative / agri officer) shows all farms on a map with risk colors, a per-farm 48h forecast and risk breakdown, alert history, and a **"Replay a frost night"** demo page.

**The hard part we must solve well (this is our differentiator):** forecasts are uncertain, and ground frost can happen even when air temperature is 3-4 C (clear sky, low wind, dry air make it worse; cloud and wind protect). Decide *when* to alert so the farmer gets a useful warning without being spammed, and show a confidence level.

---

## 3. Scope: what to build and what NOT to build

**Build (must work):**
- Telegram onboarding + `/status`, `/language`, `/stop`, `/help`
- Forecast fetch, risk engine, alert policy with dedup/escalation
- Agent advice + Translate (ta, hi, en) + fallback templates
- DynamoDB persistence, EventBridge scheduling, API for the dashboard
- Dashboard: map, farm detail, replay page
- Replay a real historical frost night (from Open-Meteo archive data) end to end
- README, WRITEUP, DEMO_SCRIPT, architecture diagram

**Do NOT build (cut line):** custom ML training, native mobile app, user login/Cognito (Telegram chat id is the identity; dashboard is a read-only operator view), payments, multi-region, image/photo analysis, anything not listed above. If you think something extra is truly needed, mention it in the plan instead of building it.

---

## 4. Tech stack (decided, do not re-debate unless something is impossible)

- **Backend:** Python 3.12 AWS Lambda functions, defined with **AWS SAM** (`template.yaml`), one command to build/deploy (`sam build && sam deploy`). Put shared logic in a `core/` package used by the Lambdas.
- **AWS services:** Lambda, API Gateway (HTTP API), DynamoDB (on-demand), EventBridge Scheduler, Amazon Bedrock (via Strands Agents), Amazon Translate, Systems Manager Parameter Store (Telegram token), CloudWatch logs, Amplify Hosting (frontend).
- **Agent:** Strands Agents (AWS open source) with tools such as `get_risk_report(farm_id)` and `get_crop_playbook(crop, stage)`; structured JSON output validated before use. Verify early that Strands packages and runs inside Lambda. If it truly cannot, fall back to calling Bedrock directly with boto3 and say so in the plan.
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind, static export if possible, Leaflet + OpenStreetMap for the map, Recharts for charts. Mobile-friendly. Clean, calm winter-themed design (cool blues, white, one warning accent). Clear empty/loading/error states.
- **Data:** Open-Meteo forecast API and archive API (hourly: temperature_2m, relative_humidity_2m, dew_point_2m, cloud_cover, wind_speed_10m). Add attribution (CC BY 4.0) in README and dashboard footer.
- **Telegram:** Bot API via webhook (API Gateway -> Lambda). No polling.
- **Tests:** pytest for the risk engine, alert policy, and message formatting (these must be solid). A few API tests. Frontend: type-check and build must pass.
- **Dev ergonomics:** `Makefile` with `make test`, `make build`, `make deploy`, `make dev-web`. `.env.example`. Repo is public and clean, MIT licence.

---

## 5. Domain logic requirements

**Risk engine (`core/risk.py`)**: pure functions, no network. Input: hourly forecast for the next 48h plus farm crop/stage. Output: per-night report with `score 0-100`, `level` (LOW / WATCH / HIGH / SEVERE), `confidence`, `window` (start-end hours of the danger), and a `factors` list explaining each contribution (min temperature, dew point depression, cloud cover, wind, humidity, hours below threshold). Night window = local sunset to sunrise in Asia/Kolkata (approximate with fixed hours if sunrise/sunset is not worth the complexity, but state it).

**Crop playbook (`core/playbook.py` or JSON/YAML):** 5-6 crops (potato, carrot, tea, cabbage, tomato, plus one north-India crop like wheat or mustard) with growth stages (seedling / vegetative / flowering-fruiting or equivalent), a frost-sensitivity threshold per stage, and a list of practical protective actions (light irrigation in the evening, smoke/smudge fires, mulching, covering seedlings with cloth/straw/polythene, delaying fertilizer, etc.). Thresholds are approximations: keep them configurable, comment them as such, and add a note in the README that they should be validated with local agronomists. Do not invent precise scientific claims.

**Alert policy (`core/policy.py`):** send only when the target night is within ~24h and level >= HIGH. Dedup key `farm_id#night_date`; store highest level already sent; send again only if level escalates (HIGH -> SEVERE). Never send duplicates when the scheduler runs every 3 hours. Fully unit-tested, including the escalation and dedup cases.

**Agent output contract:** `{headline, risk_level, window, actions: [3 items, each short imperative sentence], why: 1 short sentence}`. Messages must be short (Telegram-friendly), concrete, and calm. Translate headline/actions/why to the farmer's language. Always keep numbers and times unchanged after translation. Fallback path produces the same contract from templates when Bedrock/Translate fails, and logs the failure.

**Replay feature:** Fetch a real historical cold night for the demo location from the Open-Meteo archive (search recent winters for a night with a low minimum temperature and clear/low-wind conditions), save it as a committed fixture JSON with its source dates in the file, and replay it through the *real* pipeline (risk -> policy -> agent -> translate -> Telegram-style message preview). If network access is unavailable while you build, create a clearly labelled **simulated** fixture and tell me so I can replace it with real data later. The replay page must visually walk through each pipeline step (this is what the demo video will show), and it should be able to send the replay alert to my own Telegram chat as well.

---

## 6. Data model (DynamoDB, keep it to two tables)

- `Farms`: `farm_id` (= `tg#<chat_id>`), name, chat_id, lat, lon, crop, stage, language, active, created_at, last_checked_at, last_risk (denormalized for the map).
- `Alerts`: `farm_id` (PK), `night_key` (SK = `<night_date>#<level>`), level, score, message_en, message_local, sent_at, delivery_status.
- Plus a small seeded set of **demo farms** (clearly marked `demo=true`) so the dashboard map is not empty in the video. Seed script included.

---

## 7. API (HTTP API, JSON, CORS enabled for the dashboard origin)

- `GET /farms` list with latest risk
- `GET /farms/{id}` detail: 48h forecast series, risk report, factors, alert history
- `GET /replay` and `POST /replay/run` (optional `send_to_telegram: true`)
- `POST /telegram/webhook` (verify the Telegram secret token header)
- `GET /health`

Keep responses small and typed. Document in README.

---

## 8. STEP A deliverable: `PLAN.md`

Write a concise but complete `PLAN.md` (aim for 1.5-2 pages) containing:
1. Architecture (mermaid diagram) and the data flow.
2. Final stack and any deviation from section 4, with a one-line reason.
3. Repo folder structure.
4. Data model and API summary.
5. Risk-score formula (how each factor contributes) and alert policy in plain words.
6. The 5 phases with concrete deliverables and "done when" checks (use section 9 as the base).
7. **What I (the human) must do** as a numbered checklist with exact steps: create Telegram bot with BotFather and store token, create/verify AWS account and configure AWS CLI, choose region and enable Bedrock model access, install SAM CLI, anything else.
8. Top 5 risks and how you will handle each (e.g. Bedrock access, Strands in Lambda, forecast API limits, Telegram webhook setup, Tamil translation quality).
9. Assumptions you made, and at most 3 questions for me (ask them all at once, only if they truly block you).

Then reply with a short summary and wait for my approval. Do not start Phase 1 until I say "approved".

---

## 9. STEP B: the 5 phases (fixed)

**Phase 1: Foundation and core engine.**
Repo scaffold (SAM + `core/` + `web/`), Makefile, `.env.example`, licence, CI-free but with `make test`. Open-Meteo client, crop playbook, risk engine, alert policy, message formatter, replay fixture. Full unit tests passing.
*Done when:* `make test` is green and a script prints a realistic risk report for the replay fixture.

**Phase 2: AWS backend pipeline, deployed.**
SAM template with DynamoDB tables, SSM parameter, scheduler Lambda (EventBridge every 3h), agent Lambda (Strands + Bedrock + Translate + fallback), Telegram sender, read API endpoints, replay endpoint. Deploy to my AWS account. Seed demo farms.
*Done when:* deployed stack runs the replay end to end and a message arrives in my Telegram chat (use a test chat id I provide), and `GET /farms` returns data.

**Phase 3: Telegram bot onboarding.**
Webhook Lambda with a small state machine: `/start` -> language -> location -> crop -> stage -> confirm. Commands `/status`, `/language`, `/stop`, `/help`. Inline buttons where possible. Handles bad input gracefully. Webhook set with secret token.
*Done when:* I can register a farm from my phone and `/status` returns that farm's current risk in my chosen language.

**Phase 4: Dashboard.**
Map with colored risk markers, farm detail page (48h temperature chart with the danger window highlighted, risk factors, alert history), replay page with the animated pipeline walkthrough and the Telegram message preview in both languages. Polished, responsive, accessible contrast. Deploy on Amplify Hosting (fallback: S3 + CloudFront) and point it at the API.
*Done when:* the public dashboard URL works on desktop and mobile, no console errors, and the replay page runs against the deployed API.

**Phase 5: Hardening and submission pack.**
End-to-end test on the deployed stack; error handling and logging pass; cold-start and timeout sanity; remove dead code; cost check (everything must stay inside the free tier); then write `README.md` (problem, who it's for, architecture diagram, AWS services table showing exactly where each is used, setup/deploy steps, replay instructions, data attribution, limitations and what we would do with more time), `WRITEUP.md` (problem, build, where AWS fits, AI tools used: OpenAI Codex), and `DEMO_SCRIPT.md`: a shot-by-shot script for a **2:45 minute** video (0:00 hook and the farmer's problem, 0:20 onboarding on Telegram, 0:50 replay of the real frost night through the pipeline, 1:40 the message in Tamil on the phone, 2:00 AWS console/architecture showing Lambda, DynamoDB, EventBridge, Bedrock, Translate, 2:25 impact and what's next). Also add a final **submission checklist** mapped to the 5 judging criteria and the submission rules (public repo, video under 3 min and playable signed out, writeup, student verification reminder).
*Done when:* a stranger can follow the README to deploy, the demo path works twice in a row without manual fixes, and the checklist is all green.

---

## 10. Definition of done

- The demo path works every time: replay -> risk -> alert policy -> agent advice -> Tamil/Hindi translation -> Telegram message -> dashboard shows it.
- Real onboarding works from a real phone.
- AWS is clearly visible and explained (architecture diagram, services table, console shots in the demo script).
- Tests pass, build passes, no secrets in git, README is accurate.
- Nothing in the UI or README claims something that does not work.

Begin with **Step A**. Read the repo, then produce `PLAN.md` and wait for my approval.
