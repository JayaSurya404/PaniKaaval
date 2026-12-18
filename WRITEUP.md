# PaniKaaval · Frost Guardian

At 7 PM in Ooty, a tomato grower has a decision to make before bed. Should she cover her seedlings tonight? A temperature forecast alone leaves her to work out which plants are vulnerable and when to act.

PaniKaaval combines 48 hours of weather with a crop and its growth stage. It shows the reasons for a warning, the hours of concern and three short actions in Tamil, Hindi or English. A cooperative can compare farms on a map. The alert policy suppresses repeat warnings unless risk rises from high to severe.

The demo replays an archived Open-Meteo night in Ooty on 19–20 January 2023. At 03:00 IST the air temperature was 4.3°C. Clear skies and light wind helped bring the tomato seedling score to 77/100, with a midnight-to-4 AM window. This is an experimental index. Field frost is unconfirmed. Telegram onboarding and delivery are simulated in the video.

## Where AWS fits

The local app uses the AWS Strands Agents SDK to run two tools directly. One prepares crop guidance and the other checks the message before formatting it. DynamoDB Local stores farms and alert history. AWS SAM validates and packages five Lambda functions for an optional cloud deployment. The demo runs without cloud hosting or paid model inference.

Next I would compare these warnings with field measurements and ask local growers and agronomists to review the thresholds and language.

## AI tools and credits

I used ChatGPT Work for planning and event guidance, Claude for the idea and initial brief, and OpenAI Codex for implementation, testing, documentation and demo preparation. The walkthrough uses synthetic Windows narration. Weather data comes from [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). See the [README](README.md#credits) for software credits.
