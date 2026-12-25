"""The controls of `concepts`, each on the demo standards alone."""

import shutil
from dataclasses import replace
lazy from collections.abc import Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import concepts
from agent_skill.checks.controls import demo
from agent_skill.checks.controls.demo import DEMO_ERRORS, DEMO_MD
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    append,
    each,
    edit,
    remove,
    untouched,
    write,
)
from agent_skill.layout import ABSTRACT, SKILLS
lazy from agent_skill.checks.controls.record import Defect, Edited
lazy from agent_skill.profiles import Profile
lazy from agent_skill.report import Branch

# The demo abstract standard's two chapters.
_ERRORS: Final = f"{ABSTRACT}/errors.md"
_MIGRATION: Final = f"{ABSTRACT}/migration.md"

#: The demo's row of the second entry of `_ERRORS`.
_ROW: Final = f"| {demo.PROFILE.name} | DS-ERR-02 | realizes | [M] | |\n"

#: The demo's decided row, of the third entry.
_DECIDED: Final = (
    f"| {demo.PROFILE.name} | `division-by-zero` | decided | | the checker proves it "
    "on its own |\n"
)


def _alone(root: Path) -> Edited:
    """Leave the demo standards and their abstract one, and no other.

    The demo abstract standard's entries name the demo's rules and no
    shipped standard's, so a shipped standard read beside it would
    answer none of them.
    """
    shutil.rmtree(root / SKILLS)
    (root / SKILLS).mkdir()
    return (*demo.built(root), *demo.built_delta(root), *demo.build_abstract(root))


def _on_concepts(
    branch: Branch, inject: Defect, profiles: Mapping[str, Profile] | None = None
) -> Control:
    """Return a control on the demo standards and their abstract one."""
    read = {**demo.PROFILES, **(profiles or {})}
    return Control(branch, each(_alone, inject), profiles=read)


def _with_domain(**domain: str) -> dict[str, Profile]:
    """Return the demo's profile, declaring its domain chapters."""
    return {demo.PROFILE.name: replace(demo.PROFILE, domain=domain)}


CONTROLS: Final = (
    _on_concepts(concepts.UNREAD, write(f"{ABSTRACT}/notes.md", "# Notes\n")),
    _on_concepts(
        concepts.TEMPLATE,
        edit(_ERRORS, "Scope: what a unit does", "Covers what a unit does"),
    ),
    # Two spaces where one is printed: the scope is still a scope.
    _on_concepts(
        concepts.CANONICAL, edit(_ERRORS, "Scope: what a unit", "Scope:  what a unit")
    ),
    # The heading and its contents line alike: only the number is off.
    _on_concepts(
        concepts.NUMBERING, edit(_ERRORS, "AS-ERR-03 [M]", "AS-ERR-04 [M]", 2)
    ),
    _on_concepts(
        concepts.WRONG_FAMILY, edit(_ERRORS, "AS-ERR-03 [M]", "AS-MIG-03 [M]", 2)
    ),
    _on_concepts(
        concepts.ENTRY_SHAPE,
        edit(
            _ERRORS,
            "the program decides whether to stop.\n",
            "the program decides whether to stop.\n\n**Why:** it alone knows.\n",
        ),
    ),
    _on_concepts(
        concepts.INLINE_CODE,
        edit(_ERRORS, "that meets one reports it.", "that meets one returns `Err`."),
    ),
    _on_concepts(concepts.MISSING_ROW, edit(_ERRORS, _ROW, "")),
    _on_concepts(
        concepts.DELTA_ROW,
        edit(
            _ERRORS,
            _ROW,
            f"{_ROW}| {demo.DELTA.name} | DL-ERR-02 | realizes | [M] | |\n",
        ),
    ),
    _on_concepts(
        concepts.UNKNOWN_STANDARD,
        edit(_ERRORS, _ROW, f"{_ROW}| ghost-style | GS-ERR-02 | realizes | [M] | |\n"),
    ),
    _on_concepts(
        concepts.TWO_RULES_ONE_ENTRY,
        edit(
            _ERRORS,
            _DECIDED,
            f"{_DECIDED}| {demo.PROFILE.name} | | absent | | no such value |\n",
        ),
    ),
    # The second entry decided by the third's lint, so one row is two
    # entries' and every other property holds.
    _on_concepts(concepts.TWO_ROWS_ONE_RULE, edit(_ERRORS, _ROW, _DECIDED)),
    _on_concepts(
        concepts.NOT_A_RULE, edit(_ERRORS, _ROW, _ROW.replace("DS-ERR-02", "DS-ERR-09"))
    ),
    # The entry made `[S]`, heading and contents alike: its rule is
    # `[M]`, and a row that keeps the tier says `realizes`.
    _on_concepts(concepts.RELATION, edit(_ERRORS, "AS-ERR-02 [M]", "AS-ERR-02 [S]", 2)),
    _on_concepts(
        concepts.NO_REASON,
        edit(
            _ERRORS,
            "| decided | | the checker proves it on its own |",
            "| decided | | |",
        ),
    ),
    # The cell kept by hand: the rule is `[M]`, and so is the entry.
    _on_concepts(
        concepts.STALE_TIER, edit(_ERRORS, _ROW, _ROW.replace("| [M] |", "| [S] |"))
    ),
    # A rule of the migration chapter, also `[M]`, realizing an errors
    # entry.
    _on_concepts(
        concepts.WRONG_CHAPTER,
        edit(_ERRORS, _ROW, _ROW.replace("DS-ERR-02", "DS-MIG-01")),
    ),
    _on_concepts(
        concepts.ABSTRACT_CITED, append(DEMO_ERRORS, "\nAS-ERR-01 states it.\n")
    ),
    # The abstract migration chapter gone: the demo's and the delta's
    # migration chapters are an abstract chapter's no longer, and no
    # profile declares them.
    _on_concepts(concepts.UNDECLARED_DOMAIN, remove(_MIGRATION)),
    # Migration a declared domain chapter of both, and the demo's rule
    # of it realizing an errors entry.
    _on_concepts(
        concepts.DOMAIN_REALIZES,
        each(
            remove(_MIGRATION),
            edit(_ERRORS, _ROW, _ROW.replace("DS-ERR-02", "DS-MIG-01")),
        ),
        profiles={
            p.name: replace(p, domain={"migration": "the demo's release history"})
            for p in demo.PROFILES.values()
        },
    ),
    _on_concepts(
        concepts.DOMAIN_MISSING, untouched, profiles=_with_domain(macros="demo macros")
    ),
    _on_concepts(
        concepts.DOMAIN_ABSTRACT,
        untouched,
        profiles=_with_domain(migration="the demo's release history"),
    ),
    # The demo's one question reworded, its answer kept.
    _on_concepts(
        concepts.QUESTIONS,
        edit(DEMO_MD, "1. **What can be deleted?**", "1. **What can be removed?**"),
    ),
)
