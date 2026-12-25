"""The controls of `shared-text`."""

lazy from typing import Final

from agent_skill import passages
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import PY, drop_paragraph, edit

CONTROLS: Final = (
    Control(
        passages.MISSING,
        drop_paragraph(f"{PY}/SKILL.md", "When you cannot tell which category"),
    ),
    Control(
        passages.DIFFERS,
        edit(f"{PY}/SKILL.md", "Apply it literally.", "Apply it with judgment."),
    ),
    Control(
        passages.STRAY,
        edit(
            f"{PY}/references/review-checklist.md",
            "\n## Review order\n",
            "\nA stray paragraph.\n\n## Review order\n",
        ),
    ),
)
