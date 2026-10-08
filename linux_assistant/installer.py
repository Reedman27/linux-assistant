"""Offer to install HTTrack from the system's official repositories (like `apt install` asking).

Only used by `mirror`. Nothing is installed without a yes from the user (or --yes), the
exact command is shown first, and the package is looked up in the repos before asking.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

PACKAGE = "httrack"

# binary -> (repo lookup, install). The lookup exits 0 when the package exists in the
# configured repos; `lookup_needs_output` is for tools that exit 0 even with no match.
PACKAGE_MANAGERS = [
    {"name": "apt", "binary": "apt-get", "lookup": ["apt-cache", "show", PACKAGE],
     "install": ["apt-get", "install", "-y", PACKAGE]},
    {"name": "pacman", "binary": "pacman", "lookup": ["pacman", "-Si", PACKAGE],
     "install": ["pacman", "-S", "--noconfirm", PACKAGE]},
    {"name": "dnf", "binary": "dnf", "lookup": ["dnf", "-q", "list", "--available", PACKAGE],
     "install": ["dnf", "install", "-y", PACKAGE]},
    {"name": "zypper", "binary": "zypper", "lookup": ["zypper", "-n", "info", PACKAGE],
     "install": ["zypper", "-n", "install", PACKAGE]},
    {"name": "apk", "binary": "apk", "lookup": ["apk", "search", "-e", PACKAGE],
     "lookup_needs_output": True, "install": ["apk", "add", PACKAGE]},
    {"name": "xbps", "binary": "xbps-install", "lookup": ["xbps-query", "-R", PACKAGE],
     "install": ["xbps-install", "-y", PACKAGE]},
    {"name": "portage", "binary": "emerge", "lookup": ["emerge", "-p", "-q", PACKAGE],
     "install": ["emerge", PACKAGE]},
]

MANUAL_HINT = (
    "Install HTTrack yourself, then re-run:\n"
    "  Debian/Ubuntu/Pop!_OS: sudo apt install httrack    Arch/Artix: sudo pacman -S httrack\n"
    "  Fedora: sudo dnf install httrack    Alpine: sudo apk add httrack\n"
    "  Gentoo: sudo emerge httrack         NixOS: add `httrack` to environment.systemPackages "
    "(or `nix-shell -p httrack`)"
)


def detect_package_manager(which=None):
    which = which or shutil.which
    for pm in PACKAGE_MANAGERS:
        if which(pm["binary"]):
            return pm
    return None


def privileged(cmd, euid=None, which=None):
    """Prefix sudo/doas when not root. Returns None if no way to elevate."""
    which = which or shutil.which
    euid = os.geteuid() if euid is None else euid
    if euid == 0:
        return list(cmd)
    for tool in ("sudo", "doas"):
        if which(tool):
            return [tool, *cmd]
    return None


def in_repos(pm, run=None) -> bool:
    run = run or subprocess.run
    try:
        res = run(pm["lookup"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if res.returncode != 0:
        return False
    return bool(res.stdout.strip()) if pm.get("lookup_needs_output") else True


def ensure_httrack(assume_yes=False, input_fn=input, run=None, which=None,
                   interactive=None, euid=None, is_nixos=None) -> bool:
    """Return True if httrack is available (installing it first if the user agrees)."""
    run = run or subprocess.run
    which = which or shutil.which
    if which("httrack"):
        return True
    interactive = sys.stdin.isatty() if interactive is None else interactive
    is_nixos = Path("/etc/NIXOS").exists() if is_nixos is None else is_nixos

    print("HTTrack is needed for `mirror` but is not installed.")
    if is_nixos:
        print(MANUAL_HINT)  # NixOS installs are declarative; don't imperatively modify it
        return False
    pm = detect_package_manager(which)
    if pm is None:
        print("No supported package manager found.\n" + MANUAL_HINT)
        return False
    if not in_repos(pm, run):
        print(f"`{PACKAGE}` was not found in your {pm['name']} repositories "
              "(you may need to refresh the package lists first).\n" + MANUAL_HINT)
        return False
    cmd = privileged(pm["install"], euid, which)
    if cmd is None:
        print("Need root to install packages and neither sudo nor doas is available.\n" + MANUAL_HINT)
        return False

    print(f"HTTrack is available in your {pm['name']} repositories. Install command:\n  {' '.join(cmd)}")
    if not assume_yes:
        if not interactive:
            print("Not running interactively, so not installing. Re-run with --yes to allow it.")
            return False
        try:
            answer = input_fn("Install HTTrack now? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            print("Skipping install.\n" + MANUAL_HINT)
            return False

    result = run(cmd)
    if result.returncode != 0 or not which("httrack"):
        print(f"Install failed (exit {result.returncode}).\n" + MANUAL_HINT)
        return False
    return True
