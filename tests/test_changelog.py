"""The changelog: a section per version, and the notes of a release."""

import json
import re
lazy from typing import Final

import pytest

from agent_skill import cli
from agent_skill.changelog import notes
from agent_skill.checks.plugin import CLAUDE_MANIFEST
from agent_skill.doc import canonical
from agent_skill.ids import Version
from agent_skill.layout import CHANGELOG, CHECKOUT, PLUGIN

SHIPPED: Final = (CHECKOUT / CHANGELOG).read_text()

#: Each version the shipped changelog has a section for, as written.
VERSIONS: Final = tuple(re.findall(r"^## (.+)$", SHIPPED, re.MULTILINE))

#: Two versions, the older with a part of its own, and one said of
#: nothing.
LOG: Final = """# Changelog

What changed.

## 1.1.0

### Added

- A rule.

## 1.0.1

## 1.0.0

The first release, in a paragraph
of two lines.
"""


@pytest.mark.parametrize(
    ("version", "said"),
    [
        ("1.1.0", "### Added\n\n- A rule.\n"),
        ("1.0.0", "The first release, in a paragraph of two lines.\n"),
        ("1.0.1", None),
        ("0.9.0", None),
    ],
)
def test_the_notes_of_a_version_are_its_section(version: str, said: str | None) -> None:
    """Each paragraph on one line, as a release page needs it."""
    assert notes(LOG, version) == said


def test_the_changelog_opens_with_the_version_shipped() -> None:
    """Each version once, newest first, down to the first release."""
    read = [Version.parse(version) for version in VERSIONS]
    assert (
        VERSIONS[0]
        == json.loads((CHECKOUT / PLUGIN / CLAUDE_MANIFEST).read_text())["version"]
    )
    assert read == sorted(set(read), reverse=True)
    assert VERSIONS[-1] == "1.0.0"


def test_every_section_says_something() -> None:
    assert [version for version in VERSIONS if notes(SHIPPED, version) is None] == []


def test_the_changelog_is_in_canonical_form() -> None:
    assert canonical(SHIPPED) == SHIPPED


def test_the_command_prints_a_versions_notes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cli.main(["notes", "1.0.0"]) == 0
    assert capsys.readouterr().out == notes(SHIPPED, "1.0.0")
    assert cli.main(["notes", "0.0.1"]) == 1
    assert "has nothing of 0.0.1" in capsys.readouterr().err
