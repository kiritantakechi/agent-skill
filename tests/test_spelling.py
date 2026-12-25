"""American spelling: its table, what is read as English, and the repo.

The `spelling` check reads each standard. What it cannot reach, the
documents, the abstract standard, the specs, the plugin's README and
evals, and the harness itself, is read here, so a British form cannot
come back anywhere through the files no check reads.
"""

import subprocess
from pathlib import Path
lazy from typing import Final

import pytest

from agent_skill.layout import CHECKOUT
from agent_skill.spelling import (
    BRITISH,
    american,
    americanize,
    british,
    english,
    written_in,
)

#: What keeps its spelling: the table itself and its tests, which must
#: spell the forms they forbid, the archived changes, which are history,
#: and the skills, which the `spelling` check reads. The plugin's own
#: README and its evals are read here.
UNREAD: Final = (
    "src/agent_skill/spelling.py",
    "tests/test_spelling.py",
    "openspec/changes/archive/",
    "plugins/style-standards/skills/",
)


@pytest.mark.parametrize(
    ("word", "fixed"),
    [
        ("colour", "color"),
        ("Behaviour", "Behavior"),
        ("COLOUR", "COLOR"),
        ("initialise", "initialize"),
        ("serialised", "serialized"),
        ("analysed", "analyzed"),
        ("labelled", "labeled"),
        ("cancelled", "canceled"),
        ("centre", "center"),
        ("catalogue", "catalog"),
        ("judgement", "judgment"),
        ("licence", "license"),
        ("unrecognised", "unrecognized"),
        ("reorganise", "reorganize"),
        ("crystallised", "crystallized"),
    ],
)
def test_a_british_form_has_its_american_one(word: str, fixed: str) -> None:
    assert american(word) == fixed


@pytest.mark.parametrize(
    "word",
    [
        "color",
        "analyses",
        "cancellation",
        "dialogue",
        "aesthetics",
        "archaeology",
        "initialism",
        "characteristics",
        "optimism",
        "ColourChoice",
    ],
)
def test_an_american_word_and_an_identifier_are_left_alone(word: str) -> None:
    """`analyses` is plural either way; mixed case is an identifier."""
    assert american(word) is None


def test_the_table_holds_no_word_that_is_american_already() -> None:
    assert not set(BRITISH) & set(BRITISH.values())


def test_a_finding_carries_its_offset() -> None:
    assert list(british("the colour of it")) == [(4, "colour", "color")]
    assert americanize("a labelled centre") == "a labeled center"


def test_prose_skips_code_spans_and_link_targets() -> None:
    text = "the `colour` of [a page](https://example.com/colour) is colour\n"
    assert [word for _, word, _ in british(next(english(text, "markdown")))] == [
        "colour"
    ]
    assert next(english(text, "markdown")).count("colour") == 1


def test_a_fence_is_read_as_its_language_comments() -> None:
    text = '```rust\nlet colour = "colour"; // the colour\n```\n```text\ncolour\n```\n'
    read = [line.strip() for line in english(text, "markdown") if line.strip()]
    assert read == ["// the colour"]


def test_python_reads_comments_and_docstrings_and_not_strings() -> None:
    text = (
        '"""The colour."""\n'
        'colour = "colour"  # a colour\n'
        "x = 1  # '#' in a comment\n"
    )
    read = list(english(text, "python"))
    assert "colour" in read[0]
    assert read[1].strip() == "# a colour"
    assert all(len(r) == len(t) for r, t in zip(read, text.split("\n"), strict=True))


def _tracked() -> list[str]:
    listed = subprocess.run(
        ["git", "ls-files"],  # noqa: S607 — the git on PATH, as a person runs it
        cwd=CHECKOUT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [
        name
        for name in listed.stdout.split("\n")
        if written_in(Path(name)) is not None and not name.startswith(UNREAD)
    ]


def test_the_repository_outside_the_standards_spells_english_one_way() -> None:
    found = [
        f"{name}:{number}: {word} -> {fixed}"
        for name in _tracked()
        for number, line in enumerate(
            english((CHECKOUT / name).read_text(), written_in(Path(name)) or ""), 1
        )
        for _, word, fixed in british(line)
    ]
    assert found == []
