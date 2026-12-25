"""A chapter as a plan leaves it: rules taken out, put in, demoted.

Each edit keeps the chapter's contents list in step with its sections.
"""

from dataclasses import replace
lazy from collections.abc import Collection, Mapping, Sequence
lazy from pathlib import Path
lazy from typing import Final

from agent_skill import vocabulary
from agent_skill.doc import Align, Paragraph, Table, words
from agent_skill.doc.chapter import (
    DECIDED,
    Chapter,
    Contents,
    Entry,
    Group,
    Section,
)
from agent_skill.ids import RuleId
from agent_skill.layout import REFERENCES
from agent_skill.revise.plan import ReviseError
lazy from agent_skill.doc.chapter import LintRow, Rule
lazy from agent_skill.model import Chapter as File
lazy from agent_skill.model import Skill
lazy from agent_skill.revise.plan import Moved
lazy from agent_skill.toolchains import TOOLCHAINS

#: What a contents list holds, at one depth.
type Items = tuple[Group | Entry, ...]


# ------------------------------------------------------------------
# rules taken out


def without(chapter: Chapter, gone: Collection[RuleId]) -> Chapter:
    """Return `chapter` without the rules in `gone` and their entries.

    A section left with nothing in it goes too, with its label in the
    contents. A section that says something besides its rules stays.
    """
    if not gone:
        return chapter
    sections: list[Section] = []
    emptied: set[str] = set()
    for s in chapter.sections:
        rules = tuple(r for r in s.rules if r.id not in gone)
        if s.rules and not rules and not s.lead:
            emptied.add(s.title)
            continue
        sections.append(replace(s, rules=rules))
    contents = chapter.contents
    if contents is not None:
        items = _pruned(contents.items, gone, emptied)
        contents = replace(contents, items=items)
    return replace(chapter, contents=contents, sections=tuple(sections))


def _pruned(
    items: Items,
    gone: Collection[RuleId],
    emptied: Collection[str],
) -> Items:
    """Prune `gone`'s entries and emptied labels from `items`."""
    out: list[Group | Entry] = []
    for item in items:
        if isinstance(item, Entry):
            if item.id not in gone:
                out.append(item)
            continue
        children = _pruned(item.children, gone, emptied)
        if item.children and not children and item.label.strip("*") in emptied:
            continue
        out.append(replace(item, children=children))
    return tuple(out)


# ------------------------------------------------------------------
# rules a tool decides


#: The lead of a `Decided by tools` table a revision starts.
LEAD: Final = (
    "A tool settles these on its own; the shipped configuration enables each "
    "at the level shown."
)

#: The lead of a table whose rows a compiler decides. A compiler ships
#: no configuration, so nothing about its rows is "enabled".
COMPILER_LEAD: Final = (
    "The compiler rejects each of these on its own; no setting turns one off."
)

#: A `Decided by tools` table's columns.
_HEADER: Final = ("Tool", "Lint", "Level", "Forbids")


def compilers() -> frozenset[str]:
    """Return the tools whose rows are errors the compiler reports."""
    return frozenset(t for tc in TOOLCHAINS for t in tc.compilers)


def with_rows(chapter: Chapter, rows: Sequence[LintRow], name: str) -> Chapter:
    """Return `chapter` with `rows` in its `Decided by tools` table.

    The table is started if there is none — in a section of its own at
    the chapter's end, named last in its contents, or under a `Decided
    by tools` heading that has no table yet, after what it says or the
    lead when it says nothing.
    """
    if not rows:
        return chapter
    cells = tuple(
        tuple(
            c.replace("|", "\\|") for c in (r.tool, f"`{r.lint}`", r.level, r.forbids)
        )
        for r in rows
    )
    lead = Paragraph(words(COMPILER_LEAD if rows[0].tool in compilers() else LEAD))
    fresh = Table(_HEADER, (Align.NONE,) * len(_HEADER), cells)
    section = chapter.section(DECIDED)
    if section is None:
        if chapter.contents is None:
            msg = f"`{name}` has no contents list to name its new table in"
            raise ReviseError(msg)
        items = (*chapter.contents.items, Group(DECIDED, ()))
        return replace(
            chapter,
            contents=replace(chapter.contents, items=items),
            sections=(*chapter.sections, Section(DECIDED, (lead, fresh), ())),
        )
    if not section.tables:
        said = any(isinstance(b, Paragraph) for b in section.lead)
        body = (*section.lead, *(() if said else (lead,)), fresh)
    else:
        table = section.tables[0]
        grown = replace(table, rows=(*table.rows, *cells))
        body = tuple(grown if b is table else b for b in section.lead)
    return chapter.replacing(section, replace(section, lead=body))


# ------------------------------------------------------------------
# rules put in


#: What a chapter a move creates opens with, where its scope belongs:
#: a paragraph that is no `Scope:`, so `skeleton` fails the chapter
#: until its author has written what it owns.
UNSCOPED: Final = (
    "TODO: write this chapter's `Scope:` paragraph — what it owns, and which chapters "
    "neighbor it — in place of this one."
)


def placed(
    skill: Skill,
    moving: Mapping[RuleId, Moved],
    home: Mapping[RuleId, File],
    edited: dict[Path, Chapter],
) -> dict[Path, Chapter]:
    """Put each moved rule in its place, in plan order: new chapters.

    `edited` already holds each source chapter without the rules that
    leave it, and gains each target chapter with them. A target the
    standard does not ship is created in the chapter template: its title
    the vocabulary word, its scope `UNSCOPED`. Returned are the chapters
    created, by the path each will have.
    """
    created: dict[Path, Chapter] = {}
    shipped = {c.path.stem: c for c in skill.chapters}
    #: the rule last placed at each anchor: moves naming one anchor go
    #: in plan order, each after the one before it
    last: dict[tuple[str, RuleId | str], RuleId] = {}
    for rid, moved in moving.items():
        source = home.get(rid)
        if source is None:
            msg = f"{skill.name} has no chapter rule {rid}; only a chapter rule moves"
            raise ReviseError(msg)
        if not vocabulary.code_for(moved.chapter):
            msg = f"{rid}: `{moved.chapter}` is no chapter the vocabulary gives a code"
            raise ReviseError(msg)
        if moved.chapter == source.path.stem:
            msg = f"{rid} is in `{source.name}` already"
            raise ReviseError(msg)
        rule = next(r for r in source.typed.rules if r.id == rid)
        if (target := shipped.get(moved.chapter)) is not None:
            path = target.path
            into = edited.get(path, target.typed)
        else:
            path = skill.root / REFERENCES / f"{moved.chapter}.md"
            into = created.get(path) or Chapter(
                moved.chapter.capitalize(),
                (Paragraph(words(UNSCOPED)),),
                Contents(()),
                (),
            )
        anchor = (moved.chapter, moved.after)
        placed = _inserted(into, rule, last.get(anchor, moved.after))
        last[anchor] = rid
        (created if target is None else edited)[path] = placed
    return created


def _inserted(chapter: Chapter, rule: Rule, after: RuleId | str) -> Chapter:
    """Return `chapter` with `rule` after `after`, or opening a section.

    A section title the chapter has no section for opens a new one,
    before `Decided by tools`, which a chapter states last. The rule's
    contents line goes where the rule does: after the line of the rule
    it follows, or first under the section's label, or before the line
    of the section's first rule when the contents has no labels.
    """
    entry = Entry(rule.id, rule.tier, rule.title)
    if chapter.contents is None:
        msg = f"{rule.id}: the target chapter has no contents to list it in"
        raise ReviseError(msg)
    items = chapter.contents.items
    if isinstance(after, RuleId):
        placed = _following(chapter, rule, after)
        items = _listed_after(items, after, entry)
    elif (section := chapter.section(after)) is not None:
        first = section.rules[0].id if section.rules else None
        opened = replace(section, rules=(rule, *section.rules))
        placed = chapter.replacing(section, opened)
        items = _opened(items, after, first, entry)
    else:
        held = chapter.sections
        last = len(held) - (bool(held) and held[-1].title == DECIDED)
        new = Section(after, (), (rule,))
        placed = replace(chapter, sections=(*held[:last], new, *held[last:]))
        items = _labeled(items, Group(f"**{after}**", (entry,)))
    return replace(placed, contents=replace(chapter.contents, items=items))


def _following(chapter: Chapter, rule: Rule, after: RuleId) -> Chapter:
    """Return `chapter` with `rule` next after the rule `after`."""
    for section in chapter.sections:
        ids = [r.id for r in section.rules]
        if after in ids and after != rule.id:
            k = ids.index(after) + 1
            rules = (*section.rules[:k], rule, *section.rules[k:])
            return chapter.replacing(section, replace(section, rules=rules))
    msg = f"{rule.id}: {after} is no other rule of the chapter it moves to"
    raise ReviseError(msg)


def _listed_after(items: Items, after: RuleId, entry: Entry) -> Items:
    """List `items`, `entry` after `after`'s line, where it is."""
    out, found = _after(items, after, entry)
    if not found:
        msg = f"{entry.id}: the contents list no line for {after} to follow"
        raise ReviseError(msg)
    return out


def _after(items: Items, after: RuleId, entry: Entry) -> tuple[Items, bool]:
    """List `items`, `entry` after `after`'s line; say if it was."""
    out: list[Group | Entry] = []
    found = False
    for item in items:
        if isinstance(item, Entry):
            out.append(item)
            if item.id == after:
                out.append(entry)
                found = True
        else:
            children, inner = _after(item.children, after, entry)
            found |= inner
            out.append(replace(item, children=children))
    return tuple(out), found


def _labeled(items: Items, group: Group) -> Items:
    """List `items`, a new section's `group` before the tools'."""
    last = len(items) - (
        bool(items) and isinstance(items[-1], Group) and items[-1].label == DECIDED
    )
    return (*items[:last], group, *items[last:])


def _opened(
    items: Items,
    title: str,
    first: RuleId | None,
    entry: Entry,
) -> Items:
    """List contents `items`, `entry` first among section `title`'s."""
    out: list[Group | Entry] = []
    placed = False
    for item in items:
        if isinstance(item, Group) and item.label.strip("*") == title:
            out.append(replace(item, children=(entry, *item.children)))
            placed = True
        elif isinstance(item, Entry) and item.id == first and not placed:
            out += [entry, item]
            placed = True
        else:
            out.append(item)
    if not placed:
        msg = f"{entry.id}: the contents list nothing for `## {title}` to open"
        raise ReviseError(msg)
    return tuple(out)
