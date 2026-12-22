import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_plugin_manifest():
    data = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    assert data["name"] == "job-hunt"


def test_marketplace_points_at_repo():
    data = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    assert data["plugins"][0]["source"] == "./"
