# Optional AWS deployment

## Free plan with Amplify Hosting

Use a dedicated AWS Cloud account on the Free plan. A Builder Center student profile alone does not authorize AWS CLI commands. Complete the account and region setup below, use a test bot and configure the four parameters in step 2. Stop if AWS asks for a paid upgrade. The plan check is read-only and checks eligibility at that moment. It cannot guarantee service availability or prevent future billing changes.

With the virtual environment active and the example SAM configuration copied, run each command only if the previous one succeeded.

```sh
python -m scripts.cloud_site
sam validate --lint --region us-east-1
sam build
sam deploy --confirm-changeset --parameter-overrides HostDashboard=true EnableAI=false
python -m scripts.seed
python -m scripts.cloud_site --publish
```

Review the changeset before accepting. The stack creates a manual Amplify app and branch, and uses that branch's HTTPS origin for CORS. The publisher checks the account again, builds a separate static export with the stack API URL, uploads only that export and waits for Amplify. Keep the operator dashboard local. The public API exposes only the four demo farms. Test the returned dashboard URL on both desktop and mobile. Follow steps 4 and 6 below for bot handoff and signed replay testing. Stop the old local webhook before registering the new one.

## External static host and setup details

The hackathon demo uses [local mode](../README.md). These cloud instructions describe the packaged template. Deployment, IAM permissions, model access, runtime latency and hosting still require verification in an AWS account. Charges are possible, including scheduled work, API calls, logs and hosting. Review pricing and set budget alerts before proceeding.

1. Complete the local setup. Install the AWS CLI and SAM CLI. Activate the Python environment in the repository root. Configure a dedicated AWS CLI profile named `panikaaval` with deployment permissions in `us-east-1`. Set `AWS_PROFILE=panikaaval`, `AWS_REGION=us-east-1` and `AWS_DEFAULT_REGION=us-east-1` in the current shell. [.env.example](../.env.example) is a reference. The scripts do not load it automatically.
2. Start a dedicated Telegram test bot in a private chat. Obtain the numeric chat ID from your own test update. In Systems Manager Parameter Store create **SecureString** values at `/panikaaval/telegram/token` and `/panikaaval/telegram/test-chat-id`. Do not put these values in Git, terminal arguments or the frontend. Run `python -m scripts.setup_secrets` to generate `webhook-secret` and `replay-key` under the same prefix.
3. Copy `samconfig.toml.example` to `samconfig.toml`. Keep the stack name `panikaaval` for the helper scripts. Run the following from the root, replacing the origin with the HTTPS origin reserved for the static site, without a trailing slash.

```sh
sam validate --lint --region us-east-1
sam build
sam deploy --confirm-changeset --parameter-overrides DashboardOrigin=https://your-dashboard.example EnableAI=false
python -m scripts.seed
```

4. Note the `ApiUrl` stack output. Check `/health` and `/farms` on that URL. With the local webhook stopped, run this in an activated Python session at the repository root, substituting the output URL. Registration replaces the dedicated bot's previous webhook.

```python
from functions.bot import request
from functions.pipeline import parameter

api = "https://your-api.example"
request("setWebhook", url=api + "/telegram/webhook",
        secret_token=parameter("webhook-secret"),
        allowed_updates=["message", "callback_query"])
```

5. For an external host, leave `HostDashboard=false` and set `NEXT_PUBLIC_API_URL` to the actual API URL before `npm --prefix web run build`. Upload the contents of `web/out` to the static host at the origin from step 3. Rebuild with the variable unset to return to local mode.
6. Test a preview in the browser. An operator can run `python -m scripts.send_replay` to send one signed Tamil replay to the configured chat. Verify receipt and history. Use `/start` and `/status` for a separate phone test with demo coordinates. Keep real farm data out of this public read API.
7. Leave `EnableAI=false` for template-only cloud advice. To evaluate optional model assistance, verify regional availability, access and costs for `amazon.nova-lite-v1:0` and Amazon Translate first. Change the parameter to `true` on a subsequent deployment. Check the returned sources to distinguish fallbacks from service responses.

After testing, unregister the test webhook with `request("deleteWebhook")` in that Python session. Stop the scheduler and remove the test stack with `sam delete --stack-name panikaaval --region us-east-1 --profile panikaaval` after reviewing the resources and backing up anything needed. Review retained tables, deployment artifacts, logs, the separate static site and the four manually created parameters. Remove unused test resources and review billing.
