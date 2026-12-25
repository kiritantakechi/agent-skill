"""Per-skill knowledge, kept out of the skill directory.

The generic checks know what a skill *is*: a `SKILL.md` with
frontmatter, a `references/` of chapters, an `assets/`, and fenced
examples that carry a marker. Everything a check needs to know about
*this particular* standard — its rule prefix, its languages, the
exemptions its own rules state, the predicates that turn its `[M]` rules
into patterns — lives in a profile here.

A profile is a record: a frozen literal in its standard's module, with
no behavior a check does not interpret. `PROFILES` names every one;
importing a profile's module registers nothing.

A skill with no profile still gets every generic check. It needs a
profile only to have its own rules applied to its own examples.

Profiles live in the package rather than beside a skill because a
skill's directory is what ships: it is copied with the plugin, linked
into `~/.claude/skills/` and packaged into its `.skill`, so tooling
configuration inside it would reach the reader.
"""

from agent_skill.profiles.record import (
    Delta,
    Evals,
    LineRule,
    Near,
    NotDecisive,
    Profile,
    Structural,
    Unless,
)
from agent_skill.profiles.registry import PROFILES, profile_for

__all__ = [
    "PROFILES",
    "Delta",
    "Evals",
    "LineRule",
    "Near",
    "NotDecisive",
    "Profile",
    "Structural",
    "Unless",
    "profile_for",
]
