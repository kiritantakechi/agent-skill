"""The shipped Python configuration must mean what the standard says.

Every case here is a claim the standard makes in prose. A claim nobody
runs is a claim that stops being true without anyone noticing.
"""

import json
lazy from pathlib import Path
lazy from typing import Final

import pytest

from agent_skill.lang.python import PythonSnippet
from agent_skill.layout import CHECKOUT, SKILLS
from agent_skill.model import Skill
from agent_skill.proc import run
from agent_skill.toolchains.python import _enabled, _shipped

RUFF_TOML: Final = CHECKOUT / SKILLS / "python-style" / "assets" / "ruff.toml"


@pytest.fixture(scope="module")
def enabled() -> set[str]:
    """Return every code the asset turns on, as ruff resolves them."""
    codes, problem = _enabled(RUFF_TOML)
    assert not problem, problem
    return codes


def test_no_preview_rule_is_enabled(enabled: set[str]) -> None:
    """The asset runs stable rules only.

    That is what lets a rule cite a code as enforced. A preview rule can
    change or vanish in any release; one enabled here would make the
    standard's enforcement depend on which ruff happened to run.
    """
    listed = run(["ruff", "rule", "--all", "--output-format", "json"])
    assert listed.ok, listed.err
    rules = json.loads(listed.out)
    preview = {
        rule["code"] for rule in rules if "Preview" in str(rule.get("status", ""))
    }
    assert preview, "no preview rule found, so this test proves nothing"
    assert not enabled & preview


def test_py315_target_does_not_warn(tmp_path: Path) -> None:
    """A warning on every run is a warning nobody reads."""
    (tmp_path / "m.py").write_text("x = 1\n")
    command = ["ruff", "check", "--no-cache", "--config", str(RUFF_TOML), "m.py"]
    said = run(command, cwd=tmp_path)
    assert "under development" not in said.out + said.err


#: Ruff's own documented list of rules that conflict with its formatter.
#: https://docs.astral.sh/ruff/formatter/#conflicting-lint-rules
FORMATTER_CONFLICTS: Final = frozenset(
    [
        "W191",
        "E111",
        "E114",
        "E117",
        "D203",
        "D206",
        "D300",
        "Q000",
        "Q001",
        "Q002",
        "Q003",
        "Q004",
        "COM812",
        "COM819",
        "ISC002",
    ]
)


def test_no_formatter_conflicting_rule_is_enabled(enabled: set[str]) -> None:
    """Checked against ruff's own list, not `ruff format --check`.

    Under its default settings `ruff format` warns of COM812 and D203
    alone, so a configuration disabling just those two is silent there
    with thirteen conflicts enabled.
    """
    assert not enabled & FORMATTER_CONFLICTS


def test_isc001_is_enabled_because_it_is_not_a_conflict(enabled: set[str]) -> None:
    """Ruff's list of conflicts names ISC002, and not ISC001.

    `allow-multiline` stays at its default: setting it `false` would
    switch off ISC003, the rule that keeps `+` out of a string split
    across lines.
    """
    assert "ISC001" in enabled


def test_e501_is_enabled_as_the_line_length_backstop(enabled: set[str]) -> None:
    """The formatter makes only a best-effort attempt at the limit."""
    assert "E501" in enabled


def test_a_standards_examples_are_linted_as_it_ships(
    by_name: dict[str, Skill], tmp_path: Path
) -> None:
    """The shipped `ruff.toml`, less the allowlist, and nothing else.

    A narrower selection than the one shipped lets an example teach what
    the reader's build rejects. A standard that ships no `ruff.toml` is
    linted with the selection its snippet declares.
    """
    python = by_name["python-style"]
    snippet = python.profile.toolchain
    assert isinstance(snippet, PythonSnippet)
    assert _shipped(Skill(tmp_path, python.profile)) is None
    assert _shipped(python) == RUFF_TOML.resolve()
    assert snippet.ruff_args(_shipped(python)) == [
        "--no-cache",
        "--config",
        str(RUFF_TOML.resolve()),
        f"--ignore={','.join(snippet.allowlist)}",
        "--output-format=concise",
    ]
    assert "--isolated" in snippet.ruff_args()
    assert all(reason.strip() for reason in snippet.allowlist.values())
