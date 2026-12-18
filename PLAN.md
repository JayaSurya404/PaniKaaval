# PaniKaaval · Winter Hacks 2026

> Original proposal. The submitted design uses local AWS tools to avoid cloud charges. Follow [the README](README.md) for the working setup, current score and delivery status.

At 7 PM, a Nilgiris farmer gets a Tamil warning with **the danger hours and three actions for their crop**. Freeze Saturday night. Submit Sunday afternoon IST.

## Architecture and data flow

```mermaid
flowchart LR
  T[Telegram] -->|secret webhook| G[API Gateway HTTP API]
  W[Amplify dashboard] --> G
  G --> H[Bot and API Lambdas]
  E[EventBridge Scheduler] -->|every 3 hours| P[Forecast Lambda]
  M[Open-Meteo] --> P
  P --> R[Shared risk and policy code]
  H -->|status or archived replay| R
  H <--> D[(DynamoDB Farms + Alerts)]
  R <--> D
  R -->|eligible| A[Advice Lambda]
  A <--> B[Strands on Bedrock]
  A --> L[Translate or local templates]
  L --> S[Telegram sender]
  L -->|preview| W
  S --> T
  S --> D
```

**Stack** — Python 3.12, SAM, SSM Parameter Store and redacted CloudWatch logs. Static Next.js App Router, TypeScript, Tailwind, Leaflet/OpenStreetMap and Recharts on Amplify. No planned deviations. Hosting fallback is S3 + CloudFront.

**Layout** — Root for SAM, Makefile, licence and docs · `core/` shared logic · `functions/` Lambdas · `fixtures/` weather · `scripts/` replay and seeds · `tests/` pytest · `web/` dashboard.

**On-demand DynamoDB** — `Farms` (`tg#<chat_id>`) stores profile, location, crop/stage, language, signup state, active/demo flags, timestamps, 48h forecast and latest risk. `Alerts` (`farm_id` + `night_date#level`) stores level, score, both messages, status and sent time.

**HTTP API** — Typed JSON, dashboard-only CORS. GET `/health`, `/farms` (map), `/farms/{id}` (series, factors, history), `/replay` (source). POST `/telegram/webhook` (verify secret header) and `/replay/run` (preview). Public views use opaque IDs, aliases and rounded locations. Only signed operator requests can enable `send_to_telegram`, exclusively to the SSM test chat.

## How the warning works

Use 18:00–06:00 IST, keyed by evening date. For each night in the next 48 hours, let **d** be the coldest 2 m temperature minus the crop-stage threshold in °C. Start with **50 − 10 × d**, limited to 0–75. Add these points using conditions at the coldest hour and cap the total at 100.

| Factor | Points |
|---|---|
| Cloud cover | +12 at ≤25%, −8 at ≥75% |
| Wind at 10 m | +10 at ≤2 m/s, −8 at ≥5 m/s |
| Air temperature minus dew point | +5 at ≥4°C |
| Relative humidity | +3 below 65%, kept small because it overlaps with dew point |
| Hours at or below threshold | +5 for one or two, +10 for three or more |

Otherwise add zero. Round to LOW 0–29, WATCH 30–59, HIGH 60–79 or SEVERE 80–100. Show contributions and consecutive hours ≤ threshold + 2°C around the minimum. Confidence is high for complete fresh data within 12h of the minimum, medium further out and low for gaps or stale data. Suppress stale or temperature-incomplete alerts.

**82/100 measures risk, not an 82% chance.** Configure three stages each for potato, carrot, tea, cabbage, tomato and wheat. Thresholds and actions need local agronomist review.

**Delivery** — Every 3h, check active non-demo farms. Send HIGH or SEVERE for an ongoing night or one starting within 24h. Atomically check both level rows and reserve one send per farm/night. Only HIGH → SEVERE can repeat. Retry confirmed failures, flag uncertain deliveries. Replay uses the same pipeline with a historical clock and isolated demo history.

**Advice** — Strands reads the report and playbook. Validate headline, unchanged level/window, three short approved actions and one reason. Translate prose into Tamil or Hindi, preserving numbers and times. On failure log the cause and use matching local templates.

## Five build phases after approval

End each phase with all checks green, a commit and ≤5 summary lines. Commit small changes honestly. Keep secrets out of Git.

| Phase | Deliverables and completion check |
|---|---|
| 1. Foundation and core engine | Scaffold SAM and web, MIT licence, environment example and Make targets for test, build, deploy and web dev. Build weather client, playbooks, scoring, policy, formatter and dated archive fixture. **Pass** `make test` including boundaries, dedup, escalation and formatting. Print the replay report. |
| 2. AWS backend pipeline | Test Strands in Lambda first. Deploy tables, SSM references, schedule, advice, sender and read/replay APIs with `sam build && sam deploy`. Seed marked demo farms. **Pass** API tests, populated deployed `GET /farms` and replay delivery to your phone. |
| 3. Telegram onboarding | Register the secret webhook. Build `/start` → language → shared location → crop → stage → confirm, plus `/status`, `/language`, `/stop`, `/help` and input recovery. **Pass** real phone signup, localized current risk and opt-out checks. |
| 4. Dashboard | Build risk map, 48h chart with danger shading, factors, history and animated replay with English and localized previews. Include loading, empty and error states. **Pass** type-check, static build and public desktop/mobile tests against deployed AWS with accessible contrast and no console errors. |
| 5. Hardening and submission | Check retries, logs, cold starts, timeouts, costs, secrets and dead code. Write README with diagram, AWS table, deployment, replay, credits and limits, WRITEUP naming OpenAI Codex, DEMO_SCRIPT and judging checklist. **Pass** fresh setup review and two consecutive end-to-end runs. Verify submission items with actual links. |

**2:45 video** — 0:00 farmer’s problem · 0:20 onboarding · 0:50 archive replay · 1:40 Tamil alert on phone · 2:00 Lambda, DynamoDB, EventBridge, Bedrock and Translate · 2:25 impact and next steps.

## Your checklist

1. Verify your AWS account, enable MFA and check Free Tier credits. In Billing → Budgets → Create budget, select [Zero spend](https://docs.aws.amazon.com/cost-management/latest/userguide/budget-templates.html) and enter your email. Alerts do not cap spend.
2. Choose **N. Virginia (`us-east-1`)** for [in-region Nova Lite](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-lite.html). Use a non-root identity with deployment permissions and `SignInLocalDevelopmentAccess`. Install the latest Windows [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) and [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) MSIs. Reopen PowerShell. Run `sam --version`, `aws configure set region us-east-1 --profile panikaaval`, [`aws login --profile panikaaval`](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html) and `aws sts get-caller-identity --profile panikaaval`.
3. In Bedrock → Model catalog → Amazon Nova Lite, open the [playground](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) and test a short prompt if credits cover it. If denied, check `bedrock:InvokeModel` permission. Report only the error, never credentials.
4. In [@BotFather](https://t.me/BotFather), send `/newbot`, choose a name and unique username ending in `bot`. Open the new bot and tap **Start**. In the same AWS region, open [Systems Manager → Parameter Store → Create parameter](https://docs.aws.amazon.com/systems-manager/latest/userguide/parameter-create-console.html). Select Standard and SecureString. Save the token at `/panikaaval/telegram/token` and your numeric test chat ID separately at `/panikaaval/telegram/test-chat-id`. I’ll generate the webhook secret during deployment.
5. **During testing**, complete signup on your phone and review the Tamil message. **For submission**, record the script, verify student status and submit the public GitHub repo, writeup and public/unlisted YouTube link under three minutes. Check all links signed out.

## Five risks and assumptions

1. **AWS access and cost** — Verify credits and model access before calls, throttle replay and limit logs. Use templates if uncovered. Never promise zero cost.
2. **Strands packaging** — Test a Linux build, import and tool call early. Use boto3 directly only if Strands cannot run in Lambda.
3. **Weather limits and evidence** — Cache by location, back off on errors and search recent winters near 11.41, 76.70. Save dates, coordinates and source. [Open-Meteo](https://open-meteo.com/) archive data cannot prove field frost. Label any synthetic substitute **simulated** in UI and README. Credit Open-Meteo (CC BY 4.0) and OpenStreetMap.
4. **Telegram delivery** — Check webhook diagnostics, reject bad secrets, deduplicate updates and verify delivery on the test phone.
5. **Translation quality** — Test all three languages, reject changed numbers and have a Tamil speaker check the demo wording.

Assume one farm per private chat, IST for all farms and a small cooperative. Node is present. I’ll handle local Python 3.12 and GNU Make setup in Phase 1. No blocking questions before approval.
