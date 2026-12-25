"""The plugin's manifests, against the layout and the skills."""

import json
lazy from pathlib import Path
lazy from typing import Final

import pytest

from agent_skill.checks import plugin as mod
from agent_skill.ids import Location
from agent_skill.layout import CHANGELOG, PLUGIN, SKILLS
from agent_skill.model import Skill, Tree
from agent_skill.report import Level
from support import build
lazy from agent_skill.report import Finding

CLAUDE: Final = frozendict(
    {
        "name": PLUGIN.name,
        "displayName": "Demo",
        "version": "1.0.0",
        "license": "MIT",
        "icon": "./icon.png",
    }
)
ENTRY: Final = frozendict({"name": PLUGIN.name, "source": f"./{PLUGIN.as_posix()}"})
#: Antigravity's manifest for the same plugin: the shared fields as
#: `CLAUDE` states them, and the icon as its logo.
ANTIGRAVITY: Final = frozendict(
    {
        "$schema": mod.ANTIGRAVITY_SCHEMA_URL,
        **{k: v for k, v in CLAUDE.items() if k != "icon"},
        "logo": "icon.png",
    }
)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a repository laid out as this one, holding the demo."""
    build(tmp_path / SKILLS)
    write(tmp_path / PLUGIN / mod.CLAUDE_MANIFEST, CLAUDE)
    write(tmp_path / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY)
    write(tmp_path / mod.MARKETPLACE, {"name": "m", "owner": {}, "plugins": [ENTRY]})
    (tmp_path / "LICENSE").write_text("MIT\n")
    (tmp_path / CHANGELOG).write_text(f"## {CLAUDE['version']}\n\nThe demo.\n")
    (tmp_path / PLUGIN / "icon.png").write_bytes(b"\x89PNG")
    monkeypatch.setattr(mod, "have", lambda _tool: False)
    return tmp_path


def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def both(repo: Path, fields: dict[str, object]) -> None:
    """Write `fields` into both plugin manifests, which still agree."""
    write(repo / PLUGIN / mod.CLAUDE_MANIFEST, CLAUDE | fields)
    write(repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY | fields)


def png(width: int, height: int) -> bytes:
    """Return the start of a PNG of that size: signature and header."""
    header = width.to_bytes(4) + height.to_bytes(4) + bytes(5)
    return mod.PNG + len(header).to_bytes(4) + mod.IHDR + header


def failed(repo: Path) -> list[Finding]:
    skill = Skill(repo / SKILLS / "demo-style")
    return [f for f in mod.plugin.fn(Tree.of([skill])) if f.level is Level.FAIL]


def failures(repo: Path) -> list[str]:
    return [f.message for f in failed(repo)]


def test_a_conforming_plugin_only_waits_for_the_validator(repo: Path) -> None:
    skill = Skill(repo / SKILLS / "demo-style")
    assert [f.level for f in mod.plugin.fn(Tree.of([skill]))] == [Level.UNRUN]


def test_a_manifest_naming_another_plugin(repo: Path) -> None:
    both(repo, {"name": "other"})
    assert failures(repo) == [f"names the plugin 'other', not {PLUGIN.name!r}"]


def test_a_version_stated_twice(repo: Path) -> None:
    market = {"name": "m", "owner": {}, "plugins": [ENTRY | {"version": "1.0.0"}]}
    write(repo / mod.MARKETPLACE, market)
    assert any("states a `version` for the plugin" in m for m in failures(repo))


def test_a_version_the_changelog_says_nothing_of(repo: Path) -> None:
    both(repo, {"version": "1.1.0"})
    [found] = failed(repo)
    assert "has nothing under `## 1.1.0`" in found.message
    assert found.branch == mod.CHANGELOG_ENTRY


def test_no_changelog(repo: Path) -> None:
    (repo / CHANGELOG).unlink()
    assert [f.branch for f in failed(repo)] == [mod.CHANGELOG_ENTRY]


def test_no_license_file(repo: Path) -> None:
    (repo / "LICENSE").unlink()
    assert failures(repo) == ["needs both a `license` and a LICENSE file at the root"]


def test_no_display_name(repo: Path) -> None:
    both(repo, {"displayName": ""})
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
    """The icon is a `./` path to a file not beside the manifest."""
    manifest = {k: v for k, v in CLAUDE.items() if k != "icon"}
    write(
        repo / PLUGIN / mod.CLAUDE_MANIFEST,
        manifest | ({} if icon is None else {"icon": icon}),
    )
    (repo / PLUGIN / mod.CLAUDE_MANIFEST.parent / "icon.png").write_bytes(b"\x89PNG")
    [found] = failed(repo)
    assert said in found.message, found
    assert found.branch == mod.CLAUDE_ICON


def test_a_skill_the_checks_do_not_read(repo: Path) -> None:
    stray = repo / SKILLS / "stray-style"
    stray.mkdir()
    (stray / "SKILL.md").write_text("---\nname: stray-style\n---\n")
    assert any(
        "the plugin ships ['demo-style', 'stray-style']" in m for m in failures(repo)
    )


@pytest.mark.parametrize(
    "where",
    [PLUGIN / mod.CLAUDE_MANIFEST, mod.MARKETPLACE, PLUGIN / mod.ANTIGRAVITY_MANIFEST],
)
@pytest.mark.parametrize(
    ("text", "said"),
    [('{"name": ,}', "is not JSON"), ("[]", "is JSON, but not an object")],
)
def test_a_manifest_that_reads_as_nothing_fails(
    repo: Path, where: Path, text: str, said: str
) -> None:
    """A file that is there and holds no object is a finding.

    Not only a missing one: a file that returned before anything read it
    would let the check pass having compared nothing.
    """
    (repo / where).write_text(text)
    [found] = failed(repo)
    assert found.message.startswith(said), found
    assert found.where == Location(file=where.as_posix())


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        ({"icon": "./icon.png"}, "states `icon`, which Antigravity's schema"),
        ({"category": "development"}, "states `category`, which Antigravity's"),
        ({"$schema": "https://example.com/plugin.json"}, "names the schema"),
        ({"suggestedPrompts": ["a", "b", "c", "d"]}, "not at most 3 prompts"),
        ({"suggestedPrompts": ["a", " "]}, "not at most 3 prompts"),
        ({"suggestedPrompts": "a"}, "not at most 3 prompts"),
    ],
)
def test_an_antigravity_manifest_outside_its_schema(
    repo: Path, fields: dict[str, object], said: str
) -> None:
    """Antigravity's schema is closed, and `agy` cannot run in CI."""
    write(repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY | fields)
    [found] = failed(repo)
    assert said in found.message, found
    assert found.branch == mod.ANTIGRAVITY_SCHEMA
    assert found.where == mod.AT_ANTIGRAVITY


def test_up_to_three_starter_prompts_conform(repo: Path) -> None:
    prompts = {"suggestedPrompts": ["Review this crate", "Port it", "Lint it"]}
    write(repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY | prompts)
    assert failures(repo) == []


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        ({"version": "1.0.1"}, "states `version` as '1.0.1', and the Claude Code"),
        ({"displayName": "Other"}, "states `displayName` as 'Other'"),
        ({"keywords": ["rust"]}, "states `keywords` as ['rust'], and the Claude"),
    ],
)
def test_a_field_moved_in_one_manifest_only(
    repo: Path, fields: dict[str, object], said: str
) -> None:
    """One plugin has one version and one label, whoever installs it."""
    write(repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY | fields)
    [found] = failed(repo)
    assert said in found.message, found
    assert found.branch == mod.ANTIGRAVITY_DRIFT


@pytest.mark.parametrize(
    ("logo", "said"),
    [
        (None, "names no `logo`"),
        ("../icon.png", "climbs out of the plugin"),
        (".antigravity-plugin/icon.png", "where only a manifest goes"),
        ("./.claude-plugin/icon.png", "where only a manifest goes"),
        ("logo.png", "which is no file in the plugin"),
        ("other.png", "one plugin, two pictures"),
        ("icon.ico", "which is none of"),
        ("wide.png", "100x50: Antigravity asks for a square"),
        ("tiny.png", "64x64: Antigravity asks for a square"),
    ],
)
def test_a_logo_that_is_not_the_icon(repo: Path, logo: str | None, said: str) -> None:
    """Antigravity calls the icon `logo`, and it is the same picture."""
    manifest = {k: v for k, v in ANTIGRAVITY.items() if k != "logo"}
    write(
        repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST,
        manifest | ({} if logo is None else {"logo": logo}),
    )
    for beside in (mod.ANTIGRAVITY_MANIFEST.parent, mod.CLAUDE_MANIFEST.parent, Path()):
        (repo / PLUGIN / beside / "icon.png").write_bytes(b"\x89PNG")
    (repo / PLUGIN / "other.png").write_bytes(b"\x89PNG")
    (repo / PLUGIN / "icon.ico").write_bytes(b"\x00\x00\x01\x00")
    (repo / PLUGIN / "wide.png").write_bytes(png(100, 50))
    (repo / PLUGIN / "tiny.png").write_bytes(png(64, 64))
    [found] = failed(repo)
    assert said in found.message, found
    assert found.branch == mod.ANTIGRAVITY_LOGO


def test_a_square_png_logo_conforms(repo: Path) -> None:
    (repo / PLUGIN / "icon.png").write_bytes(png(1024, 1024))
    assert failures(repo) == []


def test_a_logo_named_with_a_leading_dot_is_the_icon(repo: Path) -> None:
    write(
        repo / PLUGIN / mod.ANTIGRAVITY_MANIFEST, ANTIGRAVITY | {"logo": "./icon.png"}
    )
    assert failures(repo) == []


def test_a_bad_icon_is_not_the_logos_finding(repo: Path) -> None:
    """An icon the Claude Code manifest names badly is reported once."""
    write(repo / PLUGIN / mod.CLAUDE_MANIFEST, CLAUDE | {"icon": "./logo.png"})
    [found] = failed(repo)
    assert found.branch == mod.CLAUDE_ICON


def test_a_body_antigravity_cuts_when_inlined_is_noted(repo: Path) -> None:
    """A body over 24,000 bytes still loads: a note, not a failure."""
    skill_md = repo / SKILLS / "demo-style" / "SKILL.md"
    skill_md.write_text(skill_md.read_text() + "\nPadding.\n" * 2_500)
    skill = Skill(repo / SKILLS / "demo-style")
    [noted] = [f for f in mod.plugin.fn(Tree.of([skill])) if f.level is Level.NOTE]
    assert noted.branch == mod.ANTIGRAVITY_BODY
    assert f"over the {mod.INLINED:,} Antigravity inlines whole" in noted.message
