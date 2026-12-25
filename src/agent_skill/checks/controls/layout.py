"""The controls of `layout`."""

lazy from typing import Final

from agent_skill.checks import layout
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import DATA, PY, append, edit

CONTROLS: Final = (
    Control(layout.UNCLOSED, append(DATA, "\n```text\nnever closed\n")),
    # A paragraph the printer would fill onto two lines, so the file is
    # not canonical. Joined, not repeated: `"x " * 60` ends in a space,
    # a second way of not being canonical.
    Control(layout.CANONICAL, append(DATA, "\n" + "x " * 59 + "x\n")),
    Control(layout.TAB, append(DATA, "\n```text\na\tb\n```\n")),
    Control(layout.CR, append(DATA, "\n```text\na\rb\n```\n")),
    # The printer keeps an example's lines as written, so only the width
    # branch measures them.
    Control(layout.CODE_WIDTH, append(DATA, "\n```text\n" + "x" * 101 + "\n```\n")),
    # A heading is never filled, so its width is the prose's own.
    Control(layout.PROSE_WIDTH, append(DATA, "\n## " + "wide " * 24 + "heading\n")),
    Control(layout.INLINE_FENCE, append(DATA, "\nThe fence x```y is inline.\n")),
    Control(
        layout.TABLE_CELLS,
        edit(
            f"{PY}/references/types.md",
            "`list` for `list[int]` |",
            "`list` for `list[int] | None` |",
        ),
    ),
)
