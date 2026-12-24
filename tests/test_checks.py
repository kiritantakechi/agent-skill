"""Every check, over the skills this repository ships."""

import pytest

from agent_skill.checks import all_checks
from agent_skill.model import Tree
lazy from agent_skill.checks import Check
lazy from agent_skill.model import Skill

#: Each check, those that compile every example marked `toolchain`.
CHECKS = [
    pytest.param(c, id=c.name, marks=[pytest.mark.toolchain] if c.slow else [])
    for c in all_checks()
]


@pytest.mark.parametrize("check", CHECKS)
def test_check_is_clean(check: Check, skills: list[Skill]) -> None:
    result = check.run(Tree.of(skills))
    assert result.ok, "\n".join(f"  {f}" for f in result.fails)


def test_every_check_has_a_label() -> None:
    for check in all_checks():
        assert check.label
        assert check.name


def test_names_are_unique() -> None:
    names = [c.name for c in all_checks()]
    assert len(names) == len(set(names))
