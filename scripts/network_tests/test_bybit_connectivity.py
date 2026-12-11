"""Explicit-only network suite: excluded by default testpaths=['tests']."""
import json
import os
from pathlib import Path

import pytest

from ag_edgelab.data.authority.sources.bybit_validation import run_validation

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(os.environ.get("AG_EDGELAB_BYBIT_PUBLIC_SMOKE") != "1",
                    reason="public network test requires explicit opt-in")
def test_authorized_public_connectivity_and_cache_replay():
    cache_root = os.environ.get("AG_EDGELAB_BYBIT_SMOKE_CACHE")
    assert cache_root, "explicit external cache root required"
    fixture = json.loads((ROOT / "config/validation/bybit_wp21_fixture.json").read_text(encoding="utf-8"))
    authority = json.loads((ROOT / "config/governance/oos_access_log.json").read_text(encoding="utf-8"))
    result = run_validation(fixture, authority, Path(cache_root), network_opt_in=True)
    assert result["status"] == "VALIDATED_NOT_ADMITTED"
    assert not result["research_evidence_admitted"]
