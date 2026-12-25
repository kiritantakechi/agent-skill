"""Each control injects one defect and asserts its branch reports it.

A check that cannot fail looks exactly like a check that passes, so the
controls are tests in their own right rather than a claim in a document.
They run through the runner the `controls` check uses, its thread pool
included, so a control cannot fire in one and not the other, and the
suite waits for them no longer than the check does.

The controls are a bijection onto the branches that can fail a run: each
such branch has one control or one exemption with its reason. The
branches are read off their declarations, so a branch added to a check
is uncovered until someone decides which it gets.
"""

from collections import Counter
lazy from typing import Final

import pytest

from agent_skill.checks import CHECKS, pins
from agent_skill.checks.controls import CONTROLS, exercise_all, verdict
from agent_skill.checks.controls.exempt import EXEMPT
from agent_skill.checks.controls.runner import MODULES
from agent_skill.ids import Location
from agent_skill.layout import CHECKOUT, SKILLS
from agent_skill.report import Finding, Level, Result
from support import bound
lazy from agent_skill.report import Branch

SKILLS_DIR: Final = CHECKOUT / SKILLS

#: `fmt` reports through branches of its own: a command, not a check, so
#: no run it is part of can fail.
COMMANDS: Final = frozenset({"fmt"})


def test_control_fires() -> None:
    """Each control fires its branch alone; each that does not is named.

    A control whose check could not run here is not exercised, which is
    reported as a skip once every other control has passed.
    """
    found = list(exercise_all(CONTROLS, SKILLS_DIR, CHECKS))
    failed = [str(f) for f in found if f.level is not Level.UNRUN]
    assert not failed, f"{len(failed)} control(s) failed:\n" + "\n".join(failed)
    if unrun := [f.message for f in found if f.level is Level.UNRUN]:
        pytest.skip("\n".join(unrun))


def failing() -> set[Branch]:
    """Return every branch of a check that can fail a run."""
    return {b for b in bound(Branch) if b.level is Level.FAIL and b.check in CHECKS}


def test_every_branch_belongs_to_a_check() -> None:
    strays = sorted(
        str(b) for b in bound(Branch) if b.check not in {*CHECKS, *COMMANDS}
    )
    assert not strays, f"branches of no check: {strays}"


def test_no_two_branches_share_a_name() -> None:
    """The control that names one could not say which it makes fire."""
    named = Counter(map(str, bound(Branch)))
    doubled = sorted(name for name, n in named.items() if n > 1)
    assert not doubled, f"declared twice: {doubled}"


def test_each_module_holds_the_controls_of_the_check_it_is_named_after() -> None:
    for module in MODULES:
        name = module.__name__.rpartition(".")[2].replace("_", "-")
        strays = sorted(
            str(c.branch) for c in module.CONTROLS if c.branch.check != name
        )
        assert not strays, f"controls of another check in `{name}`: {strays}"


def test_controls_and_exemptions_are_a_bijection_onto_failing_branches() -> None:
    """Each branch that can fail a run: one control or one exemption."""
    controlled = [c.branch for c in CONTROLS]
    doubled = sorted({str(b) for b in controlled if controlled.count(b) > 1})
    assert not doubled, f"more than one control for: {doubled}"
    both = sorted(str(b) for b in set(controlled) & set(EXEMPT))
    assert not both, f"controlled and exempt at once: {both}"
    missing = sorted(str(b) for b in failing() - set(controlled) - set(EXEMPT))
    assert not missing, f"no control and no exemption for: {missing}"


def test_no_control_or_exemption_outlives_its_branch() -> None:
    """One standing over nothing is one nobody re-examined."""
    stale = sorted(
        str(b) for b in {c.branch for c in CONTROLS} | set(EXEMPT) if b not in failing()
    )
    assert not stale, f"names no branch that can fail a run: {stale}"


def test_every_exemption_gives_a_reason() -> None:
    for branch, reason in EXEMPT.items():
        assert len(reason) > 20, f"{branch} is exempt with no reason worth reading"


def test_every_other_branch_a_control_allows_is_its_checks_with_a_reason() -> None:
    for control in CONTROLS:
        for branch, reason in control.also.items():
            assert branch in failing(), (
                f"{control.branch} allows {branch}, which cannot fail"
            )
            assert branch.check == control.branch.check, (
                f"{control.branch} allows {branch}"
            )
            assert len(reason) > 20, f"{control.branch} allows {branch} with no reason"


def _pins_control_beside(*others: Branch) -> list[str]:
    """Return the verdict on a pins control when `others` fire too."""
    control = next(c for c in CONTROLS if c.branch == pins.MOVABLE_ACTION)
    fired = [control.branch, *others]
    result = Result("pins", tuple(Finding(str(b), Location(), b) for b in fired))
    return [
        f.message for f in verdict(control, CHECKS[control.branch.check], result, set())
    ]


def test_a_release_upstream_is_not_charged_to_each_control() -> None:
    assert _pins_control_beside(pins.TOOL_STALE) == []


def test_a_branch_the_injection_reaches_unannounced_still_fails() -> None:
    (said,) = _pins_control_beside(pins.TOOL_STALE, pins.UNVERSIONED_ACTION)
    assert "also fires pins.unversioned_action," in said
    assert "tool_stale" not in said
