#!/usr/bin/env bash
# Installs any missing prerequisites (Git, Python 3.10+ with venv), then runs
# install_shell.py. Linux, macOS (with Homebrew) and WSL.
#
#   ./install_shell.sh [career-folder]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

die() { echo "Error: $*" >&2; exit 1; }

# Run the tools rather than only looking them up: macOS ships stubs for both.
has_git() { git --version >/dev/null 2>&1; }

find_python() {
    local name
    for name in python3 python python3.14 python3.13 python3.12 python3.11 python3.10; do
        if "$name" -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
            command -v "$name"
            return 0
        fi
    done
    return 1
}

as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    elif command -v sudo >/dev/null 2>&1; then
        sudo "$@"
    else
        die "Installing packages needs root, and sudo is not available. Run as root: $*"
    fi
}

install_packages() { # "git" and/or "python"
    local wanted=" $* " packages=()
    if command -v apt-get >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python3 python3-venv)
        as_root apt-get update
        as_root apt-get install -y "${packages[@]}"
    elif command -v dnf >/dev/null 2>&1 || command -v yum >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python3)
        as_root "$(command -v dnf || command -v yum)" install -y "${packages[@]}"
    elif command -v pacman >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python)
        as_root pacman -S --needed --noconfirm "${packages[@]}"
    elif command -v zypper >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python3)
        as_root zypper --non-interactive install "${packages[@]}"
    elif command -v apk >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python3)
        as_root apk add "${packages[@]}"
    elif command -v brew >/dev/null 2>&1; then
        [[ $wanted == *" git "* ]] && packages+=(git)
        [[ $wanted == *" python "* ]] && packages+=(python)
        brew install "${packages[@]}"
    else
        die "No supported package manager found. Install $* yourself (on macOS, get Homebrew from https://brew.sh), then run this again."
    fi
}

missing=()
has_git || missing+=(git)
find_python >/dev/null || missing+=(python)

if [ "${#missing[@]}" -gt 0 ]; then
    echo "Installing missing prerequisites: ${missing[*]}"
    install_packages "${missing[@]}"
    hash -r
fi

has_git || die "Git is still not working after installation."
python="$(find_python)" || die "No Python 3.10+ with venv was found. Your system's packages may be too old; install a newer Python, then run this again."

exec "$python" "$SCRIPT_DIR/install_shell.py" "$@"
