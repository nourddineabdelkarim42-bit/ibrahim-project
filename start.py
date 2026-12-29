#!/usr/bin/env python3
"""Run this Django project from scratch on another PC.

Usage (from this folder):

    python start.py
    python start.py --port 8080
    python start.py --create-superuser   # prompt for an admin account after setup
    python start.py --skip-install       # reuse venv, skip pip (faster repeat runs)

What it does:
  1. Finds Python 3.12+ (Windows `py` launcher / `python`, else `python3`).
  2. Creates ./venv if missing or broken (e.g. copied from another PC);
     an existing working venv is reused as-is.
  3. Installs dependencies (requirements.txt if present, else the pinned
     Django version this project runs on).
  4. Applies database migrations (creates db.sqlite3 if it doesn't exist).
  5. Starts the dev server at http://127.0.0.1:8000

Only prerequisite: Python 3.12+ installed and on PATH, plus internet
access for pip on the first run. On Debian/Ubuntu also install venv
support first:  sudo apt install python3-venv python3
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / "venv"
MIN_PYTHON = (3, 12)
# Pinned from this project's working environment (no requirements.txt exists).
REQUIREMENTS = ["Django==6.1.4"]


def venv_python() -> Path:
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def python_version(cmd) -> tuple | None:
    try:
        out = subprocess.run(
            [*cmd, "--version"], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    match = re.search(r"Python (\d+)\.(\d+)", out.stdout + out.stderr)
    if not match or out.returncode != 0:
        return None
    return int(match.group(1)), int(match.group(2))


def is_usable(cmd) -> bool:
    version = python_version(cmd)
    return version is not None and version >= MIN_PYTHON


def find_base_python():
    if sys.platform == "win32":
        candidates = [["py", "-3"], ["python"], ["python3"]]
    else:
        candidates = [["python3"], ["python"]]
    candidates.append([str(Path(sys.executable))])

    for cmd in candidates:
        resolved = shutil.which(cmd[0])
        # Skip interpreters that live inside ./venv (venv creation needs a system Python).
        if resolved and Path(resolved).resolve().is_relative_to(VENV_DIR.resolve()):
            continue
        if resolved and is_usable(cmd):
            return cmd
    return None


def run(cmd):
    print("\n$ " + " ".join(str(c) for c in cmd), flush=True)
    try:
        subprocess.run([str(c) for c in cmd], cwd=BASE_DIR, check=True)
    except subprocess.CalledProcessError:
        sys.exit(f"\nFailed: {' '.join(str(c) for c in cmd)} (see output above)")


def ensure_venv() -> tuple[Path, bool]:
    """Return (venv python, was_freshly_created)."""
    python = venv_python()
    if python.is_file() and is_usable([str(python)]):
        print(f"Using existing virtual environment: {VENV_DIR}")
        return python, False

    if VENV_DIR.exists():
        print("Existing venv is missing or unusable (copied from another PC?) - recreating it.")
        shutil.rmtree(VENV_DIR)

    base = find_base_python()
    if base is None:
        sys.exit(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ not found. Install it from "
            "https://www.python.org/downloads/ (Windows: `winget install Python.Python.3.14`), "
            "tick 'Add to PATH', then run this script again."
        )
    print(f"Creating virtual environment with {' '.join(base)} ...")
    run([*base, "-m", "venv", str(VENV_DIR)])
    return python, True


def install_dependencies(python: Path, fresh: bool):
    if fresh:
        run([python, "-m", "pip", "install", "--upgrade", "pip"])
    requirements_file = BASE_DIR / "requirements.txt"
    if requirements_file.is_file():
        run([python, "-m", "pip", "install", "-r", str(requirements_file)])
    else:
        run([python, "-m", "pip", "install", *REQUIREMENTS])


def main():
    sys.stdout.reconfigure(line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--skip-install", action="store_true", help="don't run pip install")
    parser.add_argument("--skip-migrate", action="store_true", help="don't apply migrations")
    parser.add_argument(
        "--create-superuser",
        action="store_true",
        help="prompt to create an admin account after setup (needed for employee/admin access on a fresh database)",
    )
    args = parser.parse_args()

    print("== 1/3 Virtual environment ==")
    python, fresh = ensure_venv()

    if not args.skip_install:
        print("\n== 2/3 Dependencies ==")
        install_dependencies(python, fresh)
    else:
        print("\n== 2/3 Dependencies (skipped) ==")

    if not args.skip_migrate:
        print("\n== 3/3 Database migrations ==")
        run([python, "manage.py", "migrate", "--noinput"])

    if args.create_superuser:
        run([python, "manage.py", "createsuperuser"])

    print(f"\nStarting server at http://{args.host}:{args.port}  (Ctrl+C to stop)\n")
    try:
        subprocess.run(
            [str(python), "manage.py", "runserver", f"{args.host}:{args.port}"],
            cwd=BASE_DIR,
            check=True,
        )
    except KeyboardInterrupt:
        print("\nServer stopped.")
    except subprocess.CalledProcessError:
        sys.exit("\nServer exited with an error (see output above). Is the port already in use?")


if __name__ == "__main__":
    main()
