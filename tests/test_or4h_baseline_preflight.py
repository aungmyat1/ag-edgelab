import configparser
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "or4h_preflight", Path(__file__).parents[1] / "scripts/or4h_baseline_preflight.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def valid_config():
    lines = ["[Common]", "Login=1144985", "Server=VTMarkets-Demo",
             "[Experts]", "AllowLiveTrading=0", "AllowDllImport=0", "[Tester]"]
    lines += [f"{key}={value}" for key, value in module.EXPECTED.items()]
    lines += ["ReplaceReport=0"]
    return "\n".join(lines)


def test_frozen_config_accepts_utf16():
    module.check_config(valid_config().encode("utf-16"))


@pytest.mark.parametrize("old,new", [
    ("Leverage=100", "Leverage=1:100"),
    ("Model=4", "Model=1"),
    ("Symbol=BTCUSD", "Symbol=BTCUSD-VIP"),
    ("ToDate=2026.10.01", "ToDate=2026.12.01"),
    ("UseCloud=0", "UseCloud=1"),
    ("AllowLiveTrading=0", "AllowLiveTrading=1"),
])
def test_drift_fails_closed(old, new):
    with pytest.raises(ValueError):
        module.check_config(valid_config().replace(old, new).encode())


def test_duplicate_key_is_not_silently_overridden():
    with pytest.raises(configparser.DuplicateOptionError):
        module.check_config((valid_config() + "\nLeverage=500").encode())


def test_default_inheritance_rejected():
    with pytest.raises(ValueError, match="inheritance"):
        module.check_config(("[DEFAULT]\nLeverage=100\n" + valid_config()).encode())


def test_source_tampering_rejected(tmp_path):
    files = [tmp_path / name for name in ("source", "binary", "preset", "prereg")]
    for path in files:
        path.write_text("tampered")
    with pytest.raises(ValueError, match="source identity"):
        module.receipt(*files)
