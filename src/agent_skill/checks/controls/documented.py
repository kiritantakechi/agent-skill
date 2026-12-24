"""The controls of `documented`."""

from agent_skill.checks import documented
from agent_skill.checks.controls.exempt import SCOPE
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import README, drop_line, edit, remove

CONTROLS = (
    Control(documented.NO_README, remove(README)),
    # The defect this check exists for: a check ships, and the README's
    # promise of a reason for every one quietly stops being true.
    # Renaming the row instead also leaves a row for a check that does
    # not exist.
    Control(documented.UNDOCUMENTED, drop_line(README, "| `documented` |")),
    Control(
        documented.STALE_ROW,
        edit(
            README,
            "| `documented` |",
            "| `retired` | nothing | a reason |\n| `documented` |",
        ),
    ),
    Control(
        documented.NO_REASON,
        edit(
            README,
            "| `mutation` | statements a shipped test does not pin | A shipped "
            "test passed whether or not the function it tested did anything. |",
            "| `mutation` | statements a shipped test does not pin | |",
        ),
    ),
    Control(documented.SCOPE, edit(README, SCOPE, "every other check")),
)
