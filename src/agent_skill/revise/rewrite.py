"""The one rewrite a revision applies to each text citing a rule."""

import re
from dataclasses import replace
lazy from collections.abc import Callable, Mapping, Sequence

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
lazy from agent_skill.revise.standard import Standard


class Rewrite:
    """The one rewrite: renumbering, merges, families, chapter paths.

    Built once, from every standard being revised, and applied to every
    file, so each citation is rewritten exactly once.
    """

    def __init__(self, standards: Sequence[Standard]) -> None:
        """Build the rewrite every standard in `standards` asks for."""
        self.standards = standards
        self.ids = {k: v for s in standards for k, v in s.ids.items()}
        self.families = {k: v for s in standards for k, v in s.families.items()}
        self._swaps: dict[int, Callable[[str], str]] = {}

    def swap(self, own: Standard | None) -> Callable[[str], str]:
        """Rewrite one text, in `own`'s files or another's.

        A bare `references/x.md` is rewritten only in a standard's own
        files, where it can mean nothing but that standard's chapter;
        elsewhere only a path that names the skill is.
        """
        key = id(own)
        if key not in self._swaps:
            paths = [
                (_paths(s, bare=s is own), s.stems) for s in self.standards if s.stems
            ]

            def swap(text: str) -> str:
                text = respell(text, self.ids, self.families)
                for pattern, stems in paths:
                    text = pattern.sub(lambda m, stems=stems: _moved(m, stems), text)
                return text

            self._swaps[key] = swap
        return self._swaps[key]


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
