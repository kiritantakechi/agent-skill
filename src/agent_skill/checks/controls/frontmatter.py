"""The controls of `frontmatter`."""

lazy from typing import Final

from agent_skill.checks import frontmatter
from agent_skill.checks.controls.demo import DEMO_MD, on_demo
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import RS, edit
from agent_skill.layout import SKILL_MD
from agent_skill.profiles import rust_style

_MD: Final = f"{RS}/{SKILL_MD}"

#: The line naming the skill, as the frontmatter opens with it.
_NAME: Final = f"name: {rust_style.PROFILE.name}\n"

CONTROLS: Final = (
    Control(frontmatter.MISSING, edit(_MD, f"---\n{_NAME}", _NAME)),
    Control(frontmatter.EXTRA_KEYS, edit(_MD, _NAME, f"{_NAME}owner: nobody\n")),
    # Frontmatter with no name. Misspelling the key instead also adds a
    # key the spec does not have.
    Control(frontmatter.REQUIRED, edit(_MD, _NAME, "")),
    Control(frontmatter.NAME, edit(_MD, _NAME, "name: another-style\n")),
    Control(frontmatter.FOLDED, edit(_MD, "description: >-\n", "description: >\n")),
    Control(frontmatter.ANGLE_BRACKET, edit(_MD, "an async task", "an <async> task")),
    on_demo(
        frontmatter.TEMPLATE,
        edit(
            DEMO_MD,
            "  Use when writing or reviewing Demo code.",
            "  For writing or reviewing Demo code.",
        ),
    ),
    # A count in the description, which every revision changes.
    on_demo(
        frontmatter.COUNTED,
        edit(
            DEMO_MD,
            "a demo program and its tests.",
            "a demo program and its tests, in 3 rules.",
        ),
    ),
    # The template filled, at length.
    on_demo(
        frontmatter.BOUNDED,
        edit(
            DEMO_MD,
            "a demo program and its tests.",
            f"a demo program{', a demo program' * 40} and its tests.",
        ),
    ),
)
