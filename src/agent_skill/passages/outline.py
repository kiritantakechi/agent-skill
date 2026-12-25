"""The shape every `SKILL.md` and review protocol has: its headings."""

lazy from typing import Final

from agent_skill.doc import Heading
lazy from agent_skill.model import Skill

#: The severity model every review protocol uses: label, then meaning.
#: The examples column is each standard's own.
SEVERITIES: Final[tuple[tuple[str, str], ...]] = (
    (
        "Unsound",
        "Corrupts memory or data, or crashes the runtime, from code that looks safe",
    ),
    (
        "Stale",
        (
            "A spelling the target superseded — fails to build, or worse, "
            "builds and means something else"
        ),
    ),
    ("Incorrect", "Produces wrong results or crashes on reachable input"),
    ("Contract", "Breaks or under-specifies the public surface"),
    ("Design", "Works, but the shape will cost later"),
    ("Performance", "Measurable, avoidable cost"),
    ("Style", "Idiom and readability"),
)

#: The H2s of a review protocol, in order.
REVIEW_SECTIONS: Final[tuple[str, ...]] = (
    "Severity model",
    "Review order",
    "Mechanical pass",
    "Output format",
    "Refactoring a codebase to this standard",
)

REVIEW: Final = "references/review-checklist.md"

#: The `SKILL.md` section that maps each chapter to its family.
MAP: Final = "6. Reference map"


def skill_sections(skill: Skill) -> tuple[str, ...]:
    """Return the H2s of a conforming `SKILL.md`, in order."""
    target = f"{skill.profile.language} {skill.profile.target}"
    return (
        "How to use this standard",
        "1. Tiers",
        f"2. {target} reality check",
        "3. Design principles",
        "4. Core rules",
        "5. Review checklist",
        MAP,
        "7. Bundled assets",
    )


def title(skill: Skill) -> Heading:
    """Return the H1 of a conforming `SKILL.md`."""
    return Heading(1, f"{skill.profile.language} Style — {skill.profile.target}")
