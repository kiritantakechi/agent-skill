"""A chapter as a plan leaves it: rules taken out, put in, demoted.

An edit is of sections alone. The contents list follows from them
(`Chapter.indexed`), so it is rendered once, when the plan is applied.
"""

from dataclasses import replace
lazy from collections.abc import Collection, Mapping, Sequence
lazy from pathlib import Path
lazy from typing import Final

from agent_skill import vocabulary
from agent_skill.doc import Align, Paragraph, Table, words
from agent_skill.doc.chapter import DECIDED, Chapter, Section
from agent_skill.ids import RuleId
from agent_skill.layout import REFERENCES
from agent_skill.revise.plan import ReviseError
lazy from agent_skill.doc.chapter import LintRow, Rule
lazy from agent_skill.model import Chapter as File
lazy from agent_skill.model import Skill
lazy from agent_skill.revise.plan import Moved
lazy from agent_skill.toolchains import TOOLCHAINS

# ------------------------------------------------------------------
# rules taken out


def without(chapter: Chapter, gone: Collection[RuleId]) -> Chapter:
    """Return `chapter` without the rules in `gone`.

    A section left with nothing in it goes too. One that says something
    besides its rules stays.
    """
    kept = (
        (s, tuple(rule for rule in s.rules if rule.id not in gone))
        for s in chapter.sections
    )
    sections = tuple(
        replace(s, rules=rules) for s, rules in kept if rules or s.lead or not s.rules
    )
    return replace(chapter, sections=sections)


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


def with_rows(chapter: Chapter, rows: Sequence[LintRow]) -> Chapter:
    """Return `chapter` with `rows` in its `Decided by tools` table.

    The table is started if there is none — in a section of its own at
    the chapter's end, or under a `Decided by tools` heading that has no
    table yet, after what it says or the lead when it says nothing.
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
        opened = Section(DECIDED, (lead, fresh), ())
        return replace(chapter, sections=(*chapter.sections, opened))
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
                None,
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
    before `Decided by tools`, which a chapter states last.
    """
    if isinstance(after, RuleId):
        return _following(chapter, rule, after)
    if (section := chapter.section(after)) is not None:
        opened = replace(section, rules=(rule, *section.rules))
        return chapter.replacing(section, opened)
    held = chapter.sections
    last = len(held) - (bool(held) and held[-1].title == DECIDED)
    new = Section(after, (), (rule,))
    return replace(chapter, sections=(*held[:last], new, *held[last:]))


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
