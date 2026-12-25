"""The controls of `prose`."""

lazy from typing import Final

from agent_skill.checks import prose
from agent_skill.checks.controls.demo import DEMO_ERRORS, on_demo
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import CONCURRENCY, DATA, append, edit
from agent_skill.profiles import python_style, zig_style

CONTROLS: Final = (
    Control(
        python_style.FUTURE_PROSE,
        edit(
            CONCURRENCY,
            "Unless a block shows its own imports,",
            "Reach for `from __future__ import annotations` here. "
            "Unless a block shows its own imports,",
        ),
    ),
    # Prose recommending a forbidden spelling.
    Control(
        zig_style.UNWRAP_PROSE,
        edit(
            DATA,
            "**Why:**",
            "Reach for `slot.?` when the optional is provably present.\n\n**Why:**",
        ),
    ),
    # Build provenance in prose.
    Control(
        prose.PROVENANCE_LINE,
        append(DATA, "\nChecked on this machine: the layout is stable.\n"),
    ),
    Control(prose.BROKEN_QUOTE, append(DATA, "\n> quoted\nand lost\n")),
    Control(prose.POSITIONAL_REFERENCE, append(DATA, "\nSee the rule below.\n")),
    Control(prose.LEGEND_COUNT, append(DATA, f"\nEach block {prose.LEGEND}.\n")),
    # A statement dated by its writing.
    on_demo(
        prose.DATED,
        edit(
            DEMO_ERRORS,
            "**Why:** only the caller knows",
            "**Why:** as of 1.2, only the caller knows",
        ),
    ),
)
