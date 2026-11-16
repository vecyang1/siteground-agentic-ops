from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

import siteground_ops.runner as runner
from siteground_ops.cli import main
from siteground_ops.config import SiteConfig

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "sync_novamira_runtime.py"


def _load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_novamira_runtime", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_runtime_tree(runtime: Path) -> Path:
    pkg = runtime / "node_modules" / "@automattic" / "mcp-wordpress-remote"
    (pkg / "dist").mkdir(parents=True, exist_ok=True)
    (pkg / "package.json").write_text(
        json.dumps({"name": "@automattic/mcp-wordpress-remote", "version": "0.3.5"}),
        encoding="utf-8",
    )
    proxy = pkg / "dist" / "proxy.js"
    proxy.write_text("// stub proxy\n", encoding="utf-8")
    return proxy


def test_ephemeral_npx_detection_and_warnings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    npx_runtime = tmp_path / ".npm" / "_npx" / "2f0a5d770906db25"
    proxy = _make_runtime_tree(npx_runtime)
    manifest = tmp_path / "novamira-runtime.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "package_name": "@automattic/mcp-wordpress-remote",
                "package_version": "0.3.5",
                "runtime_root": str(npx_runtime),
                "command": [sys.executable, str(proxy)],
                "tree_sha256": runner._runtime_tree_hash(npx_runtime),
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("SITEGROUND_OPS_NOVAMIRA_RUNTIME", str(manifest))
    assert runner.novamira_runtime_is_ephemeral() is True

    site = SiteConfig(
        site_id="v44",
        label="V44",
        environment="staging",
        adapter="novamira_mcp",
        env_file=None,
        key_file=None,
        remote_path=None,
        credential_pointer="novamira",
        recovery_pointer="backup",
        public_url="https://vectory44.sg-host.com",
        novamira_server="novamira-v44",
    )
    warnings = runner.novamira_runtime_warnings([site])
    assert len(warnings) == 1
    assert "sync_novamira_runtime.py" in warnings[0]

    sync_mod = _load_sync_module()
    res = sync_mod.sync_runtime(runtime_dir=npx_runtime, manifest_path=manifest, check_only=True)
    assert res["ok"] is False
    assert res["reason"] == "ephemeral_npx_path"


def test_persistent_runtime_check_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    persistent_runtime = tmp_path / "novamira-runtime"
    proxy = _make_runtime_tree(persistent_runtime)
    manifest = tmp_path / "novamira-runtime.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "package_name": "@automattic/mcp-wordpress-remote",
                "package_version": "0.3.5",
                "runtime_root": str(persistent_runtime),
                "command": [sys.executable, str(proxy)],
                "tree_sha256": runner._runtime_tree_hash(persistent_runtime),
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("SITEGROUND_OPS_NOVAMIRA_RUNTIME", str(manifest))
    assert runner.novamira_runtime_is_ephemeral() is False
    assert runner.novamira_runtime_warnings() == []

    sync_mod = _load_sync_module()
    res = sync_mod.sync_runtime(runtime_dir=persistent_runtime, manifest_path=manifest, check_only=True)
    assert res["ok"] is True
    assert res["reason"] is None


def test_cron_inspect_guides_to_sync_script_when_runtime_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg = tmp_path / "sites.json"
    cfg.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "portal_accounts": {},
                "sites": {
                    "v44": {
                        "label": "V44",
                        "environment": "staging",
                        "adapter": "novamira_mcp",
                        "novamira_server": "novamira-v44",
                        "credential_pointer": "novamira",
                        "recovery_pointer": "backup",
                        "public_url": "https://vectory44.sg-host.com",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("SITEGROUND_OPS_NOVAMIRA_RUNTIME", str(tmp_path / "missing-runtime.json"))
    rc = main(["--config", str(cfg), "cron", "inspect", "v44"])
    assert rc == 1
    out = json.loads(capsys.readouterr().out)
    assert out["diagnostics"]["code"] == "cron_inspect_failed"
    assert "novamira_runtime" in out["diagnostics"]["message"]
    assert "sync_novamira_runtime.py" in out["safe_next_action"]
