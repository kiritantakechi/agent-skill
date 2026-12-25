"""Every passage the standards share is the template, filled in.

A passage copied from one `SKILL.md` to the next and edited in place
agrees with the others only nearly, and nothing notices. The template is
kept once in the package (`agent_skill/passages/`); each skill carries
the filled-in copy, because a skill is installed alone and must read
without its siblings. `agent-skill fmt` rewrites a drifted copy.
"""

lazy from collections.abc import Iterator

from agent_skill import passages
from agent_skill.checks.record import check, per_skill
lazy from agent_skill.model import Skill
lazy from agent_skill.report import Finding


@check("shared-text", "every shared passage is the template, filled in")
@per_skill
def shared_text(skill: Skill) -> Iterator[Finding]:
    """Yield each shared passage that is not its template, filled."""
    yield from passages.compare(skill)
