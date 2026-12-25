"""The one rewrite a revision applies to each text citing a rule."""

import re
from dataclasses import dataclass, field, replace
from functools import partial
lazy from collections.abc import Callable, Iterable, Mapping
lazy from typing import Self

from agent_skill.doc import (
    Doc,
    Fence,
    Heading,
    ListBlock,
    Paragraph,
    Quote,
    Table,
)
from agent_skill.doc.chapter import history
from agent_skill.ids import respell
lazy from agent_skill.doc import Block
lazy from agent_skill.ids import RuleId
lazy from agent_skill.revise.standard import Standard


@dataclass(frozen=True, slots=True)
class Rewrite:
    """The one rewrite: renumbering, merges, families, chapter paths.

    Built once, from every standard being revised, and applied to every
    file, so each citation is rewritten exactly once.
    """

    standards: tuple[Standard, ...]
    ids: Mapping[RuleId, RuleId] = field(repr=False)
    families: Mapping[str, str] = field(repr=False)

    @classmethod
    def of(cls, standards: Iterable[Standard]) -> Self:
        """Build the rewrite every standard in `standards` asks for."""
        standards = tuple(standards)
        return cls(
            standards,
            {k: v for s in standards for k, v in s.ids.items()},
            {k: v for s in standards for k, v in s.families.items()},
        )

    def swap(self, own: Standard | None) -> Callable[[str], str]:
        """Return the rewrite of a text in `own`'s files, or another's.

        A bare `references/x.md` is rewritten only in a standard's own
        files, where it can mean nothing but that standard's chapter;
        elsewhere only a path that names the skill is.
        """
        paths = [(_paths(s, bare=s is own), s.stems) for s in self.standards if s.stems]

        def swap(text: str) -> str:
            text = respell(text, self.ids, self.families)
            for pattern, stems in paths:
                text = pattern.sub(partial(_moved, stems=stems), text)
            return text

        return swap


def _paths(std: Standard, *, bare: bool) -> re.Pattern[str]:
    """Return a path to a chapter `std` renames: with skill, or bare."""
    olds = "|".join(re.escape(old) for old in std.stems)
    skill = re.escape(std.skill.name)
    if bare:
        return re.compile(rf"(?:(?<={skill}/)|(?<![\w/-]))references/({olds})\.md")
    return re.compile(rf"(?<={skill}/)references/({olds})\.md")


def _moved(m: re.Match[str], stems: Mapping[str, str]) -> str:
    """Return the path `m` matched, to the chapter's new name."""
    return f"references/{stems[m.group(1)]}.md"


def respelled(doc: Doc, swap: Callable[[str], str], *, keep: bool) -> Doc:
    """Rewrite every text in `doc`, keeping history if `keep`."""
    blocks = tuple(
        block if keep and held else each_text(block, swap)
        for block, held in history(doc)
    )
    front = None if doc.frontmatter is None else swap(doc.frontmatter)
    return Doc(front, blocks)


def each_text(block: Block, swap: Callable[[str], str]) -> Block:
    """Return `block` with every text it holds rewritten by `swap`."""
    out: Block = block
    match block:
        case Heading(text=text):
            out = replace(block, text=swap(text))
        case Paragraph(words=said):
            out = replace(block, words=tuple(swap(w) for w in said))
        case Fence(body=body):
            out = replace(block, body=swap(body))
        case Table(header=header, rows=rows):
            cells = tuple(tuple(swap(c) for c in row) for row in rows)
            out = replace(block, header=tuple(swap(c) for c in header), rows=cells)
        case ListBlock(items=items):
            held = tuple(
                replace(item, blocks=tuple(each_text(b, swap) for b in item.blocks))
                for item in items
            )
            out = replace(block, items=held)
        case Quote(blocks=blocks):
            out = replace(block, blocks=tuple(each_text(b, swap) for b in blocks))
        case _:
            pass
    return out
