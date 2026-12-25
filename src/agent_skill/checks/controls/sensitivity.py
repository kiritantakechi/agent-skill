"""The controls of `sensitivity`."""

lazy from typing import Final

from agent_skill.checks import sensitivity
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    CONCURRENCY,
    PY,
    TESTING,
    ZS,
    append,
    drop_rule,
    edit,
)

#: The pattern of PS-CONC-24's Check, which its fixture proves.
_TASKS: Final = "rg -n 'create_task|ensure_future' src/"

CONTROLS: Final = (
    Control(
        sensitivity.ORPHAN_FIXTURE, drop_rule(f"{PY}/references/api.md", "PS-API-06")
    ),
    # The gap nothing would say: a pattern shipped, and nothing proves
    # it fires.
    Control(
        sensitivity.UNACCOUNTED,
        append(
            TESTING,
            "\n### PS-TEST-99 [M] Injected\n\nX.\n\n**Why:** y.\n\n"
            "**Check:** `rg -n 'injected_call\\(' src/`.\n",
        ),
    ),
    # An unproven entry for a rule that no longer ships a pattern.
    Control(
        sensitivity.STALE_UNPROVEN,
        edit(
            f"{PY}/references/naming.md",
            "**Check:** `rg -n 'self\\.__[a-z]' src/` — every hit",
            "**Check:** every `self.__` name — every hit",
        ),
    ),
    Control(
        sensitivity.NO_CHECK,
        edit(
            CONCURRENCY,
            f"**Check:** `{_TASKS}`",
            f"Look for `{_TASKS}`",
        ),
    ),
    Control(
        sensitivity.NO_COMMAND,
        edit(
            CONCURRENCY,
            f"`{_TASKS}`",
            "every `create_task` or `ensure_future` call",
        ),
    ),
    Control(
        sensitivity.NO_ANSWER,
        edit(
            CONCURRENCY,
            _TASKS,
            _TASKS.replace("ensure_future", "ensure_future("),
        ),
    ),
    # A pattern beside proven ones that no fixture of its rule matches.
    # Proving a rule by `any` of its patterns would read this as
    # covered, and count a fixture as proving patterns it never touches.
    # Narrowing one of them instead leaves its fixture unmatched too,
    # which is the branch below.
    Control(
        sensitivity.PATTERN_UNCOVERED,
        edit(
            f"{ZS}/references/migration.md",
            "`rg -n 'containsAtLeastScalar\\(' src/`",
            "`rg -n 'containsAtLeastScalar\\(' src/`, "
            "`rg -n 'dumpCurrentStackTraceInjected' src/`",
        ),
    ),
    # The other direction of the cover, isolated. Pointing one pattern
    # at a fixture another already covers leaves *every pattern*
    # matching something, so only the orphaned fixture is left to report
    # — which is the branch that stops an uncovered pattern from being
    # "covered" by adding a snippet nobody related to the rule.
    Control(
        sensitivity.FIXTURE_UNCOVERED,
        edit(
            f"{ZS}/references/migration.md",
            "rg -n 'mem\\.eql\\(f(16|32|64|80|128),' src/",
            "rg -n 'containsAtLeastScalar' src/",
        ),
    ),
)
