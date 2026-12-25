"""The controls of `citations`."""

from dataclasses import replace
lazy from typing import Final

from agent_skill.checks import citations
from agent_skill.checks.controls.demo import (
    DECIDED_ROW,
    DEMO,
    DEMO_ERRORS,
    EXIT_CHECK,
    PROFILE,
    on_demo,
)
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    CONCURRENCY,
    PY,
    RS,
    TESTING,
    ZS,
    drop_line,
    each,
    edit,
    remove,
    untouched,
)
from agent_skill.lang.python import PythonSnippet
from agent_skill.toolchains import python, rust, zig
lazy from agent_skill.checks.controls.record import Defect

# The configuration python-style ships.
_RUFF_TOML: Final = f"{PY}/assets/ruff.toml"
_TY_TOML: Final = f"{PY}/assets/ty.toml"

# The chapters whose tables the controls edit, beside `TESTING`.
_TYPES: Final = f"{PY}/references/types.md"
_BUILD_RS: Final = f"{RS}/references/build.md"
_ERRORS_ZS: Final = f"{ZS}/references/errors.md"

#: The Check of the rule on `f_locals` in `CONCURRENCY`, which a control
#: makes cite a code.
_F_LOCALS: Final = "`rg -n 'f_locals' src/`"

#: What a row injected for a lint `ALL` sets says after what it forbids,
#: so that the defect it carries is the only one.
_LISTED: Final = "— listed because a control says so"

#: The head of a chapter's `Decided by tools` table. A chapter has one,
#: so a row is injected under it: a second table is not read.
_TABLE: Final = "| Tool | Lint | Level | Forbids |\n|---|---|---|---|\n"


def _row(rel: str, row: str) -> Defect:
    """Add `row` first under one chapter's `Decided by tools` table."""
    return edit(rel, _TABLE, f"{_TABLE}{row}\n")


def _citing(code: str) -> Defect:
    """Make a rule of `CONCURRENCY` cite `code`."""
    cites = f"**Check:** {code} decides this. {_F_LOCALS}"
    return edit(CONCURRENCY, f"**Check:** {_F_LOCALS}", cites)


#: A rule cites `C408`, and the asset turns `C408` off. The family is
#: the point: `C408` stripped of its digits is `C`, which a list naming
#: the family `C4` would not hold, so the citation would be dropped as
#: prose. No row names `C408`, so only the cited-code branch can report
#: it.
_DISABLED_C4: Final = each(
    edit(_RUFF_TOML, '"CPY001",\n', '"CPY001",\n  "C408",\n'), _citing("C408")
)

CONTROLS: Final = (
    Control(
        python.TY_UNKNOWN_SETTING,
        edit(_TY_TOML, "[analysis]", 'not-a-ty-rule = "error"\n\n[analysis]'),
        also={
            python.TY_UNVERIFIED: (
                "a rule ty does not have is one no table of verified rules can name"
            ),
            citations.UNROWED: (
                "a rule set one by one is owed a row, and a row naming a rule ty "
                "does not have is `ty_row_unknown`'s"
            ),
        },
    ),
    Control(
        python.RUFF_ROW_DISABLED,
        _row(
            TESTING, f"| ruff | `COM812` | error | a missing trailing comma {_LISTED} |"
        ),
    ),
    Control(
        python.TY_ROW_UNKNOWN,
        _row(TESTING, f"| ty | `not-a-ty-rule` | error | nothing {_LISTED} |"),
    ),
    Control(
        python.TY_ROW_LEVEL,
        edit(
            f"{PY}/references/async.md",
            "| ty | `deprecated` | warn |",
            "| ty | `deprecated` | error |",
        ),
    ),
    # A code the standard cites and ruff has never had.
    Control(python.UNKNOWN_CODE, _citing("ASYNC101")),
    Control(python.WITHDRAWN_CODE, _citing("ANN101")),
    Control(python.DISABLED_CODE, _DISABLED_C4),
    # With its row: a rule set one by one is owed one.
    Control(
        python.TY_UNVERIFIED,
        each(
            edit(_TY_TOML, "[analysis]", 'redundant-cast = "error"\n\n[analysis]'),
            _row(TESTING, "| ty | `redundant-cast` | error | a cast to its own type |"),
        ),
    ),
    # With its row, which would otherwise name a rule nothing sets.
    Control(
        python.TY_UNSHIPPED,
        each(
            drop_line(_TY_TOML, "unsupported-dynamic-base = "),
            drop_line(_TYPES, "| ty | `unsupported-dynamic-base`"),
        ),
    ),
    # With its row, which states the level the configuration sets.
    Control(
        python.TY_LEVEL,
        each(
            edit(
                _TY_TOML,
                'unsupported-dynamic-base = "error"',
                'unsupported-dynamic-base = "warn"',
            ),
            edit(
                _TYPES,
                "| ty | `unsupported-dynamic-base` | error |",
                "| ty | `unsupported-dynamic-base` | warn |",
            ),
        ),
    ),
    Control(
        rust.NO_CARGO_TOML,
        remove(f"{RS}/assets/Cargo.toml"),
        also={
            citations.ROW_REASON: (
                "with no manifest the configuration sets no lint one by one, so "
                "every row owes the reason a row of a lint on by default gives"
            )
        },
    ),
    Control(
        rust.UNKNOWN_LINT,
        _row(
            _BUILD_RS,
            "| clippy | `unwarp_used` | deny | an unwrap — listed because it is "
            "misspelled |",
        ),
    ),
    # The asset denies it; a row saying `warn` describes a build that is
    # not shipped.
    Control(
        rust.LINT_LEVEL,
        edit(
            _BUILD_RS,
            "| clippy | `unwrap_used` | deny |",
            "| clippy | `unwrap_used` | warn |",
        ),
    ),
    Control(
        zig.NO_PROBE, _row(_ERRORS_ZS, "| zig | `no such error` | error | nothing |")
    ),
    # A row removed while the profile keeps its probe. Renaming the
    # row's error instead also leaves a row with no probe, so it fires
    # `zig_no_probe` and never a probe printing another error.
    Control(
        zig.PROBE_NO_ROW,
        drop_line(_ERRORS_ZS, "| zig | `cannot return from defer expression` |"),
    ),
    Control(
        citations.ROW_TOOL,
        _row(TESTING, f"| mypy | `strict` | error | an untyped call {_LISTED} |"),
    ),
    Control(
        citations.ROW_LEVEL,
        edit(TESTING, "| ruff | `PT011` | error |", "| ruff | `PT011` | warn |"),
    ),
    # A lint set to fail a run that no row lists.
    on_demo(
        citations.UNROWED,
        edit(
            f"{DEMO}/assets/ty.toml",
            'division-by-zero = "error"\n',
            'division-by-zero = "error"\npossibly-missing-attribute = "warn"\n',
        ),
    ),
    on_demo(
        citations.ROWED_TWICE,
        edit(DEMO_ERRORS, DECIDED_ROW, f"{DECIDED_ROW}{DECIDED_ROW}"),
    ),
    # A row of a lint the configuration does not set, and no reason.
    on_demo(
        citations.ROW_REASON,
        edit(
            DEMO_ERRORS,
            DECIDED_ROW,
            f"{DECIDED_ROW}| ty | `deprecated` | warn | a deprecated API |\n",
        ),
    ),
    on_demo(
        citations.ONLY_LINT,
        edit(
            DEMO_ERRORS,
            EXIT_CHECK,
            "**Check:** ty `division-by-zero`.",
        ),
    ),
    # The examples excused from a lint, with no reason given.
    on_demo(
        citations.ALLOW_REASON,
        untouched,
        profiles={
            PROFILE.name: replace(
                PROFILE, toolchain=PythonSnippet(allowlist={"D100": ""})
            )
        },
    ),
)
