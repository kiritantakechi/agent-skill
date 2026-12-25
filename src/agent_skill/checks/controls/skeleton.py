"""The controls of `skeleton`."""

lazy from typing import Final

from agent_skill.checks import skeleton
from agent_skill.checks.controls.demo import (
    DECIDED_ROW,
    DEMO_ERRORS,
    DEMO_MD,
    DEMO_MIGRATION,
    on_demo,
)
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    BV,
    PY,
    TESTING,
    append,
    drop_paragraph,
    edit,
    remove,
    rename,
)

_MD: Final = f"{PY}/SKILL.md"
_REVIEW: Final = f"{PY}/references/review-checklist.md"
_MIGRATION: Final = f"{PY}/references/migration.md"
_RENAMES: Final = f"{PY}/references/renames.md"

#: A row of `_RENAMES`, for a rule a lint replaced.
_DEMOTED: Final = "| `PS-ERR-09` | lint `ruff:E722` |"

#: A rule of the async family, filed in the testing chapter. New, so no
#: rename row names it and only the family branch can report it.
_MISFILED: Final = (
    "\n### PS-ASYNC-99 [M] Misfiled\n\nX.\n\n**Why:** y.\n\n**Check:** z.\n"
)

CONTROLS: Final = (
    Control(
        skeleton.TITLE, edit(_MD, "# Python Style — 3.15\n", "# Python Style 3.15\n")
    ),
    # A section title with a subtitle the other standards do not have.
    Control(
        skeleton.SECTION,
        edit(_MD, "## 3. Design principles\n", "## 3. Design principles — less\n"),
    ),
    Control(skeleton.EXTRA_SECTION, append(_MD, "\n## 8. Appendix\n\nMore.\n")),
    Control(
        skeleton.MAP_COLUMNS,
        edit(_MD, "| File | Rule IDs | Covers |", "| File | IDs | Covers |"),
    ),
    # Section 5 drifting from the protocol's review order.
    Control(
        skeleton.REVIEW_ORDER, edit(_MD, "10. **The build.**", "10. **The release.**")
    ),
    # A chapter none of whose rules section 4 lists: renaming one it
    # lists leaves section 4 naming rules no mapped chapter holds.
    Control(
        skeleton.CHAPTER_NAME, rename(f"{PY}/references/performance.md", "perf.md")
    ),
    # A contents section with no `---` after its list, so the chapter
    # layer refuses the file, and every check reads it as one with no
    # rules and no tables. The rename history, since refusing a chapter
    # whose rules or lint rows a rename row names leaves that row
    # pointing at nothing.
    Control(
        skeleton.UNREAD,
        edit(
            _RENAMES,
            "\n## Rule IDs before",
            "\n## Contents\n\n- Rule IDs\n\n## Rule IDs before",
        ),
    ),
    Control(skeleton.FAMILY, append(TESTING, _MISFILED)),
    # The review protocol, not the migration chapter: the rename history
    # names the migration chapter's rules and lint rows, so removing it
    # leaves those rows pointing at nothing as well.
    Control(skeleton.REQUIRED_CHAPTER, remove(_REVIEW)),
    Control(
        skeleton.REVIEW_TITLE,
        edit(_REVIEW, "# Review protocol\n", "# Review procedure\n"),
    ),
    Control(
        skeleton.REVIEW_SECTIONS,
        edit(_REVIEW, "## Mechanical pass\n", "## Mechanical sweep\n"),
    ),
    Control(skeleton.SEVERITY, edit(_REVIEW, "| **Style** |", "| **Nit** |")),
    Control(
        skeleton.RENAME_SELF, edit(_RENAMES, _DEMOTED, "| `PS-ERR-09` | `PS-ERR-09` |")
    ),
    Control(
        skeleton.RENAME_TARGET,
        edit(_RENAMES, _DEMOTED, "| `PS-ERR-09` | `PS-ERR-99` |"),
    ),
    Control(
        skeleton.RENAME_LINT,
        edit(_RENAMES, _DEMOTED, "| `PS-ERR-09` | lint `ruff:E7229` |"),
    ),
    Control(
        skeleton.RENAME_REASON,
        edit(
            f"{BV}/references/renames.md",
            "| `BV-CAR-16` | removed — RS-BUILD-22 states it, "
            "and assets/Cargo.toml does it |",
            "| `BV-CAR-16` | removed — |",
        ),
    ),
    Control(skeleton.RENAME_SHAPE, edit(_RENAMES, _DEMOTED, "| `PS-ERR-09` | gone |")),
    Control(
        skeleton.NO_RANGES,
        drop_paragraph(_RENAMES, "Before the revision the families ran"),
    ),
    # An old ID dropped from the rename table while no rule carries it.
    Control(
        skeleton.UNCHANGED_GONE, edit(_RENAMES, "| `PS-API-22` | `PS-DOC-10` |\n", "")
    ),
    # A table the migration chapter keeps for itself, which `revise`
    # would not carry through a revision. Before `Decided by tools`,
    # which a chapter states last.
    Control(
        skeleton.RENAME_ELSEWHERE,
        edit(
            _MIGRATION,
            "\n## Decided by tools\n",
            "\n## Rule IDs before the Python 3.14 revision\n\n"
            "Before the revision the families ran `PS-MIG-01`.\n\n"
            "## Decided by tools\n",
        ),
    ),
    Control(
        skeleton.RENAMES_NAMED, drop_paragraph(_MIGRATION, "Every rule ID a revision")
    ),
    # The history listed on the reading path, as a chapter would be.
    Control(
        skeleton.RENAMES_ON_PATH,
        edit(
            _MD,
            "| `references/review-checklist.md` |",
            "| `references/renames.md` | — | every old rule ID |\n"
            "| `references/review-checklist.md` |",
        ),
    ),
    # The standard's own family code in the title.
    on_demo(
        skeleton.TITLE_CODE,
        edit(DEMO_ERRORS, "# Errors\n", "# DS-ERR — Errors\n"),
        also={
            skeleton.CORE_DRIFT: (
                "section 4 labels a chapter's rules with its title, so a title that "
                "changes leaves the label behind until `fmt` renders it again"
            )
        },
    ),
    on_demo(skeleton.NO_SCOPE, edit(DEMO_ERRORS, "Scope: what", "Covers what")),
    # A section after the tool table, which is last.
    on_demo(
        skeleton.DECIDED_LAST,
        edit(DEMO_ERRORS, DECIDED_ROW, f"{DECIDED_ROW}\n## Afterword\n\nNone.\n"),
    ),
    on_demo(
        skeleton.CHAPTER_NAMED,
        edit(
            DEMO_ERRORS,
            "**Why:** only the caller",
            "**Why:** as `references/migration.md` shows, only the caller",
        ),
    ),
    on_demo(
        skeleton.REALITY_SECTIONS,
        edit(DEMO_MD, "### 2.3 What Demo 1.2 gained", "### 2.3 New"),
    ),
    # The 2.3 item, its owner taken away.
    on_demo(
        skeleton.REALITY_OWNER,
        edit(DEMO_MD, "as an error (DS-ERR-02).", "as an error."),
    ),
    # A rule of section 4's own, beside the lines it projects.
    on_demo(
        skeleton.CORE_RULE,
        edit(
            DEMO_MD,
            "  - DS-MIG-01 [M] Write the new name of a renamed function\n",
            "  - DS-MIG-01 [M] Write the new name of a renamed function\n"
            "- **DS-CORE-01 `[M]`** Return an error the caller can handle "
            "(DS-ERR-01).\n",
        ),
    ),
    # A line whose tier is not its chapter rule's.
    on_demo(
        skeleton.CORE_DRIFT,
        edit(
            DEMO_MD,
            "  - DS-ERR-01 [M!] Return an error",
            "  - DS-ERR-01 [M] Return an error",
        ),
    ),
    # The table's target column names another release: no table is the
    # migration table, and one maps old spellings beside it.
    on_demo(
        skeleton.MIGRATION_TABLE,
        edit(
            DEMO_MIGRATION,
            "| Old | Demo 1.2 | Status | Since | Rule |",
            "| Old | Demo 1.1 | Status | Since | Rule |",
        ),
    ),
    # The alias row, of 1.1, which section 2.2 does not restrict to.
    on_demo(
        skeleton.MIGRATION_ROW,
        edit(
            DEMO_MIGRATION,
            "| `old_flag` | `new_flag` | alias | 1.1 | DS-MIG-01 |",
            "| `old_flag` | `new_flag` | alias | 1.1 | the renaming rule |",
        ),
    ),
    # A second row for one old spelling, at a status the command does
    # not seek and a release section 2.2 does not list, so only the key
    # is wrong.
    on_demo(
        skeleton.MIGRATION_TWICE,
        edit(
            DEMO_MIGRATION,
            "| `old_flag` | `new_flag` | alias | 1.1 | DS-MIG-01 |\n",
            "| `old_flag` | `new_flag` | alias | 1.1 | DS-MIG-01 |\n"
            "| `old_flag` | `newer_flag` | changed | 1.1 | DS-MIG-01 |\n",
        ),
    ),
    # The command, kept by hand, a row behind the table.
    on_demo(
        skeleton.MIGRATION_COMMAND, edit(DEMO_MIGRATION, "  -e 'old_flag' \\\n", "")
    ),
    # Section 2.1 kept by hand, the `gone` row of 1.2 beside the
    # `changed` one: a spelling the target rejects is no row of what
    # compiles and behaves differently, though the target made it, so
    # the subsection is not its rendering.
    on_demo(
        skeleton.CHANGED_DRIFT,
        edit(
            DEMO_MD,
            "| `open()` | returns an error for a missing file | DS-ERR-01 |\n",
            "| `open()` | returns an error for a missing file | DS-ERR-01 |\n"
            "| `old_name` | `new_name` | DS-MIG-01 |\n",
        ),
    ),
    # Section 2.2 kept by hand, a row of 1.1 beside the one of 1.2: the
    # alias row, which the migration table states, still compiles and is
    # no row the target made, so the subsection is not its rendering.
    on_demo(
        skeleton.GONE_DRIFT,
        edit(
            DEMO_MD,
            "| `old_name` | `new_name` | DS-MIG-01 |\n",
            "| `old_name` | `new_name` | DS-MIG-01 |\n"
            "| `old_flag` | `new_flag` | DS-MIG-01 |\n",
        ),
    ),
    # Section 7 grown past the bound, a paragraph at a time.
    on_demo(skeleton.SKILL_MD_LINES, append(DEMO_MD, "\nMore.\n" * 250)),
)
