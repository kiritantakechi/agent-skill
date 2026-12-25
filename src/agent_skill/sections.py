"""The sections of `SKILL.md` that index the chapters, and from what.

Each is a rendering. Section 4 lists chapter rules under the chapters
section 6 maps, section 6 counts each family's rules, and sections 2.1
and 2.2 are rows of the migration chapter's table. `fmt` writes them, a
check fails where one is not its rendering, and `revise` renders
sections 4 and 6 again as rules move, so what they are rendered from is
read here, once.
"""

import re
lazy from collections.abc import Iterator, Mapping
lazy from typing import Final

from agent_skill import passages, vocabulary
from agent_skill.doc import Doc, Heading, Table, each_text
from agent_skill.doc.chapter import (
    PROJECTED,
    SUBSECTION_LEVEL,
    migration_header,
    migrations,
    reality_header,
)
from agent_skill.doc.normal import reality
from agent_skill.ids import FAMILY
from agent_skill.text import group
lazy from agent_skill.doc import Block
lazy from agent_skill.doc import chapter as layer
lazy from agent_skill.doc.chapter import Migration, Section, SkillMd
lazy from agent_skill.doc.normal import Mapped
lazy from agent_skill.ids import Location
lazy from agent_skill.model import Chapter, Skill

#: A chapter named by its file: `` `references/errors.md` ``, or
#: `` `errors.md` ``. Which stems are chapters is the vocabulary's.
CHAPTER_FILE: Final = re.compile(r"`(?:references/)?(?P<stem>[a-z0-9-]+)\.md`")


def numbered(md: SkillMd, skill: Skill, number: int) -> Section | None:
    """Return section `number` of `md`, if it is there by its title.

    `md` is `skill`'s `SKILL.md`, as it stands or as a command has
    rewritten it so far.
    """
    return md.section(passages.skill_sections(skill)[number])


def subsections(
    section: Section,
) -> tuple[tuple[Block, ...], list[tuple[Heading, tuple[Block, ...]]]]:
    """Return a section's lead, all before its first `###`, then each.

    Each subsection is its heading and the blocks under it.
    """
    before: list[Block] = []
    parts: list[tuple[Heading, tuple[Block, ...]]] = []
    for block in section.lead:
        if isinstance(block, Heading) and block.level == SUBSECTION_LEVEL:
            parts.append((block, ()))
        elif parts:
            heading, held = parts[-1]
            parts[-1] = (heading, (*held, block))
        else:
            before.append(block)
    return tuple(before), parts


# ------------------------------------------------------------------
# sections 4 and 6


def stems_mapped(md: SkillMd) -> tuple[str, ...]:
    """Return the coded chapters section 6 maps, in the order it does.

    A row names its chapter's file, `` `references/errors.md` ``; one
    whose file has no family code maps no rules.
    """
    section = md.section(passages.MAP)
    rows = section.tables[0].rows if section is not None and section.tables else ()
    stems = (group(CHAPTER_FILE.fullmatch(row[0]), "stem") for row in rows if row)
    return tuple(stem for stem in stems if vocabulary.code_for(stem))


def entries(chapter: layer.Chapter) -> Mapped:
    """Return a chapter as section 4 lists it: title, rules' lines."""
    rules = tuple(rule.entry for rule in chapter.rules)
    return chapter.title, rules


def rules_mapped(skill: Skill) -> tuple[Mapped, ...]:
    """Return each chapter section 6 maps, as section 4 lists it."""
    chapters = map(skill.chapter, stems_mapped(skill.typed))
    return tuple(entries(c.typed) for c in chapters if c is not None)


def with_counts(doc: Doc, prefix: str, counts: Mapping[str, int]) -> Doc:
    """Return `SKILL.md`, each family's count the one `counts` gives it.

    Section 6 states one after each family, `` `RS-ERR` (12) ``; a
    family `counts` does not hold keeps what it says.
    """
    stated = re.compile(rf"`{re.escape(prefix)}-(?P<family>{FAMILY})` \(\d+\)")

    def restated(m: re.Match[str]) -> str:
        family = m["family"]
        return f"`{prefix}-{family}` ({counts[family]})" if family in counts else m[0]

    blocks = (each_text(b, lambda text: stated.sub(restated, text)) for b in doc.blocks)
    return Doc(doc.frontmatter, tuple(blocks))


# ------------------------------------------------------------------
# section 2 and the migration table


def target(skill: Skill) -> str:
    """Return what the standard is for, as section 2 names it.

    The language and the series its pin belongs to: `Python 3.15`.
    """
    return f"{skill.profile.language} {skill.profile.target}"


def migration_table(skill: Skill) -> tuple[Chapter, tuple[Migration, ...]] | None:
    """Return the migration chapter and the rows of its one table.

    None when it holds no table headed as a migration table, or more
    than one: `skeleton.migration_table` reports which.
    """
    chapter = skill.chapter(vocabulary.MIGRATION)
    if chapter is None:
        return None
    header = migration_header(target(skill))
    tables = [
        b for b in chapter.doc.blocks if isinstance(b, Table) and b.header == header
    ]
    return (chapter, migrations(tables[0])) if len(tables) == 1 else None


def gone_rows(skill: Skill) -> Iterator[tuple[Migration, Location]]:
    """Yield each `gone` row of the migration table, where it stands.

    What each toolchain verifies against its pinned release: a row whose
    old spelling the release still provides is not gone.
    """
    found = migration_table(skill)
    if found is None:
        return
    chapter, rows = found
    for row in rows:
        if row.status == "gone" and row.spelling is not None:
            yield row, chapter.where(row.line)


def reality_titles(skill: Skill) -> tuple[str, str, str]:
    """Return section 2's three subsections, in order."""
    changed, gone = skill.profile.reality
    return (f"2.1 {changed}", f"2.2 {gone}", f"2.3 What {target(skill)} gained")


def reality_rendered(skill: Skill) -> dict[str, tuple[Block, ...]] | None:
    """Return sections 2.1 and 2.2, as the migration table renders them.

    Each by its title: the rows of the status it projects (`PROJECTED`)
    whose Since is the target's — the series its pin belongs to, or its
    edition (`Profile.since`) — under the migration table's columns less
    Status and Since, then the line saying where the rest are. None
    while the migration chapter holds no one table to render from.
    """
    found = migration_table(skill)
    if found is None:
        return None
    _, rows = found
    family = f"{skill.prefix}-{vocabulary.code_for(vocabulary.MIGRATION)}"
    header = reality_header(target(skill))
    since = skill.profile.since
    return {
        title: reality(rows, since, header, family, status)
        for title, status in zip(reality_titles(skill), PROJECTED, strict=False)
    }
