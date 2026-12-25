"""The rename history: what every ID before a revision is after it.

One table per major version, in `references/renames.md`: the ranges the
families ran over before it, and a row for each ID in them that changed.
"""

import json
from dataclasses import replace
lazy from collections.abc import Callable, Sequence
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.doc import Align, Paragraph, Table, words
from agent_skill.doc.chapter import RenameTable, Section, print_becomes
from agent_skill.ids import RuleId, Version, print_range
from agent_skill.layout import CLAUDE_MANIFEST, PLUGIN
from agent_skill.revise.plan import ReviseError
lazy from agent_skill.doc.chapter import Becomes

#: The title `renames.md` opens with.
TITLE: Final = "Renamed Rule IDs"

#: The scope it opens with.
SCOPE: Final = (
    "Scope: every rule ID a revision of this standard changed, and what it is now: a "
    "rule ID, a row of a `Decided by tools` table, or a removal and its reason. It "
    "states no rules. An ID cited under an earlier version of the plugin is in the "
    "first table named by a later one, and unchanged where there is none."
)

#: The sentence that names `renames.md` in the migration chapter, the
#: one place a reader holding an old ID is pointed to it.
NAMED: Final = (
    "Every rule ID a revision of this standard changed, and what it became, is in "
    "`references/renames.md`."
)

#: The sentence of a rename table's lead that states its ranges.
_RAN: Final = "Before the revision the families ran {}."

#: How a rename table opens: the ranges the families ran before.
_RANGES: Final = (
    f"{_RAN} The table lists every ID in those ranges that changed, and what it is "
    "now; an ID it does not list is unchanged."
)

#: A rename table's columns.
_HEADER: Final = ("Before", "Now")


def heading(root: Path) -> str:
    """Return the title of the table a revision of `root` writes.

    Named by the version that first has the new IDs: the major one after
    the plugin's, since an ID that changes meaning is what moves it. The
    manifest moves at the release, so every revision before it joins one
    table.
    """
    manifest = json.loads((root / PLUGIN / CLAUDE_MANIFEST).read_text())
    major, *_ = Version.parse(manifest["version"]).release
    return f"Rule IDs before {major + 1}.0.0"


def started(
    title: str, before: Sequence[RuleId], now: Callable[[RuleId], Becomes | None]
) -> Section:
    """Return a revision's table: the ranges, and what changed in them.

    `before` is every rule before it, and `now` what each becomes.
    """
    rows = tuple(
        (f"`{rid}`", print_becomes(becomes))
        for rid in before
        if (becomes := now(rid)) is not None and becomes != rid
    )
    table = Table(_HEADER, (Align.NONE, Align.NONE), rows)
    lead = Paragraph(words(_RANGES.format(_stated(before))))
    return Section(title, (lead, table), ())


def carried(section: Section, now: Callable[[RuleId], Becomes | None]) -> Section:
    """Return a rename table's section, carried through one revision.

    Each original the ranges state goes where its row leads, or stays
    itself without one, and then wherever the revision moves that; a row
    is kept only where the result differs from the original. An original
    that names no rule any more is a rule deleted without its
    disposition, and stops the run: nothing else knows what it became. A
    row the table cannot read is kept as written.
    """
    read = RenameTable.read(section)
    if not read.ranges:
        msg = f"`{read.heading}` states no ranges, so its unlisted IDs are lost"
        raise ReviseError(msg)
    listed = {r.before: r.now for r in read.rows}
    rows: list[tuple[str, ...]] = []
    for rid in dict.fromkeys((*read.originals, *listed)):
        became = _became(rid, listed.get(rid), now)
        if became != rid:
            rows.append((f"`{rid}`", print_becomes(became)))
    if not section.tables:
        # None is started while it would have no row.
        table = Table(_HEADER, (Align.NONE,) * len(_HEADER), tuple(rows))
        return replace(section, lead=(*section.lead, table)) if rows else section
    old = section.tables[0]
    unread = set(read.unread)
    kept = (
        row
        for row in old.rows
        if len(row) != len(_HEADER)
        or tuple(c.replace("\\|", "|") for c in row) in unread
    )
    new = replace(old, rows=(*rows, *kept))
    return replace(section, lead=tuple(new if b is old else b for b in section.lead))


def _became(
    rid: RuleId, row: Becomes | None, now: Callable[[RuleId], Becomes | None]
) -> Becomes:
    """Return what `rid` is after the revision, by its `row` before it.

    Without a row it was unchanged. What its row says it became, when
    that is a rule, is what the revision may have moved since.
    """
    was = rid if row is None else row
    if not isinstance(was, RuleId):
        return was
    if (moved := now(was)) is not None:
        return moved
    if row is None:
        msg = (
            f"{rid} has no row, so the table says it is unchanged, and no rule "
            "carries it — record what it became first"
        )
    else:
        msg = (
            f"{rid} became {was}, which no longer exists — record what it became (a "
            "rule ID, lint `tool:name`, or removed — reason) first"
        )
    raise ReviseError(msg)


def extended(
    section: Section,
    core: Sequence[RuleId],
    now: Callable[[RuleId], Becomes | None],
) -> Section:
    """Return this revision's table, ranges and rows grown by `core`.

    A core rule merged or removed after the table was started is an
    original the table did not state: its family's range joins the
    ranges, and a row says what each became. The sentence stating the
    ranges is the one a revision writes, and is restated; a lead that
    states them otherwise stops the run rather than being rewritten.
    """
    table = RenameTable.read(section)
    extra = [rid for rid in core if rid not in table.originals]
    if not extra:
        return section
    old = section.tables[0]
    said = [b for b in section.lead if isinstance(b, Paragraph)]
    stated = " ".join(words(_RAN.format(_stated(table.originals))))
    if len(said) != 1 or stated not in (text := " ".join(said[0].words)):
        msg = (
            f"`{table.heading}` states its ranges otherwise than a revision writes "
            "them, so the core family cannot join them"
        )
        raise ReviseError(msg)
    restated = _RAN.format(_stated([*table.originals, *extra]))
    ranges = Paragraph(words(text.replace(stated, restated, 1)))
    rows = tuple(
        (f"`{rid}`", print_becomes(becomes))
        for rid in extra
        if (becomes := now(rid)) is not None and becomes != rid
    )
    grown = replace(old, rows=(*old.rows, *rows))
    lead = tuple(
        ranges if b is said[0] else grown if b is old else b for b in section.lead
    )
    return replace(section, lead=lead)


def rowed(section: Section) -> bool:
    """Return whether a rename table's section has a row, read or no."""
    return any(table.rows for table in section.tables)


def _stated(ids: Sequence[RuleId]) -> str:
    """Describe the runs of numbers each family held, as prose.

    In the order the families appear. A suffixed ID such as `-03a` is a
    run of its own, between the numbers it sits between, so the ranges
    state every ID the rows list; dense numbering always gives it a row.
    """
    held: dict[tuple[str, str], list[RuleId]] = {}
    for rid in ids:
        held.setdefault((rid.standard, rid.family), []).append(rid)
    runs: list[tuple[RuleId, RuleId]] = []
    for family in held.values():
        for rid in sorted(family):
            last = runs[-1][1] if runs else None
            if (
                last is not None
                and (last.standard, last.family) == (rid.standard, rid.family)
                and not (last.suffix or rid.suffix)
                and last.number == rid.number - 1
            ):
                runs[-1] = (runs[-1][0], rid)
            else:
                runs.append((rid, rid))
    spans = [print_range(lo, hi) for lo, hi in runs]
    if len(spans) > 1:
        return ", ".join(spans[:-1]) + f" and {spans[-1]}"
    return "".join(spans)
