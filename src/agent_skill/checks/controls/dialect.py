"""The control of `dialect`."""

lazy from typing import Final

from agent_skill.checks import dialect
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import ZS, edit

CONTROLS: Final = (
    # The silent class: a `grep` pattern run by `rg` unchanged. `\\|`
    # compiles, runs, exits 1, and matches nothing.
    Control(
        dialect.BRE_ALTERNATION,
        edit(
            f"{ZS}/references/testing.md",
            "rg -n 'Io.Threaded|Io.Uring|Io.Kqueue'",
            "rg -n 'Io.Threaded\\|Io.Uring\\|Io.Kqueue'",
        ),
    ),
)
