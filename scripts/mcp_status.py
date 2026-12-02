#!/usr/bin/env python3
"""Print the availability status of every configured local MCP server."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_config import iter_mcp_entries, missing_path_reason  # noqa: E402

CONFIGS = ("opencode.json", "opencode.jsonc")


def main() -> int:
    config_dir = Path(os.environ.get("OPENCODE_CONFIG_DIR", "~/.config/opencode")).expanduser()
    if len(sys.argv) > 1:
        config_dir = Path(sys.argv[1]).expanduser()

    rows: list[tuple[str, str, str, str]] = []
    for name in CONFIGS:
        path = config_dir / name
        if not path.is_file():
            rows.append((name, "-", "MISSING", str(path)))
            continue
        try:
            cfg = json.loads(path.read_text())
        except Exception as exc:  # noqa: BLE001 - report any parse failure
            rows.append((name, "-", "INVALID", str(exc)))
            continue
        for _container, mcp_name, entry in iter_mcp_entries(cfg):
            if entry.get("enabled") is False:
                rows.append((name, mcp_name, "DISABLED", "enabled=false"))
                continue
            if entry.get("type", "local") != "local":
                rows.append((name, mcp_name, "REMOTE", entry.get("url", "")))
                continue
            reason = missing_path_reason(entry)
            rows.append((name, mcp_name, "BROKEN" if reason else "OK", reason or ""))

    if not rows:
        print("No MCP servers found.")
        return 0

    w1 = max(len(r[0]) for r in rows)
    w2 = max(len(r[1]) for r in rows)
    w3 = max(len(r[2]) for r in rows)
    print(f"{'config':<{w1}}  {'mcp':<{w2}}  {'status':<{w3}}  detail")
    for name, mcp, status, detail in rows:
        print(f"{name:<{w1}}  {mcp:<{w2}}  {status:<{w3}}  {detail}")
    broken = [r for r in rows if r[2] in ("BROKEN", "INVALID", "MISSING")]
    print(f"\n{len(rows)} MCP entries, {len(broken)} needing attention.")
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
