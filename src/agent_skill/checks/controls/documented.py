"""The controls of `documented`."""

from agent_skill.checks import documented
from agent_skill.checks.controls.exempt import SCOPE
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import README, drop_line, edit, remove

CONTROLS = (
    Control(documented.NO_README, remove(README)),
    # A check with no row. Renaming the row instead would also leave one
    # for a check that does not exist.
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
            "| `mutation` | statements a shipped test does not pin | A test that "
            "passes whether or not its function does anything promises the reader "
            "what it does not hold. |",
            "| `mutation` | statements a shipped test does not pin | |",
        ),
    ),
    Control(documented.SCOPE, edit(README, SCOPE, "every other check")),
)
