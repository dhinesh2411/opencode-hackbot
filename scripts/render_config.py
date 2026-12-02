#!/usr/bin/env python3
"""Render the portable OpenCode config templates for the current machine.

- replaces __HOME__ with the real home directory
- validates the JSON
- disables local MCP servers whose executable / jar / cwd is missing, so a fresh
  install starts clean instead of logging one failed spawn per unavailable MCP
- never overwrites an existing config unless --force
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

TEMPLATES = ("opencode.json", "opencode.jsonc")


def is_local(entry: dict) -> bool:
    return entry.get("type", "local") == "local"


def missing_path_reason(entry: dict) -> str | None:
    """Return a human reason when a local MCP cannot start on this machine."""
    command = entry.get("command") or []
    if not command:
        return "empty command"

    cwd = entry.get("cwd")
    if cwd:
        expanded = os.path.expanduser(cwd)
        if not os.path.isdir(expanded):
            return f"cwd missing: {cwd}"

    for token in command:
        if not isinstance(token, str):
            continue
        if token.startswith("-"):
            continue
        # Only treat absolute/~ paths as file dependencies. Bare names are
        # resolved from PATH; URLs and plain arguments are ignored.
        if token.startswith("~") or (token.startswith("/") and not token.startswith("//")):
            expanded = os.path.expanduser(token)
            if not os.path.exists(expanded):
                return f"path missing: {token}"
            if os.access(expanded, os.X_OK) is False and os.path.isfile(expanded):
                # Non-executable data files (jars, .py) are fine; only the
                # first token needs to be executable.
                if token == command[0]:
                    return f"not executable: {token}"

    exe = command[0]
    if not (exe.startswith("/") or exe.startswith("~")):
        if shutil.which(exe) is None:
            return f"executable not found on PATH: {exe}"
    elif not os.access(os.path.expanduser(exe), os.X_OK):
        return f"not executable: {exe}"
    return None


def iter_mcp_entries(cfg: dict):
    """Yield (container, name, entry) for both flat and `mcp.servers` layouts."""
    mcp = cfg.get("mcp") or {}
    for name, entry in mcp.items():
        if isinstance(entry, dict) and "command" in entry:
            yield mcp, name, entry
    servers = mcp.get("servers") or {}
    if isinstance(servers, dict):
        for name, entry in servers.items():
            if isinstance(entry, dict) and "command" in entry:
                yield servers, name, entry


def render(repo: Path, target: Path, force: bool, dry_run: bool) -> int:
    home = str(Path.home())
    written = 0
    disabled: list[str] = []

    for name in TEMPLATES:
        src = repo / "config" / name
        dst = target / name
        if not src.is_file():
            print(f"! template missing: {src}", file=sys.stderr)
            return 1
        text = (
            src.read_text()
            .replace("__CONFIG_DIR__", str(target))
            .replace("__HOME__", home)
        )
        try:
            cfg = json.loads(text)
        except json.JSONDecodeError as exc:
            print(f"! rendered {name} is invalid JSON: {exc}", file=sys.stderr)
            return 1

        for _container, mcp_name, entry in iter_mcp_entries(cfg):
            if not is_local(entry) or entry.get("enabled") is False:
                continue
            reason = missing_path_reason(entry)
            if reason:
                entry["enabled"] = False
                disabled.append(f"{name}:{mcp_name} ({reason})")

        rendered = json.dumps(cfg, indent=2) + "\n"
        if dst.exists() and not force:
            print(f"= keep existing {dst} (use --force to overwrite)")
            continue
        if dry_run:
            print(f"would write {dst}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(rendered)
            print(f"+ wrote {dst}")
        written += 1

    if disabled:
        print("\nDisabled unavailable local MCP servers (install them, then re-enable):")
        for item in disabled:
            print(f"  - {item}")
    if dry_run:
        print("\n(dry run: no files changed)")
    else:
        print(f"\nConfig files written: {written}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    return render(args.repo, args.target, args.force, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
