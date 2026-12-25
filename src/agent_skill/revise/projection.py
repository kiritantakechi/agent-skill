"""What `SKILL.md` projects from its chapters, stated again after them.

Section 4 lists the chapters' rules and section 6 counts them, so both
follow from the chapters a revision leaves.
"""

from dataclasses import replace
lazy from collections.abc import Mapping
lazy from pathlib import Path

from agent_skill import vocabulary
from agent_skill.doc import Doc
from agent_skill.doc import chapter as layer
from agent_skill.doc.chapter import SkillMd
from agent_skill.doc.normal import listed, projection
from agent_skill.layout import REFERENCES
from agent_skill.sections import entries, numbered, stems_mapped, with_counts
lazy from agent_skill.doc.normal import Mapped
lazy from agent_skill.revise.standard import Standard


def reprojected(std: Standard, writes: Mapping[Path, str]) -> str | None:
    """Return `SKILL.md`, section 4 rendered from the revised chapters.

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


def counted(doc: Doc, std: Standard) -> Doc:
    """Return `SKILL.md`, its counts of the rules there are after."""
    counts = {
        code: len(std.edited.get(c.path, c.typed).rules)
        for c in std.skill.chapters
        if (code := vocabulary.code_for(std.stems.get(c.path.stem, c.path.stem)))
    }
    return with_counts(doc, std.skill.prefix, counts)
