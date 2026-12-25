"""The controls of `spelling`."""

lazy from typing import Final

from agent_skill.checks import spelling
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import DATA, RS, append

CONTROLS: Final = (
    Control(
        spelling.BRITISH_DOCUMENT,
        append(DATA, "\nA field keeps the colour it was given.\n"),
    ),
    Control(
        spelling.BRITISH_ASSET, append(f"{RS}/assets/ci.yml", "# a job's behaviour\n")
    ),
)
