"""Blocks printed as the lines of their one canonical form."""

lazy from collections.abc import Iterable, Iterator, Sequence
lazy from typing import Final

from agent_skill.doc.blocks import (
    Divider,
    Fence,
    Heading,
    ListBlock,
    Paragraph,
    Quote,
    Table,
)
from agent_skill.doc.inline import WIDTH, wrap
from agent_skill.ids import RuleId, Tier
lazy from agent_skill.doc.blocks import Block

#: The tiers as a contents entry spells them.
_TIERS: Final = frozenset(str(t) for t in Tier)


def printed(block: Block, width: int = WIDTH) -> list[str]:
    """Return the canonical lines of `block`, filled to `width`."""
    out: list[str]
    match block:
        case Heading(level, text):
            out = ["#" * level + (f" {text}" if text else "")]
        case Paragraph(words):
            out = [" ".join(words)] if _is_entry(words) else wrap(words, width)
        case Fence(info, body):
            out = _fence_lines(info, body)
        case Table(header, align, rows):
            delimiter = "|" + "|".join(a.value for a in align) + "|"
            out = [_row(header), delimiter, *(_row(row) for row in rows)]
        case ListBlock():
            out = _list_lines(block, width)
        case Quote(blocks, alert):
            inner = list(_joined(blocks, width - 2, in_item=False))
            if alert is not None:
                inner.insert(0, f"[!{alert.value}]")
            out = [f"> {ln}" if ln else ">" for ln in inner] or [">"]
        case Divider():
            out = ["---"]
    return out


def text_of(blocks: Iterable[Block], width: int = WIDTH) -> str:
    """Return the text of `blocks`, a blank line between each two.

    Canonical, unless it is filled to another `width`.

    For reading what the tree keeps whole: a citation inside a
    paragraph, a path in a table cell, a pattern in a Check. A block's
    first line is its `line`, as it is in a canonical file.
    """
    return "\n\n".join("\n".join(printed(block, width)) for block in blocks)


def entry(words: Sequence[str]) -> tuple[RuleId, Tier, str] | None:
    """Return the ID, tier and title `words` open with, if they open so.

    As a rule's heading and its contents entry both do: `RS-ERR-03 [M]
    Name the error`. The title is the words after the tier, and may be
    empty, as it is where a label names no rule.
    """
    match words:
        case (first, tier, *title) if (
            rid := RuleId.try_parse(first)
        ) is not None and tier in _TIERS:
            return rid, Tier.parse(tier), " ".join(title)
        case _:
            return None


def _is_entry(words: tuple[str, ...]) -> bool:
    """Return whether `words` open with an ID and tier, as entries do.

    An entry names its rule as the rule's heading does, so like a
    heading it is one line, however long: an entry split across lines is
    read back truncated by anything that reads it line by line.
    """
    return entry(words) is not None


def _fence_lines(info: str, body: str) -> list[str]:
    """Return a fence long enough that no line of its body closes it."""
    body_lines = body.split("\n")[:-1] if body else []
    closers = [len(s) for b in body_lines if (s := b.lstrip(" ")) and set(s) == {"`"}]
    ticks = "`" * max([3, *(n + 1 for n in closers)])
    return [f"{ticks}{info}", *body_lines, ticks]


def _row(cells: tuple[str, ...]) -> str:
    """Render a row as `| a | b |`, and `| |` for an empty cell."""
    return "|" + "|".join(f" {cell} " if cell else " " for cell in cells) + "|"


def _list_lines(block: ListBlock, width: int) -> list[str]:
    """Return each item under its marker, its content indented to it."""
    out: list[str] = []
    for k, item in enumerate(block.items):
        if k and block.loose:
            out.append("")
        marker = "-" if block.start is None else f"{block.start + k}."
        pad = " " * (len(marker) + 1)
        inner = list(_joined(item.blocks, width - len(pad), in_item=True))
        out.append(f"{marker} {inner[0]}" if inner else marker)
        out.extend(f"{pad}{ln}" if ln else "" for ln in inner[1:])
    return out


def _joined(blocks: tuple[Block, ...], width: int, *, in_item: bool) -> Iterator[str]:
    """Yield the lines of `blocks`, with a blank line between each two.

    In a list item a list follows its paragraph directly, as a nested
    list does in every standard's contents.
    """
    for k, block in enumerate(blocks):
        nested = isinstance(block, ListBlock) and isinstance(blocks[k - 1], Paragraph)
        if k and not (in_item and nested):
            yield ""
        yield from printed(block, width)
