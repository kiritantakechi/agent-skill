"""The check registry.

Every check is a function of the whole tree that yields findings. It
prints nothing and exits nothing, so the command line, pytest, and the
negative controls all drive the same code. A check about one skill at a
time is written as a function of a skill and lifted by `per_skill`.
"""

from agent_skill.checks.registry import (
    Check,
    PerSkill,
    all_checks,
    by_name,
    check,
    per_skill,
)

__all__ = ["Check", "PerSkill", "all_checks", "by_name", "check", "per_skill"]
