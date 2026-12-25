"""Every check, over the skills this repository ships."""

lazy from typing import Final

import pytest

from agent_skill.checks import CHECKS
from agent_skill.model import Tree
lazy from agent_skill.checks import Check
lazy from agent_skill.model import Skill
lazy from support import bound

#: Each check, those that compile every example marked `toolchain`.
CASES: Final = [
    pytest.param(c, id=c.name, marks=[pytest.mark.toolchain] if c.slow else [])
    for c in CHECKS.values()
]


@pytest.mark.parametrize("check", CASES)
def test_check_is_clean(check: Check, skills: list[Skill]) -> None:
    result = check.run(Tree.of(skills), CHECKS)
    assert result.ok, "\n".join(f"  {f}" for f in result.fails)


def test_every_check_a_module_makes_is_listed_under_its_name() -> None:
    """One left out of `CHECKS`, or two of one name, would never run."""
    assert sorted(map(id, bound(Check))) == sorted(map(id, CHECKS.values()))
