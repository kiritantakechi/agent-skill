"""What is documented of each check, compared against the checks.

`docs/harness.md` says of each check what it catches and why that is
worth a check. A table of every check is held to every check: a
check with no row, or a row with no reason, fails.

The row describing `controls` states its scope as the check states it: a
claim about "every other check" would be false while any check is
exempt, and an unverified universal claim is the very defect `controls`
exists for.

Scope is deliberately narrow. This reads the table's first column (which
checks are named) and whether the third column is non-empty (whether
each carries a reason). Wording, column order and prose style are
outside it: a check that fires on rewording is a check people learn to
ignore.

What it cannot decide is whether a reason is *true*. That is a
reviewer's judgment, and a check pretending to make it would be a check
that cannot.
"""

import re
lazy from collections.abc import Iterator, Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks.record import check
from agent_skill.doc import Doc, Table, walk
from agent_skill.ids import Location
from agent_skill.layout import CHECKOUT, DOCS
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.checks.record import Check
lazy from agent_skill.model import Tree

#: The header of the table of checks, which tells it from any other.
HEADER: Final = ("Check", "Catches", "Why")

#: The first cell of a row naming a check: its name in a code span.
NAME: Final = re.compile(r"`([a-z-]+)`")

#: The cells a row needs after the name: what it catches, and why.
MIN_CELLS: Final = 2

#: The document this check reads, where every finding of it lies.
DOCUMENT: Final = (DOCS / "harness.md").as_posix()

# The branches a finding of this check comes from.
ABSENT: Final = Branch("documented", "absent", Level.FAIL)
UNDOCUMENTED: Final = Branch("documented", "undocumented", Level.FAIL)
STALE_ROW: Final = Branch("documented", "stale_row", Level.FAIL)
NO_REASON: Final = Branch("documented", "no_reason", Level.FAIL)
SCOPE: Final = Branch("documented", "scope", Level.FAIL)


def document(tree: Tree) -> Path:
    """Return the document beside the tree checked, not this checkout.

    `controls` copies the tree, injects a defect and re-runs the check
    over the copy. A check that reads a path fixed at import time reads
    the original every time, so no control could ever reach it — which
    is how a check ends up exempt from the guarantee that it can fail.
    """
    root = tree.repository
    return (CHECKOUT if root is None else root) / DOCUMENT


def documented_rows(text: str) -> dict[str, tuple[str, str]]:
    r"""Return each documented check: what it catches, and why.

    Both as the table of checks states them, read from the document's
    tree, whose table cells are split only at an unescaped `|`. A GFM
    table needs `\|` for a literal pipe, code span or not, and a cell
    scanned as `[^|]*` stops at the escape: a reason that opens with
    `` `\|` `` would come back as two characters, and pass for one.

    A row with fewer than two cells after the name is not a row this can
    read, and is left out — which surfaces as the check it names being
    undocumented, rather than as silence.
    """
    return {
        m[1]: (cells[0], cells[-1])
        for table in walk(Doc.parse(text).blocks)
        if isinstance(table, Table) and table.header == HEADER
        for first, *cells in table.rows
        if (m := NAME.fullmatch(first)) and len(cells) >= MIN_CELLS
    }


@check("documented", "the table of checks, against the checks")
def documented(tree: Tree, *, checks: Mapping[str, Check]) -> Iterator[Finding]:
    """Check the document's table of checks against those there are."""
    source = document(tree)
    where = Location(file=DOCUMENT)
    if not source.is_file():
        yield Finding("is absent, and with it the table of checks", where, ABSENT)
        return

    rows = documented_rows(source.read_text())

    for name in sorted(checks.keys() - rows.keys()):
        yield Finding(
            f"`{name}` is a check and has no row — "
            "the table that gives a reason for every check is missing one",
            where,
            UNDOCUMENTED,
        )
    for name in sorted(rows.keys() - checks.keys()):
        yield Finding(
            f"has a row for `{name}`, which is not a check — "
            f"documentation outliving its subject is documentation nobody re-read",
            where,
            STALE_ROW,
        )

    for name in sorted(rows.keys() & checks.keys()):
        if not rows[name][1].strip():
            yield Finding(
                f"`{name}` is documented with no reason it exists — the table's "
                "claim is that every check has one. Whether the reason is true is a "
                "reviewer's call; whether there is one is this check's",
                where,
                NO_REASON,
            )

    # A row that describes a check's coverage as a rule over a set that
    # changes goes stale when the set does, not when the document is
    # edited. Which rows those are is the checks' to say (`covers`).
    for c in checks.values():
        if c.covers and c.name in rows and c.covers not in rows[c.name][0]:
            yield Finding(
                f"the `{c.name}` row describes its scope as "
                f"{rows[c.name][0].strip()!r}, which does not say {c.covers!r} — a "
                "row stating a count or an 'every' goes stale the next time what "
                "it covers changes",
                where,
                SCOPE,
            )
