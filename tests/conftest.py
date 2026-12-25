"""The shipped skills, parsed, and a throwaway copy to break."""

lazy from collections.abc import Iterator
lazy from pathlib import Path
lazy from typing import Final

import pytest

from agent_skill.build import TARGETS
from agent_skill.checks.controls.scratch import throwaway_tree
from agent_skill.layout import CHECKOUT, SKILLS
from agent_skill.model import discover
lazy from agent_skill.model import Skill

SKILLS_DIR: Final = CHECKOUT / SKILLS


@pytest.fixture(scope="session")
def skills() -> list[Skill]:
    """Return every shipped skill, parsed once for the whole session."""
    return discover(SKILLS_DIR)


@pytest.fixture(scope="session")
def by_name(skills: list[Skill]) -> dict[str, Skill]:
    """Return every shipped skill by its name."""
    return {s.name: s for s in skills}


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    """Return a throwaway copy of the skills tree, to inject defects.

    Built by the same function `controls` uses, so a control cannot fire
    in one runner and not the other.
    """
    return throwaway_tree(SKILLS_DIR, tmp_path)


def _agents() -> dict[Path, dict[str, str] | None]:
    """Return each agent's skills directory here, and what each is."""
    return {
        t.skills: {
            p.name: str(p.readlink()) if p.is_symlink() else "a directory"
            for p in t.skills.iterdir()
        }
        if t.skills.is_dir()
        else None
        for t in TARGETS
    }


@pytest.fixture(autouse=True)
def _no_install_into_this_machine() -> Iterator[None]:
    """Keep every test from installing into an agent on this machine.

    `install` links into the user's own skills directories; a test gives
    it a target under its temporary directory, and fails here if one of
    the real ones changed while it ran.
    """
    before = _agents()
    yield
    assert _agents() == before, "a test changed an agent's skills directory"
