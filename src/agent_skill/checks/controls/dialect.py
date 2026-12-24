"""The control of `dialect`."""

from agent_skill.checks import dialect
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import ZS, edit

CONTROLS = (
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
