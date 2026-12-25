"""The controls of `evals`.

Each refused selection is the demo's; what is on disk is the shipped
standards' suite.
"""

import shutil
from dataclasses import replace
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import evals
from agent_skill.checks.controls import demo
from agent_skill.checks.controls.demo import DEMO_ERRORS, DEMO_MIGRATION
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    FixtureGoneError,
    append,
    defect,
    each,
    edit,
    write,
)
from agent_skill.layout import EVALS, SKILLS
from agent_skill.profiles.record import Evals, listed
lazy from agent_skill.checks.controls.record import Defect, Edited
lazy from agent_skill.report import Branch

#: The one row of the demo's migration table its selection names.
_OLD_NAME: Final = "| `old_name` | `new_name` | gone | 1.2 | DS-MIG-01 |\n"


def _alone(root: Path) -> Edited:
    """Leave the demo and no other standard.

    The selection refused is then the demo's and no other. A refused
    selection leaves nothing to compare, so the copy's suite is no
    defect beside it.
    """
    shutil.rmtree(root / SKILLS)
    (root / SKILLS).mkdir()
    return demo.built(root)


def _on_selection(
    branch: Branch, *defects: Defect, chosen: Evals | None = None
) -> Control:
    """Return a control on the demo alone and its eval selection.

    `chosen` reads the demo with a selection other than its own.
    """
    read = replace(demo.PROFILE, evals=chosen or demo.PROFILE.evals)
    return Control(branch, each(_alone, *defects), profiles={read.name: read})


@defect
def _in_first_case(root: Path, rel: str, text: str) -> Edited:
    """Add `text` to a file of the suite's first case, new or not."""
    case = next(iter(sorted((root / EVALS).glob("*/*/prompt.md"))), None)
    if case is None:
        raise FixtureGoneError(EVALS.as_posix(), "a case")
    path = (case.parent / rel).relative_to(root).as_posix()
    return (append if (root / path).exists() else write)(path, text)(root)


CONTROLS: Final = (
    _on_selection(
        evals.UNKNOWN_RULE,
        chosen=Evals(review=listed("DS-ERR-09"), migrate=("old_name",)),
    ),
    # The rule's only example is GOOD.
    _on_selection(
        evals.NO_BAD,
        edit(
            DEMO_ERRORS,
            "// verified — BAD\nopen(path) -> File\n",
            "// verified — GOOD\nopen(path) -> Result<File>\n",
        ),
    ),
    _on_selection(
        evals.BAD_CITES,
        edit(
            DEMO_ERRORS,
            "open(path) -> File\n",
            "open(path) -> File // DS-ERR-02 forbids what follows\n",
        ),
    ),
    # The row is an earlier release's, so section 2.2 does not list it.
    _on_selection(
        evals.NOT_GONE,
        edit(DEMO_MIGRATION, _OLD_NAME, _OLD_NAME.replace("| 1.2 |", "| 1.1 |")),
    ),
    _on_selection(
        evals.SHAPE,
        edit(
            DEMO_MIGRATION,
            _OLD_NAME,
            f"{_OLD_NAME}| `old_call(…)` | `new_call(…)` | gone | 1.2 | DS-MIG-01 |\n",
        ),
        chosen=Evals(review=listed("DS-ERR-01"), migrate=("old_call(…)",)),
    ),
    _on_selection(
        evals.NO_CODE_SPAN,
        edit(DEMO_MIGRATION, _OLD_NAME, _OLD_NAME.replace("`new_name`", "new_name")),
    ),
    # A case's prompt, edited by hand.
    Control(evals.DRIFT, _in_first_case("prompt.md", "\nAnswer in one word.\n")),
    # A grader written by hand, and a judge, which no generated case is.
    Control(
        evals.EXTRA,
        _in_first_case(
            "graders/judge.md",
            "---\ntype: llm\n---\n\nPASS if the reply names the rule it applies.\n",
        ),
    ),
)
