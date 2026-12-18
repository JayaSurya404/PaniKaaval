# PaniKaaval · 2:45 walkthrough

The footage combines dashboard captures, a replay sequence and illustrated bot prompts. Use the historical fixture for consistency. Keep private chats, token entry, account identifiers and pairing links out of the recording.

### 0:00–0:10 · Will my seedlings be safe?

Open on the Ooty hillside and 4.3°C.

> It’s seven in the evening in Ooty. A farmer has just planted tomatoes. The forecast says four degrees. Should she cover the seedlings tonight?

### 0:10–0:20 · Each farm has a different threshold

Show the farm map and crops.

> A forecast gives her one number. Pani Kaaval combines that number with her crop, its growth stage, and the conditions around the coldest hour.

### 0:20–0:30 · Choose the language and farm location

Use the bot’s Tamil prompt and a sample location pin. Keep the simulation label visible.

> She opens the bot and picks Tamil. She can share a pin for the farm. The bot needs the location of the plants, not her home.

### 0:30–0:40 · Tomato seedlings in the Nilgiris

Show the Tamil buttons and the selected crop and stage.

> Next, she chooses tomato, then seedling. These prompts come from the actual bot logic. We are simulating the private chat for this demo.

### 0:40–0:50 · The next 48 hours, hour by hour

Open the farm chart and its threshold line.

> The cooperative can open a farm to see the next two days. The dashed line is the trial threshold for that crop and stage.

### 0:50–1:00 · Ooty, 19–20 January 2023

Show the archive date and field-frost disclaimer.

> Now let’s replay a real cold night from the Open Meteo archive. We have historical weather for Ooty. We cannot confirm frost in the field.

### 1:00–1:10 · From a weather report to a warning

Press Run replay and follow the five steps.

> Run replay sends those hours through the same scoring and alert policy as a live check. Watch the system turn the readings into an advisory.

### 1:10–1:20 · 4.3°C in the air. Why send a warning?

Hold on the highlighted overnight hours.

> At three in the morning, the air was four point three degrees. There was little wind and no cloud cover. Leaves can get colder than the air.

### 1:20–1:30 · 47 + 12 + 10 + 5 + 3 = 77

Expand Why 77/100 and show the sum.

> The cold contributes forty seven points. Clear skies and low wind add twenty two. The dew point gap and humidity add eight. That makes seventy seven.

### 1:30–1:40 · One warning, then only an escalation

Illustrate HIGH, repeat HIGH, then SEVERE.

> Seventy seven is a high risk score, not a percentage chance. A second check at high stays quiet. A severe upgrade earns one more warning.

### 1:40–1:50 · Midnight to 4 AM, in the farmer’s language

Zoom into the Tamil Telegram preview. Keep simulated delivery visible.

> Here is the Tamil message. It gives the danger window and three actions. The time and minimum temperature stay exactly the same across languages.

### 1:50–2:00 · Three short actions, before the coldest hour

Switch to English and leave the three actions on screen.

> Check the low spots first. Cover seedlings with breathable frost cloth. Secure the edges without crushing plants. The farmer can ask for a fresh status anytime.

### 2:00–2:09 · Strands Agents runs two tools directly

Display the abbreviated Strands tool definitions and direct calls.

> Here’s where AWS fits. Strands Agents runs our crop advisory and review tools directly. Local templates keep the wording predictable without paid model calls.

### 2:09–2:18 · DynamoDB Local stores farms and alerts

Show the local health response and the simulated history.

> DynamoDB Local stores the farms and the alert history. The replay has its own records, so tests never silence a live warning.

### 2:18–2:25 · SAM validates and packages the Lambdas

Display the SAM validation and build summary.

> The AWS SAM build packages the Lambda handlers. This demonstration runs locally, with no cloud deployment.

### 2:25–2:35 · A warning the grower can act on

Return to the farms and explain how to validate the trial.

> In the hills, cold pockets can vary across a single field. Our next step is to compare these thresholds with local measurements and agronomist advice.

### 2:35–2:45 · Protect the crop before the cold arrives

End on the PaniKaaval title.

> The goal is simple. Give a grower time to protect tonight’s seedlings, in a language she already uses. That’s Pani Kaaval.

## If recording a future deployment

Replace the simulated phone shot only after a test alert actually arrives. The optional cloud architecture is EventBridge Scheduler → Lambda → DynamoDB, with an advisor Lambda supporting Bedrock and Translate. Use the real console only if deployed and verified. The current recording shows Strands, DynamoDB Local and SAM running on a laptop.
