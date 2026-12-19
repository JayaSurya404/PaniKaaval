"""Verify the account plan and publish a clean static export to the SAM-managed app."""

import argparse
import io
import os
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import boto3
from botocore.exceptions import BotoCoreError, ClientError


def require_free(session):
    state = session.client("freetier", region_name="us-east-1").get_account_plan_state()
    if (state.get("accountPlanType"), state.get("accountPlanStatus")) != ("FREE", "ACTIVE"):
        raise RuntimeError("Stopped. An active AWS Free plan was not confirmed.")


def package(root):
    if not (root / "index.html").is_file():
        raise ValueError("Missing dashboard build")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in root.rglob("*"):
            path = file.relative_to(root)
            if file.is_symlink() or not file.resolve().is_relative_to(root.resolve()):
                raise ValueError("Unexpected link in site build")
            if any(p.startswith(".") for p in path.parts):
                raise ValueError("Unexpected hidden content in site build")
            if file.is_file():
                archive.write(file, path.as_posix())
    return buf.getvalue()


def publish(session):
    outputs = session.client("cloudformation").describe_stacks(
        StackName="panikaaval"
    )["Stacks"][0]["Outputs"]
    values = {item["OutputKey"]: item["OutputValue"] for item in outputs}
    target = dict(appId=values["SiteAppId"], branchName="main")
    api = values["ApiUrl"].rstrip("/")
    if not api.startswith("https://") or not api.endswith(".execute-api.us-east-1.amazonaws.com"):
        raise ValueError("Unexpected API Gateway endpoint")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("Install npm first")
    # Never replace the running operator dashboard with a cloud-configured build.
    with tempfile.TemporaryDirectory(dir=Path(".local").resolve()) as work:
        root = Path(work)
        for name in ("package.json", "package-lock.json", "tsconfig.json",
                     "next.config.ts", "postcss.config.mjs"):
            shutil.copy2(Path("web", name), root)
        shutil.copytree("web/app", root / "app")
        subprocess.run([npm, "ci"], cwd=root, check=True)
        subprocess.run([npm, "run", "build"], cwd=root, check=True,
                       env=dict(os.environ, NEXT_PUBLIC_API_URL=api))
        payload = package(root / "out")
    require_free(session)
    host = session.client("amplify")
    job = host.create_deployment(**target)
    target["jobId"] = job["jobId"]
    upload = Request(job["zipUploadUrl"], data=payload, method="PUT",
                     headers={"Content-Type": "application/zip"})
    try:
        with urlopen(upload, timeout=90) as response:
            if response.status != 200:
                raise RuntimeError()
    except Exception:
        raise RuntimeError("Site upload failed. The signed URL was withheld.") from None
    host.start_deployment(**target)
    for _ in range(90):
        status = host.get_job(**target)["job"]["summary"]["status"]
        if status == "SUCCEED":
            print(values["DashboardUrl"])
            return
        if status in {"FAILED", "CANCELLED"}:
            raise RuntimeError("Amplify deployment " + status)
        time.sleep(5)
    raise RuntimeError("Check the existing Amplify job before retrying")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    try:
        session = boto3.Session(profile_name="panikaaval", region_name="us-east-1")
        require_free(session)
        print("AWS Free plan active")
        if args.publish:
            Path(".local").mkdir(exist_ok=True)
            publish(session)
    except (BotoCoreError, ClientError) as exc:
        raise SystemExit("AWS check failed: " + type(exc).__name__) from None
