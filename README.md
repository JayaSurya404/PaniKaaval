# PaniKaaval · பனிக்காவல்

**Should I cover my tomato seedlings tonight?** At 7 PM in Ooty, a grower needs a time window and a short action list. PaniKaaval combines the hourly forecast with the crop and its growth stage, then prepares a warning in Tamil, Hindi or English. A cooperative can check four demo farms across the Nilgiris on one map.

[Try the replay](#run-on-a-laptop) · [Winter Hacks writeup](WRITEUP.md) · [Demo script](DEMO_SCRIPT.md) · [Submission checklist](SUBMISSION.md)

![Ooty replay showing the factors behind a HIGH alert, the Tamil preview and the midnight to 4 AM risk window](docs/replay.png)

**Demo scope.** Runs on a laptop with AWS Strands Agents and DynamoDB Local. The dashboard uses real forecast data when online. The replay uses archived weather, a simulated clock and simulated Telegram delivery. The bot and a separate SAM deployment template are included. End-to-end phone delivery and cloud deployment remain unverified. No cloud account, API key, payment card or model call is needed for the local demo.

## Run on a laptop

Tested on Windows with Python 3.12, uv, Node.js 24 with npm, a JDK 17 installation on PATH and GNU Make. Start in the repository root. Use a clean environment with `NEXT_PUBLIC_API_URL` unset.

```sh
uv venv --python 3.12
uv pip install -r requirements-dev.txt
make test
make replay
npm --prefix web ci
npm --prefix web run build
make local
```

The first launch downloads DynamoDB Local from AWS, checks its SHA-256 and seeds the farms. Keep ports 8078 and 8371 free. Wait for the dashboard address, then open [PaniKaaval](http://127.0.0.1:8371/). Use Ctrl+C to stop. After setup, Windows users can also double-click `Start-PaniKaaval.cmd`. Without Make, use the virtual environment's Python to run `-m pytest -q`, `-m scripts.replay` and `-m scripts.local` respectively.

1. Open **Frost replay**, choose Tamil and press **Run replay**. The archived example works without a current frost event.
2. Expect **77/100 HIGH** for tomato seedlings, **00:00–04:00 IST** on 20 January 2023. Expand **Why 77/100?** and switch to English to compare the time and temperature.
3. Repeat in Hindi. Open **Alert history** to see both simulations. Replays have independent keys. They do not suppress a scheduled alert.
4. Open Ooty from **Overview** for a 48-hour chart of current weather. The forecast may differ from the replay. The scheduler checks at startup and every three hours while running. The four seeded farms never send scheduled messages.

If the map or current forecast is unavailable, check connectivity to OpenStreetMap and Open-Meteo. The bundled [weather fixture](fixtures/ooty.json) still powers the replay after setup. `make replay` runs just the core example and needs neither Java nor the web app.

## How it works

```mermaid
flowchart LR
    M[Open-Meteo forecast] --> S[Three-hour local check]
    H[Ooty archive] --> R[Replay with fixed clock]
    S --> E[Crop and stage risk index]
    R --> E
    E --> P{Eligible warning?}
    P -->|Yes| A[Strands crop and review tools]
    A --> L[Tamil, Hindi or English message]
    L --> D[(DynamoDB Local)]
    S --> D
    D --> W[Next.js farm dashboard]
    W --> R
    L -. optional .-> T[Telegram test chat]
    T -. onboarding via separate webhook .-> D
```

| AWS technology | Where it fits | Demo status |
| --- | --- | --- |
| Strands Agents SDK | [Local advice](functions/local_advice.py) calls `crop_message` and `review_message` directly. The second tool checks protected values before formatting. | Runs locally with deterministic templates |
| DynamoDB Local and Boto3 | [Storage](functions/storage.py) keeps farms, forecasts and alert records. A conditional transaction reserves each real warning before sending. | Runs locally |
| AWS SAM CLI | [Template](template.yaml) and [packaging](scripts/package_lambda.py) define and build five Python functions. | Validated and built locally |
| API Gateway, Lambda and EventBridge Scheduler | Health, dashboard, Telegram, advisor and scheduled refresh. EventBridge triggers checks every three hours. | Optional cloud template |
| DynamoDB and Systems Manager Parameter Store | On-demand tables for farms and alerts, SecureString values for bot and replay access. | Optional cloud configuration |
| Bedrock and Amazon Translate | [Advisor](functions/advisor.py) supports Nova Lite and translation with fallback to validated templates. | Disabled by default, tested with simulated responses |

### Why the replay scores 77

The [index](core/risk.py) groups hours from 18:00 to 06:00 IST by evening date. Each of six crops has three [stage thresholds](core/playbook.py). For tomato seedlings, the trial threshold is 4°C. The coldest hour in the Ooty archive was 03:00 at 4.3°C.

| Factor | Rule | Points |
| --- | --- | ---: |
| Air temperature | Round 50 minus 10 times the difference between minimum and threshold, limited to −30 through 75 | 47 |
| Cloud | At most 25% adds 12, at least 75% subtracts 8 | 12 |
| Wind | At most 2 m/s adds 10, at least 5 m/s subtracts 8 | 10 |
| Dew point | Gap of at least 4°C adds 5 | 5 |
| Humidity | Below 65% adds 3 | 3 |
| Duration | One or two hours at or below the threshold adds 5, three or more adds 10 | 0 |

The total is limited to 0–100. LOW starts at 0, WATCH at 30, HIGH at 60 and SEVERE at 80. The shaded window covers contiguous hours around the minimum within 2°C above the threshold or colder. Confidence describes input completeness, freshness and lead time. The score is a **trial index**. A score of 77 does not imply a 77% probability of frost.

The [policy](core/policy.py) allows HIGH or SEVERE from 24 hours before the evening through the end of that night. It suppresses repeats unless HIGH rises to SEVERE. Missing temperatures or stale reports block eligibility. The scheduler handles the first upcoming or active night. Uncertain send outcomes are held for review to avoid duplicates.

## API

| Route | Result |
| --- | --- |
| `GET /health` | Health status. Local mode also reports database, agent and pairing state. |
| `GET /farms` | Active summaries with rounded coordinates and public IDs |
| `GET /farms/ooty` | Forecast, risk reports and up to 12 alert records for this farm |
| `GET /replay` | Archive source, clock and hourly series |
| `POST /replay/run` | JSON `{"language":"ta","simulate":true}` runs the local demo and saves a simulated record. Languages are `ta`, `hi` and `en`. Omit the flags for a preview. |
| `POST /telegram/webhook` | Telegram updates with a secret header, served separately on port 8372 or by API Gateway |

Real replay sends require `send_to_telegram` and a paired local chat with a same-origin browser request, or a signed operator request in cloud mode. Cloud previews do not write simulated history. Never publish the dashboard port, database, `.local` folder or credentials.

## Optional Telegram test

For a private test, choose **Demo farm · Ooty** after language selection or type `/ooty` at the location step. This uses the public sample coordinates without requesting your device location.

After pairing, farm confirmation and a successful `/status`, use the virtual environment's `python -m scripts.verify_phone` to check readiness without sending a message. With the test recipient's consent, `python -m scripts.verify_phone --send-twice` requests two real Tamil replay messages 11 seconds apart. It checks Telegram API acceptance and a new matching history row for each run. Confirm receipt on the device separately. If a send is uncertain, inspect the chat before retrying.

Use a dedicated test bot and sample coordinates. In Telegram, create a bot with BotFather using `/newbot`. Leave `make local` running. In a second terminal run `make connect-bot` and enter the token in the masked Tk window. The token and local database are stored on disk under `.local` in the working directory. Keep access private.

With a configured free ngrok agent on PATH, `make telegram` exposes the webhook on port 8372 and registers it with Telegram. This replaces any existing webhook on the test bot. Open the private one-time link printed in the terminal and tap Start. Choose language, farm location, crop and growth stage, then confirm. Check `/status`, `/language`, `/help` and `/stop`. Refresh the dashboard to enable a paired test send. Stop the webhook with Ctrl+C. Stopping alerts retains the farm record.

## Optional cloud path

The SAM stack includes optional Amplify Hosting. The [Free plan instructions](docs/DEPLOY.md#free-plan-with-amplify-hosting) cover account checks and publishing. In cloud mode the public API reads only seeded farms. Personal Telegram registrations stay off the public dashboard. The advisor uses direct Strands tools when model inference is disabled.

The [deployment guide](docs/DEPLOY.md) describes the unverified cloud setup. Cloud resources may incur charges. The local build avoids this dependency. Run `sam validate --lint --region us-east-1` and `make build` with SAM CLI installed to check the template and produce the function packages and static site without deploying.

## Boundaries and next steps

- The archive contains gridded weather. Field frost and crop damage on that night are unconfirmed. No measured accuracy or yield benefit is claimed.
- Validate thresholds with local agronomists and field sensors. Ask growers to review the language and actions before relying on them. Add regional night hours and local terrain data.
- The laptop must stay awake. Network failures can delay warnings. Test phone onboarding, message delivery, retries and cloud cold starts before a pilot.
- Use demo data only. The read API lacks authentication, and even rounded locations can be identifying. Add access control, consent, deletion and retention limits before enrolling real farms.

## Credits

[Open-Meteo](https://open-meteo.com/) supplies forecasts and [historical weather](https://open-meteo.com/en/docs/historical-weather-api) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Archive preparation](scripts/archive.py) selects 48 local hours and normalizes the fields. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), displayed with Leaflet. The interface uses Next.js, React, TypeScript, Tailwind CSS, Recharts, Lucide, Inter and Manrope. Telegram provides the Bot API. AWS provides Strands, SAM, Boto3 and DynamoDB Local. Tests use pytest and Moto.

See [Python dependencies](requirements-dev.txt), [web dependency versions and licences](web/package-lock.json) and the [MIT licence](LICENSE) for project code. Third-party software and data retain their own terms.
