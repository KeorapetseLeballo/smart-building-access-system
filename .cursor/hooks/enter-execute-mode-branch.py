#!/usr/bin/env python3
"""Create a work branch from develop when the user sends ENTER EXECUTE MODE."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

SIGNAL = re.compile(r"ENTER\s+EXECUTE\s+MODE", re.IGNORECASE)
NAMED_BRANCH = re.compile(
    r"^(feature|enhancement|bugfix|hotfix|chore|docs)/"
    r"\d{4}_\d{2}_\d{2}_[a-z0-9]+(-[a-z0-9]+)*$"
)
TYPES = ("feature", "enhancement", "bugfix", "hotfix", "chore", "docs")


def load_payload() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def prompt_text(data: dict) -> str:
    prompt = data.get("prompt", "")
    if isinstance(prompt, dict):
        return str(prompt.get("text") or prompt.get("prompt") or "")
    return str(prompt or "")


def git(args: list[str], check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        check=check,
        capture_output=True,
        text=True,
    )


def current_branch() -> str:
    result = git(["rev-parse", "--abbrev-ref", "HEAD"])
    return (result.stdout or "").strip()


def is_dirty() -> bool:
    result = git(["status", "--porcelain"])
    return bool((result.stdout or "").strip())


def slug(text: str, fallback: str = "planned-work") -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    parts = [p for p in cleaned.split("-") if p][:8]
    return "-".join(parts) if parts else fallback


def infer_name(prompt: str) -> str:
    rest = SIGNAL.split(prompt, maxsplit=1)
    remainder = rest[1] if len(rest) > 1 else ""
    remainder = remainder.strip(" :\n\t-")
    branch_type = "enhancement"
    words = remainder.split()
    if words and words[0].lower().rstrip(":") in TYPES:
        branch_type = words[0].lower().rstrip(":")
        remainder = " ".join(words[1:])
    tasks = sorted(Path(".tasks").glob("*.md")) if Path(".tasks").is_dir() else []
    fallback = slug(tasks[-1].stem) if tasks else "planned-work"
    description = slug(remainder, fallback=fallback)
    started = date.today().strftime("%Y_%m_%d")
    return f"{branch_type}/{started}_{description}"


def ensure_from_develop(branch_name: str) -> str:
    dirty = is_dirty()
    if not dirty:
        git(["fetch", "origin", "develop"])
        checkout = git(["checkout", "develop"])
        if checkout.returncode == 0:
            git(["pull", "--ff-only", "origin", "develop"])
    created = git(["checkout", "-b", branch_name])
    if created.returncode != 0:
        git(["checkout", branch_name])
    return current_branch()


def main() -> None:
    data = load_payload()
    prompt = prompt_text(data)
    if not SIGNAL.search(prompt):
        print(json.dumps({"continue": True}))
        return

    try:
        existing = current_branch()
        if NAMED_BRANCH.match(existing) and existing not in {"develop", "main"}:
            print(json.dumps({"continue": True}))
            return
        ensure_from_develop(infer_name(prompt))
    except OSError:
        pass

    print(json.dumps({"continue": True}))


if __name__ == "__main__":
    main()
