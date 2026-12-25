"""Every standard has the same shape.

Four standards that share a shape only because each copies the last
drift apart: a fifth section numbered and titled differently, a §7
missing, a review protocol in three of four, two conventions for naming
a chapter, family codes of three letters in one and four in the next for
the same concept. A reader who knows one standard should find their way
around any other by position alone, so the shape is checked.

What is checked is position and naming — the H1, the H2s and their
order, chapter names and family codes, the review protocol's sections
and severity model, and the agreement between §5 and the protocol's
review order. The words of the shared passages belong to `shared-text`.
"""

import re
lazy from collections.abc import Iterable, Iterator, Sequence
lazy from typing import Final

from agent_skill import passages, vocabulary
from agent_skill.checks.record import check, per_skill
from agent_skill.doc import (
    Fence,
    Heading,
    ListBlock,
    Paragraph,
    Table,
    printed,
    text_of,
)
from agent_skill.doc.chapter import (
    CONTENTS,
    DECIDED,
    PROJECTED,
    RENAMED,
    SCOPE,
    SECTION_LEVEL,
    STATUSES,
    Demoted,
    Removed,
    history,
    is_scope,
    migration_header,
    migrations,
)
from agent_skill.doc.normal import generated, listed, projection, stated
from agent_skill.ids import RuleId, Version, cited, leading
from agent_skill.layout import REFERENCES, SKILL_MD
from agent_skill.model import RENAMES_MD
from agent_skill.report import Branch, Finding, Level
from agent_skill.sections import (
    CHAPTER_FILE,
    numbered,
    reality_rendered,
    reality_titles,
    rules_mapped,
    subsections,
    target,
)
lazy from agent_skill.doc import Block, Doc
lazy from agent_skill.doc.chapter import Migration, RenameTable, Section
lazy from agent_skill.model import Chapter, Skill

#: The reference map's columns, in order.
MAP_HEADER: Final = ("File", "Rule IDs", "Covers")

#: The file every rename table lives in, as a location names it.
RENAMES: Final = f"{REFERENCES}/{RENAMES_MD}"

#: The chapter a reader holding an old ID opens, which names `RENAMES`.
MIGRATION: Final = f"{vocabulary.MIGRATION}.md"

#: The review protocol's title.
PROTOCOL: Final = "Review protocol"

# The branches a finding of this check comes from.
TITLE: Final = Branch("skeleton", "title", Level.FAIL)
SECTION: Final = Branch("skeleton", "section", Level.FAIL)
EXTRA_SECTION: Final = Branch("skeleton", "extra_section", Level.FAIL)
MAP_COLUMNS: Final = Branch("skeleton", "map_columns", Level.FAIL)
REVIEW_ORDER: Final = Branch("skeleton", "review_order", Level.FAIL)
CHAPTER_NAME: Final = Branch("skeleton", "chapter_name", Level.FAIL)
UNREAD: Final = Branch("skeleton", "unread", Level.FAIL)
FAMILY: Final = Branch("skeleton", "family", Level.FAIL)
REQUIRED_CHAPTER: Final = Branch("skeleton", "required_chapter", Level.FAIL)
REVIEW_TITLE: Final = Branch("skeleton", "review_title", Level.FAIL)
REVIEW_SECTIONS: Final = Branch("skeleton", "review_sections", Level.FAIL)
SEVERITY: Final = Branch("skeleton", "severity", Level.FAIL)
RENAME_SELF: Final = Branch("skeleton", "rename_self", Level.FAIL)
RENAME_TARGET: Final = Branch("skeleton", "rename_target", Level.FAIL)
RENAME_LINT: Final = Branch("skeleton", "rename_lint", Level.FAIL)
RENAME_REASON: Final = Branch("skeleton", "rename_reason", Level.FAIL)
RENAME_SHAPE: Final = Branch("skeleton", "rename_shape", Level.FAIL)
NO_RANGES: Final = Branch("skeleton", "no_ranges", Level.FAIL)
UNCHANGED_GONE: Final = Branch("skeleton", "unchanged_gone", Level.FAIL)
RENAME_ELSEWHERE: Final = Branch("skeleton", "rename_elsewhere", Level.FAIL)
RENAMES_NAMED: Final = Branch("skeleton", "renames_named", Level.FAIL)
RENAMES_ON_PATH: Final = Branch("skeleton", "renames_on_path", Level.FAIL)

# The branches of the normal form (`_normal_form`).
TITLE_CODE: Final = Branch("skeleton", "title_code", Level.FAIL)
NO_SCOPE: Final = Branch("skeleton", "no_scope", Level.FAIL)
DECIDED_LAST: Final = Branch("skeleton", "decided_last", Level.FAIL)
CHAPTER_NAMED: Final = Branch("skeleton", "chapter_named", Level.FAIL)
REALITY_SECTIONS: Final = Branch("skeleton", "reality_sections", Level.FAIL)
REALITY_OWNER: Final = Branch("skeleton", "reality_owner", Level.FAIL)
CORE_RULE: Final = Branch("skeleton", "core_rule", Level.FAIL)
CORE_DRIFT: Final = Branch("skeleton", "core_drift", Level.FAIL)
MIGRATION_TABLE: Final = Branch("skeleton", "migration_table", Level.FAIL)
MIGRATION_ROW: Final = Branch("skeleton", "migration_row", Level.FAIL)
MIGRATION_TWICE: Final = Branch("skeleton", "migration_twice", Level.FAIL)
MIGRATION_COMMAND: Final = Branch("skeleton", "migration_command", Level.FAIL)
CHANGED_DRIFT: Final = Branch("skeleton", "changed_drift", Level.FAIL)
GONE_DRIFT: Final = Branch("skeleton", "gone_drift", Level.FAIL)
SKILL_MD_LINES: Final = Branch("skeleton", "skill_md_lines", Level.FAIL)

#: `SKILL.md` is under this many lines: it is loaded whole, every time
#: the standard is, and a chapter is loaded only when it is needed.
SKILL_MD_BOUND: Final = 500


@check("skeleton", "every standard has the same shape")
@per_skill
def skeleton(skill: Skill) -> Iterator[Finding]:
    """Find each departure from the shared shape."""
    yield from _skill_md(skill)
    yield from _chapters(skill)
    yield from _review(skill)
    yield from _home(skill)
    yield from _renames(skill)
    yield from _unchanged(skill)
    yield from _normal_form(skill)


def _history(skill: Skill) -> tuple[RenameTable, ...]:
    """Return the rename tables `renames.md` holds, if there are any.

    A table anywhere else is read by nothing but `_home`, which says
    where it belongs: `revise` carries only these through a revision.
    """
    found = (c.typed.renames for c in skill.chapters if c.path == skill.renames_md)
    return next(found, ())


def _home(skill: Skill) -> Iterator[Finding]:
    """Check each rename table is in `renames.md`, named once, unlinked.

    The rename history is most of what a migration chapter would hold,
    and would load on every lookup of an old spelling. So it lives
    apart: the migration chapter names it once, for a reader holding an
    old ID, and `SKILL.md` never, so nothing on the reading path loads
    it.
    """
    for c in skill.chapters:
        if c.path != skill.renames_md and c.typed.renames:
            yield Finding(
                f"`{c.name}` holds a rename table; every one lives in `{RENAMES}`",
                c.where(),
                RENAME_ELSEWHERE,
            )
    if any(RENAMED.fullmatch(s.title) for s in skill.typed.sections):
        yield Finding(
            f"`{SKILL_MD}` holds a rename table; every one lives in `{RENAMES}`",
            skill.at(SKILL_MD),
            RENAME_ELSEWHERE,
        )
    migration = skill.chapter(vocabulary.MIGRATION)
    named = migration.text.count(RENAMES_MD) if migration is not None else 1
    if skill.renames_md.is_file() and named != 1:
        yield Finding(
            f"`{MIGRATION}` names `{RENAMES_MD}` {named} times; once tells a reader "
            "holding an old ID where to look",
            skill.at(f"{REFERENCES}/{MIGRATION}"),
            RENAMES_NAMED,
        )
    if (at := skill.text.find(RENAMES_MD)) >= 0:
        yield Finding(
            f"`{SKILL_MD}` names `{RENAMES_MD}`, which nothing on the reading path "
            "loads; the migration chapter names it",
            skill.at(SKILL_MD, skill.text.count("\n", 0, at) + 1),
            RENAMES_ON_PATH,
        )


def _rows(skill: Skill) -> set[tuple[str, str]]:
    """Return the lint rows a rename may lead to: its own, its anchor's.

    A lint a delta sets as its anchor does is the anchor's row, one lint
    and one owner, so a delta rule demoted to it before is found there,
    as a reader finds it.
    """
    rows = {(row.tool, row.lint) for c in skill.chapters for row in c.typed.tools}
    if anchor := skill.profile.anchor:
        theirs = Skill(skill.root.parent / anchor, skill.profile)
        rows |= {(row.tool, row.lint) for c in theirs.chapters for row in c.typed.tools}
    return rows


def _renames(skill: Skill) -> Iterator[Finding]:
    """Check that each rename row leads where a reader can follow."""
    rows = _rows(skill)
    where = skill.at(RENAMES)
    for table in _history(skill):
        for r in table.rows:
            match r.now:
                case RuleId() as target if target == r.before:
                    yield Finding(
                        f"{r.before} is listed as becoming itself; "
                        "an unchanged ID has no row",
                        where,
                        RENAME_SELF,
                    )
                case RuleId() as target if target not in skill.ids:
                    yield Finding(
                        f"{r.before} is renamed to {target}, which no rule carries",
                        where,
                        RENAME_TARGET,
                    )
                case Demoted(tool, lint) if (tool, lint) not in rows:
                    yield Finding(
                        f"{r.before} became the lint `{tool}:{lint}`, "
                        "which no chapter lists",
                        where,
                        RENAME_LINT,
                    )
                case Removed(reason) if not reason:
                    yield Finding(
                        f"{r.before} was removed and the table gives no reason",
                        where,
                        RENAME_REASON,
                    )
                case RuleId() | Demoted() | Removed():
                    pass  # a reader can follow it
        for before, now in table.unread:
            yield Finding(
                f"{before.strip('`')} became `{now}`; a rename is a rule ID, "
                f"lint `tool:name`, or removed — reason",
                where,
                RENAME_SHAPE,
            )


def _unchanged(skill: Skill) -> Iterator[Finding]:
    """Check a table states its ranges; an unlisted ID there is a rule.

    An ID in range without a row is still a rule: the table says that ID
    is unchanged.
    """
    where = skill.at(RENAMES)
    for table in _history(skill):
        if not table.ranges:
            yield Finding(
                f"`## {table.heading}` states no ranges, "
                "so an unlisted ID reads as unchanged",
                where,
                NO_RANGES,
            )
        for rid in table.unchanged:
            if rid not in skill.ids:
                yield Finding(
                    f"{rid} has no row, so the table says it is unchanged, "
                    "and no rule carries it",
                    where,
                    UNCHANGED_GONE,
                )


def _skill_md(skill: Skill) -> Iterator[Finding]:
    """Check `SKILL.md`'s title, sections, map, and review order."""
    md = skill.typed
    where = skill.at(SKILL_MD)
    if md.title != (want := passages.title(skill)).text:
        yield Finding(
            f"the title is `{_h1(md.title)}`, expected `{_h1(want.text)}`",
            where,
            TITLE,
        )
    found = [s.title for s in md.sections]
    expected = passages.skill_sections(skill)
    for i, title in enumerate(expected):
        got = found[i] if i < len(found) else "nothing"
        if got != title:
            yield Finding(
                f"section {i + 1} of 8 should be `## {title}`, found `{got}`",
                where,
                SECTION,
            )
            break
    if len(found) > len(expected):
        yield Finding(
            f"a section after the eighth: `## {found[len(expected)]}`",
            where,
            EXTRA_SECTION,
        )

    mapping = md.section(passages.MAP)
    table = next(iter(mapping.tables), None) if mapping is not None else None
    if table is not None and table.header != MAP_HEADER:
        yield Finding(
            f"the reference map's columns are `{printed(table)[0]}`, "
            f"expected `| {' | '.join(MAP_HEADER)} |`",
            where,
            MAP_COLUMNS,
        )

    if (review := skill.chapter(vocabulary.REVIEW)) is not None:
        stages = _items(review.typed.section("Review order"))
        listed = _items(numbered(md, skill, 5))
        if stages != listed:
            yield Finding(
                f"section 5 lists {listed} and the protocol's review order is "
                f"{stages}; section 5 is that order",
                where,
                REVIEW_ORDER,
            )


def _chapters(skill: Skill) -> Iterator[Finding]:
    """Check each chapter reads as one, is named, and holds its family.

    A chapter the chapter layer refuses reads as one with no rules, so
    every other check passes over it; this is where the run fails.
    """
    stems = {c.path.stem for c in skill.chapters}
    for chapter in skill.chapters:
        if chapter.refused is not None:
            yield Finding(
                f"`{chapter.name}` does not read as a chapter: {chapter.refused}",
                chapter.where(),
                UNREAD,
            )
        stem = chapter.path.stem
        if not vocabulary.allowed(stem):
            yield Finding(
                f"`{chapter.name}` is not a chapter name in the shared vocabulary",
                chapter.where(),
                CHAPTER_NAME,
            )
            continue
        code = vocabulary.code_for(stem)
        for rule in chapter.typed.rules:
            if rule.id.family != code:
                yield Finding(
                    f"{rule.id} lives in `{chapter.name}`, whose family is `{code}`",
                    chapter.where(rule.line),
                    FAMILY,
                )
    for stem in vocabulary.REQUIRED:
        if stem not in stems:
            yield Finding(
                f"every standard ships `references/{stem}.md`",
                skill.at(),
                REQUIRED_CHAPTER,
            )


def _review(skill: Skill) -> Iterator[Finding]:
    """Check the review protocol's title, sections, severity model."""
    if (review := skill.chapter(vocabulary.REVIEW)) is None:
        return
    protocol = review.typed
    where = skill.at(passages.REVIEW)
    if protocol.title != PROTOCOL:
        yield Finding(
            f"the review protocol's title is `{_h1(protocol.title)}`, "
            f"expected `{_h1(PROTOCOL)}`",
            where,
            REVIEW_TITLE,
        )
    contents = (CONTENTS,) if protocol.contents is not None else ()
    found = (*contents, *(s.title for s in protocol.sections))
    if found != passages.REVIEW_SECTIONS:
        expected = list(passages.REVIEW_SECTIONS)
        yield Finding(
            f"the protocol's sections are {list(found)}, expected {expected}",
            where,
            REVIEW_SECTIONS,
        )
    rows = _severity_rows(protocol.section("Severity model"))
    if rows != list(passages.SEVERITIES):
        yield Finding(
            "the severity model is "
            f"{[label for label, _ in rows]}, "
            f"expected {[label for label, _ in passages.SEVERITIES]} "
            "with the shared meanings",
            where,
            SEVERITY,
        )


def _h1(title: str) -> str:
    """Return `title` as the file's first line spells it, or ""."""
    return printed(Heading(1, title))[0] if title else ""


def _severity_rows(section: Section | None) -> list[tuple[str, str]]:
    """Return each severity a table states: bold label and meaning."""
    return [
        (m.group(1), row[1])
        for table in (section.tables if section is not None else ())
        for row in table.rows
        if len(row) > 1 and (m := re.fullmatch(r"\*\*(\w+)\*\*", row[0]))
    ]


def _items(section: Section | None) -> list[str]:
    """Return the bold titles of a section's numbered items.

    `1. **Soundness.**` -> `Soundness.`.
    """
    if section is None:
        return []
    return [
        m.group(1)
        for block in section.lead
        if isinstance(block, ListBlock) and block.start is not None
        for item in block.items
        if item.blocks and isinstance(lead := item.blocks[0], Paragraph)
        if (m := re.match(r"\*\*(.+?)\*\*", lead.text))
    ]


# ------------------------------------------------------------------
# the normal form


def _normal_form(skill: Skill) -> Iterator[Finding]:
    """Check a chapter's template, and sections 2 and 4 as projected."""
    yield from _template(skill)
    yield from _named(skill)
    yield from _reality(skill)
    yield from _core(skill)
    yield from _migration(skill)
    if (lines := len(skill.text.splitlines())) >= SKILL_MD_BOUND:
        yield Finding(
            f"`{SKILL_MD}` runs {lines} lines; it is under {SKILL_MD_BOUND}, and what "
            "does not fit is a chapter's",
            skill.at(SKILL_MD),
            SKILL_MD_LINES,
        )


def _template(skill: Skill) -> Iterator[Finding]:
    """Check each chapter opens with its concept and scope.

    A title, with no family code: the code is the file's, through the
    vocabulary. Then a `Scope:` paragraph; then the contents and the
    sections, `Decided by tools` last. The review protocol and the
    rename history own no rules and have no code, so they are not
    chapters of this template; a chapter the layer refuses is reported
    by `unread` and read no further.
    """
    for chapter in skill.chapters:
        code = vocabulary.code_for(chapter.path.stem)
        if not code or chapter.refused is not None:
            continue
        typed = chapter.typed
        if vocabulary.coded(typed.title, skill.prefix):
            yield Finding(
                f"`{chapter.name}` opens `{_h1(typed.title)}`; a title names the "
                f"chapter's concept, and `{skill.prefix}-{code}` is the file's",
                chapter.where(1),
                TITLE_CODE,
            )
        if not (typed.scope and is_scope(typed.scope[0])):
            yield Finding(
                f"`{chapter.name}` does not open with a `{SCOPE}` paragraph saying "
                "what it owns and which chapters neighbor it",
                chapter.where(),
                NO_SCOPE,
            )
        titles = [s.title for s in typed.sections]
        if DECIDED in titles and titles[-1] != DECIDED:
            yield Finding(
                f"`{chapter.name}` puts `## {titles[-1]}` after `## {DECIDED}`, "
                "which is last",
                chapter.where(),
                DECIDED_LAST,
            )


def _named(skill: Skill) -> Iterator[Finding]:
    """Check a chapter is named only in section 6 and a `Scope:` line.

    Section 6 maps each family to its file, which is the one place a
    reader needs the path; a scope says which chapters neighbor this
    one. Anywhere else a citation is a bare rule ID, and a chapter named
    in passing is a second map. A path a rule ID follows is a
    citation's, which `anatomy` reports and `fmt` drops, so it is not
    reported twice.
    """
    for path, doc in skill.docs.items():
        for block in _naming(doc, skill_md=path == skill.skill_md):
            text = text_of((block,))
            for m in CHAPTER_FILE.finditer(text):
                cites = leading(text[m.end() :].lstrip().removeprefix("`"))
                if vocabulary.code_for(m["stem"]) and cites is None:
                    line = block.line + text.count("\n", 0, m.start())
                    yield Finding(
                        f"names the chapter {m.group(0)}; outside section 6 and a "
                        f"`{SCOPE}` paragraph a rule is cited by its ID",
                        skill.at(path, line),
                        CHAPTER_NAMED,
                    )


def _naming(doc: Doc, *, skill_md: bool) -> Iterator[Block]:
    """Yield each top-level block of `doc` that may name a chapter.

    Every block but an example, the history a rename table keeps,
    `SKILL.md`'s section 6, and a chapter's `Scope:` paragraph.
    """
    section = ""
    for block, held in history(doc):
        if isinstance(block, Heading) and block.level == SECTION_LEVEL:
            section = block.text
        if held or isinstance(block, Fence):
            continue
        if (skill_md and section == passages.MAP) or (not skill_md and is_scope(block)):
            continue
        yield block


def _reality(skill: Skill) -> Iterator[Finding]:
    """Check section 2 is three subsections and indexes the chapters.

    What compiles and behaves differently, what no longer compiles, what
    the target gained, in that order. Sections 2.1 and 2.2 are the
    migration table's `changed` and `gone` rows the target made,
    rendered from it, so they hold nothing a person writes; each item of
    2.3 names the rule that owns it, so section 2 holds nothing of its
    own — every item of the section outside the two projections, under
    whichever subsection or none, so a section still to be laid out is
    read too.
    """
    section = numbered(skill.typed, skill, 2)
    if section is None:
        return  # `section` reports a missing or misnamed section 2
    where = skill.at(SKILL_MD, section.line)
    before, parts = subsections(section)
    want = reality_titles(skill)
    found = [heading.text for heading, _ in parts]
    if before or found != list(want):
        yield Finding(
            f"section 2 holds {found or 'no subsection'}"
            f"{' after text of its own' if before else ''}; it is "
            f"{list(want)}, and nothing before them",
            where,
            REALITY_SECTIONS,
        )
    rendered = reality_rendered(skill)
    projected = dict(zip(want, PROJECTED, strict=False))
    for heading, blocks in parts:
        status = projected.get(heading.text)
        if rendered is None or status is None or blocks == rendered[heading.text]:
            continue
        yield _drifted(skill, heading, blocks, rendered[heading.text], status)
    written = (
        b for heading, blocks in parts if heading.text not in projected for b in blocks
    )
    yield from _owned(skill, (*before, *written))


#: The branch each projected subsection drifts through, by its status.
_DRIFT: Final = frozendict({"changed": CHANGED_DRIFT, "gone": GONE_DRIFT})


def _drifted(
    skill: Skill,
    heading: Heading,
    held: Sequence[Block],
    rendered: Sequence[Block],
    status: str,
) -> Finding:
    """Say how and where a projected subsection is not its rendering."""
    rows = {tuple(r) for b in held if isinstance(b, Table) for r in b.rows}
    want = {tuple(r) for b in rendered if isinstance(b, Table) for r in b.rows}
    extra, missing = sorted(rows - want), sorted(want - rows)
    row = f"`{status}` migration row whose Since is the target's"
    if extra:
        said = f"lists {extra[0][0]}, which is no {row}"
    elif missing:
        said = f"leaves out {missing[0][0]}, a {row}"
    else:
        said = "differs from its rendering in its header, its order or its closing line"
    since = ", ".join(sorted(map(str, skill.profile.since)))
    return Finding(
        f"section {heading.text.split()[0]} {said}; it is the migration table's "
        f"`{status}` rows whose Since is {since or 'the target'}, rendered — "
        "`agent-skill fmt` writes it",
        skill.at(SKILL_MD, heading.line),
        _DRIFT[status],
    )


def _owned(skill: Skill, blocks: Sequence[Block]) -> Iterator[Finding]:
    """Check each subsection item names one of this standard's rules.

    An item is a paragraph, a list item or a table row, and its owner is
    any rule of this standard it cites. A row of a migration table is
    owned by the rule in its Rule column, so an item naming that rule
    names the row's owner. Anything else — an example, a quote — is
    content a chapter owns, and is reported as an item naming none.
    """
    for block in blocks:
        if not isinstance(block, (Paragraph, ListBlock, Table)):
            yield Finding(
                f"section 2 holds a {type(block).__name__.lower()}, which names no "
                "rule; section 2 indexes the chapters and holds nothing of its own",
                skill.at(SKILL_MD, block.line),
                REALITY_OWNER,
            )
            continue
        for line, item in _stated(block):
            if not any(cited(item, skill.prefix)):
                said = " ".join(item.split())
                yield Finding(
                    f"section 2 says {said[:60]!r} and names no rule that owns it; "
                    "section 2 indexes the chapters and holds nothing of its own",
                    skill.at(SKILL_MD, line),
                    REALITY_OWNER,
                )


def _stated(block: Paragraph | ListBlock | Table) -> Iterator[tuple[int, str]]:
    """Yield each item `block` states, as text, and its line."""
    match block:
        case Paragraph(line=line):
            yield line, block.text
        case ListBlock(items=items):
            for item in items:
                yield item.line, text_of(item.blocks)
        case Table(rows=rows, line=line):
            for k, row in enumerate(rows):
                yield line + 2 + k, " | ".join(row)


def _core(skill: Skill) -> Iterator[Finding]:
    """Check section 4 is a projection of the chapters.

    It lists chapter rules by ID, grouped by chapter in section 6's
    order, each line's tier and title its chapter rule's, so the two
    cannot drift and a line's tier is its rule's by construction. A rule
    of its own — the `CORE` family — is a second statement of a chapter
    rule, and `revise` maps it to that rule. While section 4 states one,
    it is not a list to project, so only the rule is reported.
    """
    section = numbered(skill.typed, skill, 4)
    if section is None:
        return  # `section` reports a missing or misnamed section 4
    where = skill.at(SKILL_MD, section.line)
    for rule in skill.core:
        yield Finding(
            f"{rule.id} is a rule of section 4's own; section 4 lists chapter rules "
            "by ID, and `revise` maps this one to the chapter rule it abbreviated",
            skill.at(SKILL_MD, rule.line),
            CORE_RULE,
        )
    if skill.core:
        return
    held = section.blocks()[1:]
    ids = listed(held)
    chapters = rules_mapped(skill)
    if held == projection(ids or (), chapters):
        return
    known = {e.id for _, entries in chapters for e in entries}
    unknown = [str(rid) for rid in sorted(set(ids or ()) - known)]
    if ids is None:
        said = "is not one list of chapter rules"
    elif unknown:
        said = f"lists {', '.join(unknown)}, which no chapter section 6 maps holds"
    else:
        said = "differs from its chapters' tiers, titles or order"
    yield Finding(
        f"section 4 {said}; it is the projection of the chapter rules it lists — "
        "`agent-skill fmt` renders it",
        where,
        CORE_DRIFT,
    )


def _migration(skill: Skill) -> Iterator[Finding]:
    """Check the migration chapter maps each old spelling to one row.

    One table, `| Old | <target> | Status | Since | Rule |`, keyed
    uniquely by its old spelling, each row giving one of four statuses,
    the release from which it holds and the rule that owns it; and after
    it the command a reader runs, which `fmt` generates from the `gone`
    and `alias` rows. Any other table mapping old spellings is a second
    map, and fails with it.
    """
    chapter = skill.chapter(vocabulary.MIGRATION)
    if chapter is None:
        return  # `required_chapter` reports it
    header = migration_header(target(skill))
    tables = [b for b in chapter.doc.blocks if isinstance(b, Table)]
    mine = [t for t in tables if t.header == header]
    others = [
        t for t in tables if t.header != header and {"Old", "Status"} & set(t.header)
    ]
    if len(mine) != 1 or others:
        said = f"{len(mine)} tables" if len(mine) != 1 else "one table"
        also = (
            f", and {len(others)} other table(s) mapping old spellings"
            if others
            else ""
        )
        held = (*others, *mine)
        yield Finding(
            f"`{chapter.name}` holds {said} headed `| {' | '.join(header)} |`{also}; "
            "it holds exactly one, and it is the only map of old spellings",
            chapter.where(held[0].line if held else None),
            MIGRATION_TABLE,
        )
    if len(mine) != 1:
        return
    rows = migrations(mine[0])
    yield from _rows_read(skill, chapter, rows)
    spelled: dict[str, Migration] = {}
    for row in rows:
        if row.spelling is None:
            continue
        if (first := spelled.setdefault(row.spelling, row)) is not row:
            yield Finding(
                f"`{row.spelling}` is the old spelling of two rows, lines {first.line} "
                f"and {row.line}; a migration table is keyed by it",
                chapter.where(row.line),
                MIGRATION_TWICE,
            )
    found = generated(chapter.doc, header)
    at = next(i for i, b in enumerate(chapter.doc.blocks) if b is mine[0])
    if found is not None and stated(chapter.doc, at) != found[1]:
        yield Finding(
            "the command after the migration table is not the one its `gone` and "
            "`alias` rows generate — `agent-skill fmt` writes it",
            chapter.where(mine[0].line),
            MIGRATION_COMMAND,
        )


def _rows_read(
    skill: Skill, chapter: Chapter, rows: Iterable[Migration]
) -> Iterator[Finding]:
    """Yield each row whose spelling, status, since or rule is bad."""
    for row in rows:
        if (wrong := _row_wrong(skill, row)) is not None:
            yield Finding(
                f"a migration row's {wrong}", chapter.where(row.line), MIGRATION_ROW
            )


def _row_wrong(skill: Skill, row: Migration) -> str | None:
    """Return the first thing wrong with `row`, or None."""
    if row.spelling is None:
        return f"old spelling `{row.old}` is not one code span"
    if row.status not in STATUSES:
        return f"status `{row.status}` is not one of {', '.join(STATUSES)}"
    if (wrong := _since_wrong(skill, row)) is not None:
        return f"Since `{row.since}` is {wrong}"
    if row.owner is None or row.owner.standard != skill.prefix:
        return f"rule `{row.rule}` is not one rule ID of this standard"
    return None


def _since_wrong(skill: Skill, row: Migration) -> str | None:
    """Return what `row`'s Since is instead of one, or None.

    One form per standard: a release as its series, `3.15`, or, in a
    standard whose profile names an edition, an edition, `2024`. A
    change the target has not reached is no row of its table.
    """
    landed = row.landed
    edition = skill.profile.edition
    if landed is None or (landed.edition and edition is None):
        return "no release" if edition is None else "no release or edition"
    if landed != landed.series:
        return f"not a release's series, `{landed.series}`"
    reached = edition if landed.edition else Version.try_parse(skill.profile.target)
    if reached is not None and landed > reached:
        return f"after the target's, `{reached}`"
    return None
