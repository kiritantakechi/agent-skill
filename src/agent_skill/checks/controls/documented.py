"""The controls of `documented`."""

lazy from typing import Final

from agent_skill.checks import documented
from agent_skill.checks.controls.exempt import SCOPE
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import drop_line, edit, remove
from agent_skill.checks.documented import DOCUMENT

CONTROLS: Final = (
    Control(documented.ABSENT, remove(DOCUMENT)),
    # A check with no row. Renaming the row instead would also leave one
    # for a check that does not exist.
    Control(documented.UNDOCUMENTED, drop_line(DOCUMENT, "| `documented` |")),
    Control(
        documented.STALE_ROW,
        edit(
            DOCUMENT,
            "| `documented` |",
            "| `retired` | nothing | a reason |\n| `documented` |",
        ),
    ),
    Control(
        documented.NO_REASON,
        edit(
            DOCUMENT,
            "| `mutation` | statements a shipped test does not pin | A test that "
            "passes whether or not its function does anything promises the reader "
            "what it does not hold. |",
            "| `mutation` | statements a shipped test does not pin | |",
        ),
    ),
    Control(documented.SCOPE, edit(DOCUMENT, SCOPE, "every other check")),
)
