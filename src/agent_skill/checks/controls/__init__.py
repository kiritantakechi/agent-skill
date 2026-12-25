"""Negative controls, run.

"Every check carries a negative control" is a claim, and verified by
hand when each check is written it holds only until the next change —
the same shape as the defects the checks exist to catch. A check that
cannot fail looks exactly like a check that passes.

A control is named for one branch of one check: it copies the
repository, injects one defect, and asserts that this branch reports a
failure. Another branch of the same check reporting it does not count,
since the branch the control exists for could then be deleted with the
control still passing. A control that stops firing is itself a failure,
and so is a fixture whose anchor text has drifted out of the skill.

The controls of a check are the module here named after it, in the order
the check declares its branches. A branch with no control is in
`exempt`, with the reason.
"""

from agent_skill.checks.controls.runner import (
    CONTROLS,
    controls,
    exercise,
    exercise_all,
    target_of,
    verdict,
)

__all__ = ["CONTROLS", "controls", "exercise", "exercise_all", "target_of", "verdict"]
