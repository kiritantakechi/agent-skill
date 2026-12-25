"""The checks.

Every check is a function of the whole tree that yields findings. It
prints nothing and exits nothing, so the command line, pytest, and the
negative controls all drive the same code. A check about one skill at a
time is written as a function of a skill and lifted by `per_skill`.

One module per check, named after it. Importing one registers nothing:
`CHECKS` names every check, so which there are never depends on what has
been imported.
"""

from agent_skill.checks.record import Check, check, per_skill
from agent_skill.checks.registry import CHECKS

__all__ = ["CHECKS", "Check", "check", "per_skill"]
