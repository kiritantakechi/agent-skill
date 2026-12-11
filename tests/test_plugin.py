"""The plugin's manifests, against the layout and the skills."""

import json
lazy from pathlib import Path

import pytest

from agent_skill.checks import plugin as mod
from agent_skill.ids import Location
from agent_skill.layout import PLUGIN, SKILLS
from agent_skill.model import Skill, Tree
from agent_skill.report import Level
from structure_fixture import build
lazy from agent_skill.report import Finding

MANIFEST = {
    "name": PLUGIN.name,
    "displayName": "Demo",
    "version": "1.0.0",
    "license": "MIT",
    "icon": "./icon.png",
}
ENTRY = {"name": PLUGIN.name, "source": f"./{PLUGIN.as_posix()}"}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a repository laid out as this one, holding the demo."""
    build(tmp_path / SKILLS)
    write(tmp_path / PLUGIN / mod.MANIFEST, MANIFEST)
    write(tmp_path / mod.MARKETPLACE, {"name": "m", "owner": {}, "plugins": [ENTRY]})
    (tmp_path / "LICENSE").write_text("MIT\n")
    (tmp_path / PLUGIN / "icon.png").write_bytes(b"\x89PNG")
    monkeypatch.setattr(mod, "have", lambda _tool: False)
    return tmp_path


def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def failed(repo: Path) -> list[Finding]:
    skill = Skill(repo / SKILLS / "demo-style")
    return [f for f in mod.plugin(Tree.of([skill])) if f.level is Level.FAIL]


def failures(repo: Path) -> list[str]:
    return [f.message for f in failed(repo)]


def test_a_conforming_plugin_only_waits_for_the_validator(repo: Path) -> None:
    skill = Skill(repo / SKILLS / "demo-style")
    assert [f.level for f in mod.plugin(Tree.of([skill]))] == [Level.UNRUN]


def test_a_manifest_naming_another_plugin(repo: Path) -> None:
    write(repo / PLUGIN / mod.MANIFEST, MANIFEST | {"name": "other"})
    assert failures(repo) == [f"names the plugin 'other', not {PLUGIN.name!r}"]


def test_a_version_stated_twice(repo: Path) -> None:
    market = {"name": "m", "owner": {}, "plugins": [ENTRY | {"version": "1.0.0"}]}
    write(repo / mod.MARKETPLACE, market)
    assert any("states a `version` for the plugin" in m for m in failures(repo))


def test_no_license_file(repo: Path) -> None:
    (repo / "LICENSE").unlink()
    assert failures(repo) == ["needs both a `license` and a LICENSE file at the root"]


def test_no_display_name(repo: Path) -> None:
    write(repo / PLUGIN / mod.MANIFEST, MANIFEST | {"displayName": ""})
    assert failures(repo) == [
        "states no `displayName`, so every listing shows the id instead"
    ]


@pytest.mark.parametrize(
    ("icon", "said"),
    [
        (None, "names no `icon`"),
        ("icon.png", "not a `./` path"),
        ("./../icon.png", "climbs out of the plugin"),
        ("./.claude-plugin/icon.png", "where only the manifest goes"),
        ("./logo.png", "which is no file in the plugin"),
    ],
)
def test_an_icon_no_listing_shows(repo: Path, icon: str | None, said: str) -> None:
    """The icon is a `./` path to a file not beside the manifest.

    The plugin's first icon lay beside the manifest, named by nothing,
    and no listing showed it.
    """
    manifest = {k: v for k, v in MANIFEST.items() if k != "icon"}
    write(
        repo / PLUGIN / mod.MANIFEST,
        manifest | ({} if icon is None else {"icon": icon}),
    )
    (repo / PLUGIN / mod.MANIFEST.parent / "icon.png").write_bytes(b"\x89PNG")
    [found] = failed(repo)
    assert said in found.message, found
    assert found.branch == mod.MANIFEST_ICON


def test_a_skill_the_checks_do_not_read(repo: Path) -> None:
    stray = repo / SKILLS / "stray-style"
    stray.mkdir()
    (stray / "SKILL.md").write_text("---\nname: stray-style\n---\n")
    assert any(
        "the plugin ships ['demo-style', 'stray-style']" in m for m in failures(repo)
    )


@pytest.mark.parametrize("where", [PLUGIN / mod.MANIFEST, mod.MARKETPLACE])
@pytest.mark.parametrize(
    ("text", "said"),
    [('{"name": ,}', "is not JSON"), ("[]", "is JSON, but not an object")],
)
def test_a_manifest_that_reads_as_nothing_fails(
    repo: Path, where: Path, text: str, said: str
) -> None:
    """A file that is there and holds no object is a finding.

    Only a missing one used to be: the rest returned before anything
    read them, and the check passed having compared nothing.
    """
    (repo / where).write_text(text)
    [found] = failed(repo)
    assert found.message.startswith(said), found
    assert found.where == Location(file=where.as_posix())
