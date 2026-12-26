"""One-click, local-only launcher. All paths resolve from the extracted folder."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
URL = "https://www.python.org/downloads/"


def start():
    os.chdir(ROOT)
    if sys.version_info[:2] < (3, 10):
        sys.exit(
            "Install Python 3.10 or newer. For offline use choose 64-bit Python 3.12. "
            + URL
        )
    if not (ROOT / "frontend/dist/index.html").is_file():
        sys.exit(
            "Missing pre-built UI. Extract the entire release ZIP before opening start."
        )
    if not PYTHON.exists():
        print("Creating a private Python environment...", flush=True)
        venv.create(ENV, with_pip=True)
    stamp = ENV / ".kx-ready"
    digest = hashlib.sha256(Path("requirements.txt").read_bytes()).hexdigest()
    if not stamp.exists() or stamp.read_text() != digest:
        pip = [str(PYTHON), "-m", "pip", "--disable-pip-version-check"]
        args = ["install", "--no-cache-dir", "-q", "-r", "requirements.txt"]
        success = False
        if Path("wheels").is_dir():
            print("Checking bundled offline packages...", flush=True)
            done = subprocess.run(
                pip + args + ["--no-index", "--find-links", "wheels"],
                capture_output=True,
            )
            success = done.returncode == 0
        if not success:
            print(
                "No compatible offline set. Installing from PyPI for first use. Internet required.",
                flush=True,
            )
            subprocess.run(pip + args, check=True)
        subprocess.run(pip + ["check"], check=True)
        stamp.write_text(digest)
    subprocess.run([str(PYTHON), "tools/serve.py", *sys.argv[1:]], check=True)


if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError):
        sys.exit(
            "Could not start. Extract into a writable folder. Check Python, venv support and setup notes in README.md. "
            + URL
        )
