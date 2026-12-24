#!/usr/bin/env python3
"""
Installs LLM-Career-Coach with the agentic-shell 'coach' agent, for local use.

    python install_shell.py [career-folder]      (default: ~/career-coach)

Needs Git and Python 3.10+. Safe to run again: your tools/.env, agents.json and
documents are never overwritten.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
SHELL_DIR = ROOT / "tools" / "agentic-shell"
ENV_FILE = ROOT / "tools" / ".env"
SHELL_REPO = "https://github.com/BitwiseThought-net/agentic-shell.git"
# A branch, tag or commit. Pin a reviewed commit here for repeatable installs.
SHELL_REF = os.environ.get("AGENTIC_SHELL_REF", "main")
BIN = VENV / ("Scripts" if os.name == "nt" else "bin")


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def fetch_shell():
    if not (SHELL_DIR / ".git").is_dir():
        run("git", "init", "--quiet", SHELL_DIR)
    run("git", "-C", SHELL_DIR, "fetch", "--quiet", "--depth", "1", SHELL_REPO, SHELL_REF)
    run("git", "-C", SHELL_DIR, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    if "tool_timeout" not in (SHELL_DIR / "shell.py").read_text(encoding="utf-8"):
        sys.exit(f"agentic-shell '{SHELL_REF}' has no 'tool_timeout' support, so long tasks would be "
                 "stopped after 30 seconds. Set AGENTIC_SHELL_REF to a newer version.")


def keep_or_copy(source, target):
    if target.exists():
        print(f"Kept your existing {target}")
        return False
    shutil.copyfile(source, target)
    return True


def set_up_folder(folder):
    (folder / "data").mkdir(parents=True, exist_ok=True)
    keep_or_copy(ROOT / "shell-agent" / "agents.json", folder / "agents.json")
    if keep_or_copy(ROOT / "tools" / ".env.template", ENV_FILE) and os.name == "posix":
        ENV_FILE.chmod(0o600)


def main():
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or later is required.")
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "career-coach").expanduser().resolve()
    fetch_shell()
    if not BIN.is_dir():
        run(sys.executable, "-m", "venv", VENV)
    python = BIN / ("python.exe" if os.name == "nt" else "python")
    run(python, "-m", "pip", "install", "--quiet", "--require-hashes", "--only-binary=:all:",
        "-r", ROOT / "requirements.lock")
    run(python, "-m", "pip", "install", "--quiet", "--no-deps", "-e", ROOT)
    set_up_folder(folder)
    launcher = BIN / ("career-coach-shell.exe" if os.name == "nt" else "career-coach-shell")
    print(f"\nInstalled.\n1. Fill in {ENV_FILE}\n2. Put your resumes in {folder / 'data'}\n"
          f"3. Start: {launcher} \"{folder}\"")


if __name__ == "__main__":
    main()
