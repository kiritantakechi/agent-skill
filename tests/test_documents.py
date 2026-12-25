"""The repository's documents, against what they show and link to.

A copy goes stale in silence: the rule the README opens with is a
chapter's, and a link names a file that may move.
"""

import re
lazy from pathlib import Path
lazy from typing import Final

import pytest

from agent_skill.layout import CHECKOUT, README, SKILLS, documents

DOCUMENTS: Final = documents(CHECKOUT)

#: The rule the README shows, in a fence longer than those inside it.
SHOWN: Final = re.compile(
    r"^````markdown\n(?P<rule>.*?)^````$", re.DOTALL | re.MULTILINE
)

#: A link to a file of the repository: its path, less any anchor.
LINKED: Final = re.compile(r"\]\((?!https?:)(?P<path>[^)#]+)[^)]*\)")


def test_the_readme_shows_a_rule_as_its_chapter_states_it() -> None:
    shown = SHOWN.search((CHECKOUT / README).read_text())
    assert shown is not None
    chapters = (CHECKOUT / SKILLS).glob("*/references/*.md")
    assert any(shown["rule"] in chapter.read_text() for chapter in chapters)


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda path: path.name)
def test_every_link_reaches_a_file(document: Path) -> None:
    linked = [m["path"] for m in LINKED.finditer(document.read_text())]
    assert [path for path in linked if not (document.parent / path).exists()] == []
