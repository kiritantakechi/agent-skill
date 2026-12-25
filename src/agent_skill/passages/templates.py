"""The templates, and the values each skill fills them with."""

import re
from dataclasses import dataclass
from pathlib import Path
lazy from collections.abc import Mapping
lazy from typing import Final

from agent_skill.doc import Doc, Paragraph
from agent_skill.passages.outline import MAP, REVIEW
lazy from agent_skill.doc import Block
lazy from agent_skill.lang import language
lazy from agent_skill.model import Skill
lazy from agent_skill.toolchains import toolchain_for

_HERE: Final = Path(__file__).parent

#: A template block that is only `…`: a region the skill writes itself.
FREE: Final = Paragraph(("…",))

_SLOT: Final = re.compile(r"\{([a-z_]+)\}")


@dataclass(frozen=True, slots=True)
class Passage:
    """One shared passage.

    Where it lives, and the template it is filled from.
    """

    document: str  #: path relative to the skill root
    section: str  #: the H2 it fills
    template: str  #: file under this package

    def text(self) -> str:
        """Return the template, read from this package."""
        return (_HERE / self.template).read_text()


PASSAGES: Final[tuple[Passage, ...]] = (
    Passage("SKILL.md", "How to use this standard", "how-to-use.md"),
    Passage("SKILL.md", "1. Tiers", "tiers.md"),
    Passage("SKILL.md", "5. Review checklist", "review-checklist.md"),
    Passage("SKILL.md", MAP, "reference-map.md"),
    Passage("SKILL.md", "7. Bundled assets", "bundled-assets.md"),
    Passage(REVIEW, "Severity model", "severity.md"),
)


def render(passage: Passage, values: Mapping[str, str]) -> tuple[Block, ...]:
    """Return the passage's blocks, filled in: fixed blocks, or `FREE`.

    A list an optional item was left out of has no gap to close: a
    list's numbers are printed from its start, not kept as written.
    """
    lines: list[str] = []
    for line in passage.text().split("\n"):
        # An empty slot on a line of its own leaves the line out.
        # Substituted first, it would leave a blank line, which ends the
        # list it was in.
        alone = _SLOT.fullmatch(line.strip())
        if alone and not values.get(alone.group(1), ""):
            continue
        lines.append(_filled(line, values))
    return Doc.parse("\n".join(lines)).blocks


def slots(skill: Skill) -> dict[str, str]:
    """Return every value a template may name, for one skill."""
    profile = skill.profile
    toolchain = profile.toolchain
    comment = language(profile.languages[0] if profile.languages else "").comment
    return {
        "language": profile.language,
        "target": profile.target,
        "prefix": profile.prefix,
        "comment": comment,
        "verified_as": profile.verified_as.format(
            pin=profile.release,
            toolchain=str(toolchain.pin.version.public) if toolchain else "",
        ),
        "tools": ", ".join(f"`{t}`" for t in profile.tools),
        "strict_scope": profile.strict_scope,
        "delta_step": f"9. {profile.delta_step}" if profile.delta_step else "",
        "rules": str(len(skill.chapter_rules)),
        "excused": _excused(skill),
    }


def description_template() -> str:
    """Return the template every frontmatter description follows.

    The use case first, the artifacts that trigger it, the target; each
    `…` the standard's own words. One line, since a frontmatter field is
    matched as text rather than aligned as blocks.
    """
    return " ".join((_HERE / "description.md").read_text().split())


def description(skill: Skill) -> re.Pattern[str]:
    """Return the template `skill`'s description fills, as a pattern.

    Each fixed word as written, any run of spaces as one, and each `…` a
    region of the standard's own that says something.
    """
    filled = _filled(description_template(), slots(skill))
    fixed = (re.escape(part).replace(r"\ ", r"\s+") for part in filled.split("…"))
    return re.compile(r"(.*?\S.*?)".join(fixed))


def _filled(text: str, values: Mapping[str, str]) -> str:
    """Put each value in its slot; a slot with none stays as written."""
    return _SLOT.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def _excused(skill: Skill) -> str:
    """Return the sentence naming what an example is excused from.

    Empty for a standard whose examples are held to all of it. Read from
    the toolchain, so the legend cannot drift from what the examples are
    checked under, and no undocumented function reads as a violation
    with nothing saying it is excused.
    """
    toolchain = toolchain_for(skill.profile.toolchain)
    codes = [f"`{c}`" for c in sorted(toolchain.excused(skill) if toolchain else {})]
    if not codes:
        return ""
    if not codes[1:]:
        named, them = codes[0], "it"
    else:
        named = " and ".join((", ".join(codes[:-1]), codes[-1]))
        them = "them"
    # "Cannot meet", not "asks for": `unsafe_code` forbids what the
    # `unsafe` chapter shows. And held to them only where the shipped
    # configuration applies them: python-style's exempts `tests/**`.
    return (
        f"An example is excused from {named} of the shipped configuration, which a "
        f"lone example cannot meet; your own code is held to {them} wherever that "
        f"configuration applies {them}."
    )
