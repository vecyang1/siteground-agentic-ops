#!/usr/bin/env python3
"""Provision and pin the persistent @automattic/mcp-wordpress-remote runtime for siteground-ops.

Avoids fragile ~/.npm/_npx/<hash> cache paths that can be evicted by npx or disk cleanups.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from siteground_ops import runner  # noqa: E402

PACKAGE_NAME = "@automattic/mcp-wordpress-remote"
DEFAULT_RUNTIME_DIR = Path.home() / ".config" / "siteground-ops" / "novamira-runtime"


def _resolve_node_bin(explicit: str | None = None) -> Path:
    candidates = [explicit] if explicit else ["/opt/homebrew/bin/node", shutil.which("node")]
    for raw in candidates:
        if not raw:
            continue
        path = Path(raw).expanduser()
        if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
            return path
    raise runner.RunnerError("Executable node binary not found.")


def _check_existing(manifest_path: Path) -> tuple[bool, str | None]:
    if not manifest_path.is_file():
        return False, "manifest_missing"
    if runner.novamira_runtime_is_ephemeral(manifest_path):
        return False, "ephemeral_npx_path"
    old_env = os.environ.get(runner.NOVAMIRA_RUNTIME_ENV)
    os.environ[runner.NOVAMIRA_RUNTIME_ENV] = str(manifest_path)
    try:
        runner._load_pinned_novamira_runtime()
        return True, None
    except runner.RunnerError as exc:
        return False, str(exc)
    finally:
        if old_env is None:
            os.environ.pop(runner.NOVAMIRA_RUNTIME_ENV, None)
        else:
            os.environ[runner.NOVAMIRA_RUNTIME_ENV] = old_env


def sync_runtime(
    *,
    runtime_dir: Path = DEFAULT_RUNTIME_DIR,
    manifest_path: Path | None = None,
    node_bin: str | None = None,
    check_only: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    target_manifest = (manifest_path or runner._runtime_manifest_path()).expanduser()
    target_runtime = runtime_dir.expanduser()

    valid, reason = _check_existing(target_manifest)
    if check_only:
        return {
            "ok": valid,
            "action": "check",
            "manifest_path": str(target_manifest),
            "runtime_root": str(target_runtime),
            "reason": reason,
        }

    if valid and not force:
        return {
            "ok": True,
            "action": "noop",
            "manifest_path": str(target_manifest),
            "runtime_root": str(target_runtime),
            "package_version": runner.PINNED_NOVAMIRA_MCP_VERSION,
        }

    resolved_node = _resolve_node_bin(node_bin)
    target_runtime.mkdir(parents=True, exist_ok=True)
    npm_bin = shutil.which("npm")
    if not npm_bin:
        raise runner.RunnerError("npm binary not found in PATH.")

    pkg_spec = f"{PACKAGE_NAME}@{runner.PINNED_NOVAMIRA_MCP_VERSION}"
    proc = subprocess.run(
        [
            npm_bin,
            "install",
            "--prefix",
            str(target_runtime),
            pkg_spec,
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise runner.RunnerError(f"npm install failed ({proc.returncode}): {proc.stderr.strip()}")

    proxy_path = target_runtime / "node_modules" / "@automattic" / "mcp-wordpress-remote" / "dist" / "proxy.js"
    tree_hash = runner._runtime_tree_hash(target_runtime)
    manifest_payload = {
        "schema_version": 1,
        "package_name": PACKAGE_NAME,
        "package_version": runner.PINNED_NOVAMIRA_MCP_VERSION,
        "runtime_root": str(target_runtime),
        "command": [str(resolved_node), str(proxy_path)],
        "tree_sha256": tree_hash,
    }

    target_manifest.parent.mkdir(parents=True, exist_ok=True)
    tmp_manifest = target_manifest.with_suffix(".json.tmp")
    tmp_manifest.write_text(json.dumps(manifest_payload, indent=2) + "\n", encoding="utf-8")
    tmp_manifest.replace(target_manifest)

    # Readback verification under fail-closed loader
    ok_after, reason_after = _check_existing(target_manifest)
    if not ok_after:
        raise runner.RunnerError(f"Readback verification failed after sync: {reason_after}")

    return {
        "ok": True,
        "action": "synced",
        "manifest_path": str(target_manifest),
        "runtime_root": str(target_runtime),
        "package_version": runner.PINNED_NOVAMIRA_MCP_VERSION,
        "tree_sha256": tree_hash,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sync persistent Novamira MCP runtime for siteground-ops.")
    ap.add_argument("--runtime-dir", type=Path, default=DEFAULT_RUNTIME_DIR)
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--node-bin", default=None)
    ap.add_argument("--check", action="store_true", help="Verify manifest and persistent path without modifying disk.")
    ap.add_argument("--force", action="store_true", help="Reinstall and re-pin even if current runtime is valid.")
    args = ap.parse_args(argv)

    try:
        res = sync_runtime(
            runtime_dir=args.runtime_dir,
            manifest_path=args.manifest,
            node_bin=args.node_bin,
            check_only=args.check,
            force=args.force,
        )
    except runner.RunnerError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1

    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
