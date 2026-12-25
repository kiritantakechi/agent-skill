"""Revise a standard's rules: one operation, with laws.

Removing, merging, demoting, moving and renumbering rules, and renaming
the chapters that hold them, are one map here, never two commands run in
order with a hand edit between them. A plan says what some old IDs
become: the rule each merged into, the lint-table row that replaces it,
its removal and why, or the place in another chapter it moves to. Dense
renumbering closes it, mapping the rules each family keeps, in order,
onto 01, 02, ….

A move is a permutation of places before the renumbering, so the same
renumbering closes it: the rule takes its new chapter's code, and both
families close up. A move into a chapter the standard does not ship
creates it, in the chapter template with its scope left to write, and
section 6 names it; a chapter a plan leaves with nothing in it goes,
with its row. A core rule `SKILL.md` states of its own may be merged
into the chapter rule it abbreviated, or removed: its item in section 4
becomes that rule's line, or goes.

One rewrite then applies the renumbering and the plan's merges to every
rule ID in the repository at once, so an ID that dense numbering hands
to another rule is never rewritten twice. It reaches the abstract
standard, whose rows each name a rule, and `references/renames.md`
records what every old ID became.

Nothing is written unless the result means what the input meant. Every
rule keeps its title under its new ID; no citation names a rule the plan
takes away; and no citation of an ID that named no rule comes to name
one. The last is the capture a person cannot see afterwards, because a
captured citation reads exactly like a correct one.

The laws are tested on throwaway copies of the shipped standards
(`tests/test_revise_laws.py`): a pure renumbering or chapter rename,
followed by its inverse, restores every file byte for byte; so does a
move followed by the move back to the rule's old place; an empty plan
writes nothing and reports nothing; and every ID cited before a revision
names the same rule after it, or the rename table says what it became.
"""

from agent_skill.revise.plan import (
    Becomes,
    Moved,
    Plan,
    PlanError,
    ReviseError,
    read_plan,
)
from agent_skill.revise.revision import Revision, revise

__all__ = [
    "Becomes",
    "Moved",
    "Plan",
    "PlanError",
    "ReviseError",
    "Revision",
    "read_plan",
    "revise",
]
