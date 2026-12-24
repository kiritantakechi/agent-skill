"""`SKILL.md` as a revision leaves it: sections 4 and 6, and counts."""

import re
from dataclasses import replace
lazy from collections.abc import Collection, Mapping
lazy from pathlib import Path

from agent_skill import shared, vocabulary
from agent_skill.doc import Doc, ListBlock
from agent_skill.doc import chapter as layer
from agent_skill.doc.chapter import Entry, SkillMd, core_rule
from agent_skill.doc.normal import listed, projection
from agent_skill.ids import FAMILY, RuleId
from agent_skill.model import REFERENCES
from agent_skill.revise.rewrite import each_text
from agent_skill.sections import entries, numbered, stems_mapped
lazy from agent_skill.doc import Block, Item
lazy from agent_skill.doc.normal import Mapped
lazy from agent_skill.model import Chapter, Skill
lazy from agent_skill.revise.plan import Becomes
lazy from agent_skill.revise.standard import Standard

# ------------------------------------------------------------------
# section 4


def core_edited(
    skill: Skill, core: Mapping[RuleId, Becomes], home: Mapping[RuleId, Chapter]
) -> Doc:
    """Return `SKILL.md`, each core rule `core` names made a line.

    A core rule merged into the chapter rule it abbreviated becomes that
    rule's line, `ID [T] title`, as section 4 lists a chapter rule once
    it states none of its own; a removed one goes. Written with the
    rule's ID before the revision, which the rewrite then respells with
    every other citation.
    """
    lines: dict[RuleId, Item | None] = {}
    for rid, becomes in core.items():
        if isinstance(becomes, RuleId):
            rule = next(r for r in home[becomes].typed.rules if r.id == becomes)
            lines[rid] = Entry(rule.id, rule.tier, rule.title).item()
        else:
            lines[rid] = None
    md = skill.typed
    section = numbered(md, skill, 4)
    assert section is not None  # noqa: S101 — a core rule is read from it
    edited = (_core_lines(b, lines) for b in section.lead)
    lead = tuple(b for b in edited if b is not None)
    return md.replacing(section, replace(section, lead=lead)).doc()


def _core_lines(block: Block, lines: Mapping[RuleId, Item | None]) -> Block | None:
    """Return `block` with each core rule `lines` names as its line.

    None when that leaves a list with no item.
    """
    if not isinstance(block, ListBlock):
        return block
    items: list[Item] = []
    for item in block.items:
        rule = core_rule(item)
        if rule is None or rule.id not in lines:
            items.append(item)
        elif (line := lines[rule.id]) is not None:
            items.append(line)
    if not items:
        return None
    return replace(block, items=tuple(items))


def reprojected(std: Standard, writes: Mapping[Path, str]) -> str | None:
    """Return `SKILL.md`, section 4 rendered from the chapters as is.

    As `fmt` renders it: the rules section 4 lists, grouped by chapter
    in section 6's order, each line its rule's. None when section 4 is
    no list to render, which `skeleton` reports, or renders as it
    stands.
    """
    path = std.skill.skill_md
    md = SkillMd.read(Doc.parse(writes.get(path) or path.read_text()))
    section = numbered(md, std.skill, 4)
    ids = listed(section.blocks()[1:]) if section is not None else None
    if section is None or ids is None:
        return None
    was = {new: old for old, new in std.moves.items()}
    chapters: list[Mapped] = []
    for stem in stems_mapped(md):
        chapter = std.skill.root / REFERENCES / f"{stem}.md"
        if chapter in std.deleted:
            continue
        on_disk = was.get(chapter, chapter)
        text = writes.get(chapter) or (on_disk.read_text() if on_disk.is_file() else "")
        chapters.append(entries(layer.Chapter.read(Doc.parse(text))))
    rendered = replace(section, lead=projection(ids, chapters), rules=())
    text = str(md.replacing(section, rendered).doc())
    return text if text != (writes.get(path) or path.read_text()) else None


# ------------------------------------------------------------------
# section 6 and the counts


#: What a chapter a move creates says it covers in section 6, until its
#: author says otherwise.
UNCOVERED = "TODO"


def remapped(
    skill: Skill,
    md: Doc,
    created: Mapping[Path, layer.Chapter],
    deleted: Collection[Path],
) -> Doc:
    """Return `SKILL.md`, section 6 naming the chapters the plan leaves.

    A created chapter's row goes before the migration chapter's, which
    the reference map keeps last of the chapters of rules; a deleted
    chapter's row goes. Each row names its family and its count of
    rules, which the rewrite then restates with every other count.
    """
    typed = SkillMd.read(md)
    section = typed.section(shared.MAP)
    if section is None or not section.tables:
        return md  # `skeleton` reports a missing map
    table = section.tables[0]
    gone = {_file(path.name) for path in deleted}
    rows = [row for row in table.rows if not row or row[0] not in gone]
    last = _file(f"{vocabulary.MIGRATION}.md")
    at = next((i for i, row in enumerate(rows) if row and row[0] == last), len(rows))
    rows[at:at] = (
        (
            _file(path.name),
            f"`{skill.prefix}-{vocabulary.code_for(path.stem)}` ({len(chapter.rules)})",
            UNCOVERED,
        )
        for path, chapter in created.items()
    )
    new = replace(table, rows=tuple(rows))
    lead = tuple(new if b is table else b for b in section.lead)
    return typed.replacing(section, replace(section, lead=lead)).doc()


def _file(name: str) -> str:
    """Return a chapter's file as a row of section 6 names it."""
    return f"`{REFERENCES}/{name}`"


def counted(doc: Doc, std: Standard) -> Doc:
    """Return `SKILL.md`, each family's count that of its rules after.

    Section 6 states one per family. A count is the one thing a revision
    always changes and a person always forgets.
    """
    counts: dict[str, int] = {}
    for c in std.skill.chapters:
        code = vocabulary.code_for(std.stems.get(c.path.stem, c.path.stem))
        if code:
            counts[code] = len(std.edited.get(c.path, c.typed).rules)
    prefix = std.skill.prefix
    stated = re.compile(rf"`{re.escape(prefix)}-({FAMILY})` \(\d+\)")

    def restated(m: re.Match[str]) -> str:
        family = m[1]
        return f"`{prefix}-{family}` ({counts[family]})" if family in counts else m[0]

    blocks = (each_text(b, lambda text: stated.sub(restated, text)) for b in doc.blocks)
    return Doc(doc.frontmatter, tuple(blocks))
