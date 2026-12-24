"""Reading the pins, including where there is nothing to read.

`pinned` reads `pyproject.toml` at the root of the checkout the package
runs from. An installed package has no checkout and ships no
`pyproject.toml`, and `[project.scripts]` declares an entry point that
runs installed, so pins that cannot be read are a supported state: a
complaint, never a crash and never a pass.
"""

import sys

import pytest

from agent_skill.harness import declared_pins, pinned, version_mismatch
from agent_skill.proc import run


def test_output_that_is_not_utf8_is_read_not_raised() -> None:
    emit = "import sys; sys.stdout.buffer.write(b'\\xff ok'); sys.exit(3)"
    r = run([sys.executable, "-c", emit])
    assert (r.rc, r.out) == (3, "\ufffd ok")


def test_the_pins_are_readable_from_the_source_tree() -> None:
    assert declared_pins() is not None
    pin = pinned("rg")
    assert pin is not None, "the `rg` pin is read through its `ripgrep-bin` spelling"
    assert pin.tool == "ripgrep-bin"


def test_an_unreadable_declaration_is_not_an_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("agent_skill.harness.declared_pins", lambda: None)
    assert pinned("rg") is None


def test_an_unreadable_declaration_is_not_agreement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unreadable declaration is a complaint, not a pass."""
    monkeypatch.setattr("agent_skill.harness.declared_pins", lambda: None)
    complaint = version_mismatch("rg", "ripgrep 15.2.0")
    assert complaint, "an unreadable pin read as agreement with the running version"
    assert "installed distribution" in complaint


def test_a_missing_pin_reads_differently_from_a_missing_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One is a pin to add; the other is how an installed copy runs."""
    monkeypatch.setattr(
        "agent_skill.harness.declared_pins", lambda: 'dev = ["ruff==0.16.5"]'
    )
    complaint = version_mismatch("rg", "ripgrep 15.2.0")
    assert complaint
    assert "pins no version for it" in complaint
    assert "installed distribution" not in complaint


@pytest.mark.parametrize(
    ("reported", "mismatched"),
    [("ripgrep 16.0.0 (rev 669cb4c755)", False), ("ripgrep 14.1.1", True), ("", True)],
)
def test_the_running_version_is_still_compared(
    reported: str, *, mismatched: bool
) -> None:
    assert bool(version_mismatch("rg", reported)) is mismatched
