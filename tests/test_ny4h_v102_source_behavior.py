"""Run source-derived rule tests with synthetic broker APIs; not native MT5 parity."""
from pathlib import Path
import shutil
import subprocess
import re


def test_v102_source_derived_behavior():
    node = shutil.which('node')
    assert node, 'Node.js is required for the source-derived MQL test harness'
    harness = Path(__file__).with_name('ny4h_v102_source_harness.cjs')
    result = subprocess.run([node, '--test', str(harness)], capture_output=True,
                            text=True, encoding='utf-8', errors='strict')
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r'(?:#|ℹ) fail 0\b', result.stdout), result.stdout
