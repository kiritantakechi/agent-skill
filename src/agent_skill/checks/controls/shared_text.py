"""The controls of `shared-text`."""

from agent_skill import shared
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import PY, drop_paragraph, edit

CONTROLS = (
    Control(
        shared.MISSING,
        drop_paragraph(f"{PY}/SKILL.md", "When you cannot tell which category"),
    ),
    Control(
        shared.DIFFERS,
        edit(f"{PY}/SKILL.md", "Apply it literally.", "Apply it with judgment."),
    ),
    Control(
        shared.STRAY,
        edit(
            f"{PY}/references/review-checklist.md",
            "\n## Review order\n",
            "\nA stray paragraph.\n\n## Review order\n",
        ),
    ),
)
