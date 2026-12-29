#!/usr/bin/env python3
"""Install LearnHarness prompt overrides into a LearnHarness data directory."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMPTS_SRC = ROOT / "prompts"
SWITCHES_FILE = ROOT / "settings.prompt-overrides.json"


def candidate_data_dirs() -> list[Path]:
    home = Path.home()
    candidates: list[Path] = []
    env_dir = os.environ.get("LH_DATA_DIR")
    if env_dir:
        candidates.append(Path(env_dir).expanduser())
    candidates.append(home / "Applications" / "LearnHarness" / "shared" / "data")
    system = platform.system()
    if system == "Darwin":
        candidates.append(home / "Library" / "Application Support" / "LearnHarness" / "data")
    elif system == "Windows":
        appdata = os.environ.get("APPDATA")
        if appdata:
            candidates.append(Path(appdata) / "LearnHarness" / "data")
    else:
        candidates.append(home / ".config" / "LearnHarness" / "data")
    candidates.append(Path.cwd() / "data")
    return candidates


def find_data_dir(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.exists():
            raise SystemExit(f"Data directory does not exist: {path}")
        return path

    existing = [p for p in candidate_data_dirs() if p.is_dir()]
    if not existing:
        searched = "\n".join(f"  - {p}" for p in candidate_data_dirs())
        raise SystemExit(
            "Could not find a LearnHarness data directory. Launch LearnHarness once "
            "so it creates its data directory, or pass --data-dir PATH.\nSearched:\n"
            + searched
        )
    # Prefer a directory that already contains a LearnHarness settings.json.
    for path in existing:
        if (path / "settings.json").is_file():
            return path.resolve()
    return existing[0].resolve()


def backup_path(target: Path, suffix: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return target.with_name(f"{target.name}.before-prompt-overrides-{stamp}.{suffix}")


def install(data_dir: Path, dry_run: bool) -> None:
    if not PROMPTS_SRC.is_dir():
        raise SystemExit(f"Prompt source directory not found: {PROMPTS_SRC}")
    if not SWITCHES_FILE.is_file():
        raise SystemExit(f"Switch file not found: {SWITCHES_FILE}")

    switches = json.loads(SWITCHES_FILE.read_text(encoding="utf-8"))
    prompt_switches = switches["agent"]["prompts"]
    files = sorted(p for p in PROMPTS_SRC.rglob("*.md") if p.is_file())
    if not files:
        raise SystemExit(f"No prompt files found under {PROMPTS_SRC}")

    settings_path = data_dir / "settings.json"
    prompts_dest = data_dir / "prompts"

    print(f"LearnHarness data directory: {data_dir}")
    print(f"Prompt files to install:     {len(files)}")
    print(f"Prompt switches to enable:   {len(prompt_switches)}")

    if dry_run:
        print("\nDry run: no files were changed.")
        return

    if prompts_dest.exists():
        backup = backup_path(prompts_dest, "backup")
        shutil.copytree(prompts_dest, backup)
        print(f"Backed up existing prompts:  {backup}")

    data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PROMPTS_SRC, prompts_dest, dirs_exist_ok=True)
    print(f"Copied prompt files to:      {prompts_dest}")

    if settings_path.exists():
        backup = backup_path(settings_path, "bak")
        shutil.copy2(settings_path, backup)
        print(f"Backed up settings.json:     {backup}")
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    else:
        settings = {"version": 1}

    if not isinstance(settings, dict):
        raise SystemExit(f"Unexpected settings.json root (expected object): {settings_path}")

    agent = settings.get("agent")
    if agent is None:
        agent = {}
        settings["agent"] = agent
    if not isinstance(agent, dict):
        raise SystemExit(f"Unexpected settings.json agent field: {settings_path}")

    existing_prompts = agent.get("prompts")
    if existing_prompts is None:
        existing_prompts = {}
        agent["prompts"] = existing_prompts
    if not isinstance(existing_prompts, dict):
        raise SystemExit(f"Unexpected settings.json agent.prompts field: {settings_path}")

    existing_prompts.update(prompt_switches)
    payload = json.dumps(settings, indent="\t", ensure_ascii=False)
    mode = settings_path.stat().st_mode & 0o777 if settings_path.exists() else 0o600
    fd, tmp_name = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(data_dir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.chmod(tmp_name, mode)
        os.replace(tmp_name, settings_path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise

    print(f"Updated settings switches:   {settings_path}")
    print("\nDone. Restart LearnHarness if it is currently running.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the LearnHarness prompt overrides into a LearnHarness data directory."
    )
    parser.add_argument(
        "--data-dir",
        metavar="PATH",
        help="LearnHarness data directory containing settings.json (default: auto-detect).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be installed without changing any files.",
    )
    args = parser.parse_args()
    data_dir = find_data_dir(args.data_dir)
    install(data_dir, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
