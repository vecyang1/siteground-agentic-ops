from __future__ import annotations

import os
from pathlib import Path
import pytest


@pytest.fixture(autouse=True)
def isolate_quota_ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure all test runs isolate SQLite ledger to tmp_path to prevent polluting production ~/.config/siteground-ops/quota_ledger.db."""
    test_db = tmp_path / "test_isolated_quota_ledger.db"
    monkeypatch.setenv("OPS_QUOTA_LEDGER_PATH", str(test_db))
