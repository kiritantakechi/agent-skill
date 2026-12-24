"""The pattern engine.

Every case here is a defect a pattern engine can have: a pattern that
cannot fire, a pattern that is dropped, and a pattern read in the wrong
dialect.
"""

import pytest

from agent_skill.checks.patterns import (
    check_text,
    dialect_of,
    filtered_of,
    patterns_of,
)
from agent_skill.checks.self_application import own_patterns
lazy from agent_skill.model import Skill


@pytest.mark.parametrize(
    ("command", "mode"),
    [
        ("rg -n 'std\\.io'", "-E"),
        ("rg -n 'pub fn main\\(\\)' src/", "-E"),
        ("rg -nF 'assert('", "-F"),
        ("rg --fixed-strings 'a|b'", "-F"),
    ],
)
def test_a_command_is_a_regex_unless_it_says_fixed(command: str, mode: str) -> None:
    assert dialect_of(command) == mode


def test_a_shipped_command_is_taken_as_written() -> None:
    [p] = patterns_of("**Check:** `rg -n '_(max|min)[[:space:]]*=' src/`")
    assert p.text == "_(max|min)[[:space:]]*="
    assert p.mode == "-E"
    assert p.kind == "command"


def test_a_filename_argument_is_not_a_pattern() -> None:
    """A filename read as a pattern is a build break, not a missed hit.

    A command-kind hit is tier 1, so every example naming the file would
    fail the standard, a `*.c` or `*.h` as much as the language's own.
    """
    assert [p.text for p in patterns_of("`rg -n 'pub fn' src/ -g '*.zig'`")] == [
        "pub fn"
    ]
    assert [p.text for p in patterns_of("`rg -n 'PyUnicode' -g '*.c' -g '*.h'`")] == [
        "PyUnicode"
    ]


def test_a_prose_span_is_a_fixed_string() -> None:
    """Compiled as a regex, `|x| f(x)` would match every line.

    As a regex it is an alternation with an empty branch, so one Check
    would report a hit on every line of every example.
    """
    patterns = patterns_of("**Check:** look for `|x| f(x)` at every call site.")
    assert [(p.text, p.mode, p.kind) for p in patterns] == [("|x| f(x)", "-F", "prose")]


@pytest.mark.parametrize(
    "check",
    [
        "read the function and judge it.",
        "read each `#[derive(Debug)]` and judge it.",
        "is `git ls-files | scan 'x'` empty?",
    ],
)
def test_a_check_that_names_no_pattern_yields_none(check: str) -> None:
    """A word inside a code span is code, not an order to look."""
    assert patterns_of(f"**Check:** {check}") == []


def test_some_check_names_what_to_look_for_in_prose(skills: list[Skill]) -> None:
    """Were every Check a command, reading prose would be dead code."""
    assert any(
        pattern.kind == "prose"
        for skill in skills
        for rule in skill.chapter_rules
        for pattern in patterns_of(check_text(rule))
    )


def test_a_filter_is_not_a_pattern_to_find() -> None:
    """`| rg -v` drops hits; read whole, it is one more to find."""
    found, filters = filtered_of(
        r"**Check:** `rg -n 'pub use' -g '*.rs' src/ | rg -v '^src/lib\.rs'`."
    )
    assert [p.text for p in found] == ["pub use"]
    assert [p.text for p in filters] == [r"^src/lib\.rs"]


def test_a_filtered_check_is_run_and_said(skills: list[Skill]) -> None:
    """A Check filtered by `rg -v` is run, and what is left is said."""
    rust = next(s for s in skills if s.name == "rust-style")
    said = [
        f.message for f in own_patterns.each(rust) if f.message.startswith("RS-API-04")
    ]
    assert said, "the only filtered Check in the standards is silent"
    assert "/pub use/" in said[0]
