"""The CD marketplace bump points the organization plugin entry at a released plugin commit."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from tests.loaders import load_plugin, organization_root

_PATH = organization_root() / ".github" / "scripts" / "bump_marketplace.py"
_SPEC = importlib.util.spec_from_file_location("bump_marketplace", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
bump_marketplace = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(bump_marketplace)

SHA = "a" * 40


def test_bump_creates_then_updates_the_entry(tmp_path: Path) -> None:
    plugin = load_plugin()
    path = tmp_path / ".github" / "plugin" / "marketplace.json"
    assert bump_marketplace.main([str(path), "poesis-saf-preview", "1.0.0-alpha.2", "plugin-v1.0.0-alpha.2", SHA]) == 0
    catalogue = json.loads(path.read_text(encoding="utf-8"))
    assert catalogue["name"] == "poesis-saf-preview"
    assert catalogue["plugins"] == [
        {
            "name": plugin["name"],
            "version": "1.0.0-alpha.2",
            "description": plugin["description"],
            "source": {"source": "github", "repo": "poesis-cloud/saf-agentic-organization", "ref": "plugin-v1.0.0-alpha.2", "sha": SHA},
            "license": "Apache-2.0",
            "keywords": plugin["keywords"],
        }
    ]
    harness = {"name": "poesis-saf-agentic-harness", "version": "1.0.0"}
    catalogue["plugins"].insert(0, harness)
    path.write_text(json.dumps(catalogue), encoding="utf-8")
    bump_marketplace.bump(path, "ignored", "1.0.0", "plugin-v1.0.0", "b" * 40)
    catalogue = json.loads(path.read_text(encoding="utf-8"))
    assert catalogue["name"] == "poesis-saf-preview"
    assert catalogue["plugins"][0] == harness
    assert catalogue["plugins"][1]["version"] == "1.0.0"
    assert catalogue["plugins"][1]["source"]["sha"] == "b" * 40


def test_the_claude_code_catalogue_gets_an_https_url_source(tmp_path: Path) -> None:
    """saf-marketplace#13: `claude plugin update` clones a `github` source over SSH with no HTTPS
    fallback; a git `url` over HTTPS (same ref and sha) updates without SSH."""
    path = tmp_path / ".claude-plugin" / "marketplace.json"
    assert bump_marketplace.main([str(path), "poesis-saf-preview", "1.0.0-alpha.6", "claude-plugin-v1.0.0-alpha.6", SHA]) == 0
    entry = json.loads(path.read_text(encoding="utf-8"))["plugins"][0]
    assert entry["source"] == {
        "source": "url",
        "url": "https://github.com/poesis-cloud/saf-agentic-organization.git",
        "ref": "claude-plugin-v1.0.0-alpha.6",
        "sha": SHA,
    }


def test_bump_usage() -> None:
    assert bump_marketplace.main(["m.json", "poesis-saf", "1.0.0", "plugin-v1.0.0", "short"]) == 2
