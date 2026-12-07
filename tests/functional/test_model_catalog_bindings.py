"""Every catalog model is one each harness host adapter can dispatch.

`resolve-step-model` ranks every profile in `conf/model-profiles.conf.yaml` and returns the
winner. Each harness adapter refuses, at every hook load, a catalogue naming a slug its
`models.yaml` does not bind, which denies every governed tool call. So the catalog may only
hold slugs that every adapter in the harness checkout binds in its `models.yaml`.

The harness checkout is the latest one. The oldest release `conf/harness.conf.yaml` admits must
bind them too, or a user on that release is told the pair is compatible and gets every governed
tool call denied.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml
from packaging.specifiers import SpecifierSet
from packaging.version import Version

from tests.conftest import HARNESS_SRC, ORG_ROOT

HARNESS_ROOT = HARNESS_SRC.parent
ADAPTER_MODELS = sorted((HARNESS_ROOT / "adapters").glob("*/models.yaml"))


def _catalog() -> set[str]:
    data = yaml.safe_load((ORG_ROOT / "conf" / "model-profiles.conf.yaml").read_text(encoding="utf-8"))
    return {profile["slug"] for profile in data["modelProfiles"]}


def test_the_harness_checkout_ships_host_model_bindings() -> None:
    assert ADAPTER_MODELS, f"no adapters/*/models.yaml under {HARNESS_SRC.parent}"


@pytest.mark.parametrize("models", ADAPTER_MODELS, ids=lambda path: path.parent.name)
def test_every_catalog_model_is_bound_by_the_host_adapter(models: Path) -> None:
    bindings = yaml.safe_load(models.read_text(encoding="utf-8"))["modelBindings"]
    assert sorted(_catalog() - set(bindings)) == []


def _harness_git(*arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(HARNESS_ROOT), *arguments], check=True, capture_output=True, encoding="utf-8"
    ).stdout


def _minimum_harness() -> Version:
    data = yaml.safe_load((ORG_ROOT / "conf" / "harness.conf.yaml").read_text(encoding="utf-8"))
    (minimum,) = [Version(bound.version) for bound in SpecifierSet(data["require"]) if bound.operator == ">="]
    return minimum


def test_the_minimum_harness_release_binds_every_catalog_model() -> None:
    minimum = _minimum_harness()
    releases = {Version(tag): tag for tag in _harness_git("tag", "--list", "v[0-9]*").split()}
    assert minimum in releases, f"no tag of harness {minimum} in {HARNESS_ROOT}: fetch its tags, or release it first"
    tag = releases[minimum]
    files = _harness_git("ls-tree", "-r", "--name-only", tag, "adapters").splitlines()
    bindings = [file for file in files if file.endswith("/models.yaml")]
    assert bindings, f"harness {tag} ships no adapters/*/models.yaml"
    unbound = {
        file: sorted(_catalog() - set(yaml.safe_load(_harness_git("show", f"{tag}:{file}"))["modelBindings"]))
        for file in bindings
    }
    assert unbound == {file: [] for file in bindings}
