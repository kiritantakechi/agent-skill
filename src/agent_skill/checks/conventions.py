"""The standard's own rules, applied to its own examples.

An example edited to satisfy one rule can break a rule in another
chapter, and nothing that reads one chapter at a time sees it.

Tier governs adoption by a reader, not the library's own evidence, so an
`[S]` rule the library declines to follow in its own examples fails here
too.
"""

lazy from collections.abc import Iterator

from agent_skill.checks.lines import examples
from agent_skill.checks.record import check, per_skill
lazy from agent_skill.model import Skill
lazy from agent_skill.report import Finding


@check("conventions", "the standard's own rules over its own examples")
@per_skill
def conventions(skill: Skill) -> Iterator[Finding]:
    """Apply the profile's own rules to the skill's own examples.

    Each profile declares the branches its rules fire through.
    """
    yield from examples(skill)
