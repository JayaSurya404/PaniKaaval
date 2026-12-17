"""Copy only runtime files, with Linux wheels for the advice function."""

import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
for folder in ["functions", "core", "scripts", "fixtures"]:
    shutil.copytree(
        root / folder,
        out / folder,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
if sys.argv[2] == "Advisor":
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--target",
            str(out),
            "--python-platform",
            "x86_64-manylinux_2_28",
            "--python-version",
            "3.12",
            "--only-binary",
            ":all:",
            "-r",
            str(root / "requirements.txt"),
        ],
        check=True,
    )
