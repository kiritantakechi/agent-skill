"""Lines of markdown read as blocks.

Fences are recognized before anything else, at every level, so no line
inside an example is ever read as a heading, a table row or a list item.
"""

import re
lazy from collections.abc import Sequence
lazy from typing import Final

from agent_skill.doc.blocks import (
    Alert,
    Align,
    Block,
    Divider,
    Fence,
    Heading,
    Item,
    ListBlock,
    Paragraph,
    Quote,
    Table,
)
from agent_skill.doc.inline import words

_FENCE: Final = re.compile(r"(?P<ticks>`{3,})(?P<info>[^`]*)")
_HEADING: Final = re.compile(r"(?P<marks>#{1,6})(?:[ \t]+(?P<text>.*))?")
_DIVIDER: Final = re.compile(r"-{3,}")
_ITEM: Final = re.compile(r"(?P<marker>-|(?P<number>\d{1,9})\.)(?: (?P<rest>.*))?")
_DELIMITER: Final = re.compile(r"\|(?:[ \t]*:?-+:?[ \t]*\|)+")
_ALERT: Final = re.compile(rf"\[!(?P<kind>{'|'.join(a.value for a in Alert)})\]")


def parsed(lines: Sequence[str], first: int) -> tuple[Block, ...]:
    """Return the blocks of `lines`, whose first is its file's `first`.

    Each reader takes the lines from `i` and says where it stopped. Two
    lists of one kind with nothing between them are one list: no way of
    printing them could keep them apart.
    """
    out: list[Block] = []
    i = 0
    while i < len(lines):
        s = lines[i].lstrip(" ")
        if not s:
            i += 1
            continue
        at = first + i
        block: Block
        if _FENCE.fullmatch(s):
            block, i = _fence(lines, i, at)
        elif m := _HEADING.fullmatch(s):
            block, i = Heading(len(m["marks"]), (m["text"] or "").strip(), at), i + 1
        elif _DIVIDER.fullmatch(s):
            block, i = Divider(at), i + 1
        elif s.startswith("|") and _is_delimiter(lines, i + 1):
            block, i = _table(lines, i, at)
        elif s.startswith(">"):
            block, i = _quote(lines, i, at)
        elif _ITEM.fullmatch(s):
            block, i = _list(lines, i, first)
        else:
            block, i = _paragraph(lines, i, at)
        last = out[-1] if out else None
        if (
            isinstance(block, ListBlock)
            and isinstance(last, ListBlock)
            and (block.start is None) == (last.start is None)
        ):
            loose = last.loose or block.loose
            block = ListBlock(last.items + block.items, last.start, loose, last.line)
            out.pop()
        out.append(block)
    return tuple(out)


def _indent(line: str) -> int:
    """Return how many spaces `line` starts with."""
    return len(line) - len(line.lstrip(" "))


def _interrupts(line: str) -> bool:
    """Return whether `line` breaks the paragraph above with a block."""
    s = line.lstrip(" ")
    return bool(
        _FENCE.fullmatch(s)
        or _HEADING.fullmatch(s)
        or _DIVIDER.fullmatch(s)
        or _ITEM.fullmatch(s)
        or s.startswith(">")
    )


def _fence(lines: Sequence[str], i: int, at: int) -> tuple[Fence, int]:
    """Return the fence opening at `i`, to its closing line or the end.

    A body line loses as much indentation as the opening line had.
    """
    s = lines[i].lstrip(" ")
    m = _FENCE.fullmatch(s)
    ticks = len(m["ticks"]) if m else 3
    info = m["info"].strip() if m else ""
    indent = _indent(lines[i])
    body: list[str] = []
    j, closed = i + 1, False
    while j < len(lines):
        inner = lines[j].lstrip(" ")
        if inner and set(inner) == {"`"} and len(inner) >= ticks:
            j, closed = j + 1, True
            break
        body.append(lines[j][min(indent, _indent(lines[j])) :])
        j += 1
    return Fence(info, "".join(f"{b}\n" for b in body), at, closed), j


def _is_delimiter(lines: Sequence[str], i: int) -> bool:
    """Return whether line `i` is a table's delimiter row."""
    return i < len(lines) and bool(_DELIMITER.fullmatch(lines[i].strip()))


def _cells(row: str) -> tuple[str, ...]:
    r"""Return the cells of a table row, split at each unescaped pipe.

    A pipe inside a cell is written `\|`, as markdown requires even
    inside a code span.
    """
    inner = row.strip().removeprefix("|")
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    first, *rest = inner.split("|")
    cells = [first]
    for part in rest:
        if cells[-1].endswith("\\"):
            cells[-1] += f"|{part}"
        else:
            cells.append(part)
    return tuple(cell.strip() for cell in cells)


def _table(lines: Sequence[str], i: int, at: int) -> tuple[Table, int]:
    """Return the table whose header is line `i`."""
    header = _cells(lines[i])
    align = tuple(
        Align(f"{':' if c.startswith(':') else ''}---{':' if c.endswith(':') else ''}")
        for c in _cells(lines[i + 1])
    )
    j = i + 2
    rows: list[tuple[str, ...]] = []
    while j < len(lines) and lines[j].lstrip(" ").startswith("|"):
        rows.append(_cells(lines[j]))
        j += 1
    return Table(header, align, tuple(rows), at), j


def _quote(lines: Sequence[str], i: int, at: int) -> tuple[Quote, int]:
    """Return the block quote at `i`: its `>` lines, read as blocks."""
    inner: list[str] = []
    j = i
    while j < len(lines) and lines[j].lstrip(" ").startswith(">"):
        s = lines[j].lstrip(" ")[1:]
        inner.append(s.removeprefix(" "))
        j += 1
    lazy = at + (j - i) if j < len(lines) and lines[j].strip() else None
    if m := _ALERT.fullmatch(inner[0].strip()):
        return Quote(parsed(inner[1:], at + 1), Alert(m["kind"]), at, lazy), j
    return Quote(parsed(inner, at), None, at, lazy), j


def _paragraph(lines: Sequence[str], i: int, at: int) -> tuple[Paragraph, int]:
    """Return the paragraph at `i`, up to a blank line or a block."""
    j = i + 1
    while j < len(lines) and lines[j].strip() and not _interrupts(lines[j]):
        j += 1
    text = "\n".join(line.strip() for line in lines[i:j])
    return Paragraph(words(text), at), j


def _list(lines: Sequence[str], i: int, first: int) -> tuple[ListBlock, int]:
    """Return the list whose first item is line `i`.

    It runs while items of the same kind follow at the same indent. An
    item holds every line indented to its content, and blank lines
    between such lines; blank lines between items make the list loose.
    """
    at, indent = first + i, _indent(lines[i])
    head = _ITEM.fullmatch(lines[i].lstrip(" "))
    ordered = head is not None and head["number"] is not None
    start = int(head["number"]) if head and head["number"] else None
    items: list[Item] = []
    loose = False
    while (m := _item_at(lines, i, indent, ordered=ordered)) is not None:
        content_indent = indent + len(m["marker"]) + 1
        content = [m["rest"] or ""]
        j = i + 1
        while (k := _next_content(lines, j, content_indent)) is not None:
            content.extend("" for _ in range(j, k))
            content.append(lines[k][content_indent:])
            j = k + 1
        items.append(Item(parsed(content, first + i), first + i))
        k = j
        while k < len(lines) and not lines[k].strip():
            k += 1
        if _item_at(lines, k, indent, ordered=ordered) is None:
            i = j
            break
        loose |= k > j
        i = k
    return ListBlock(tuple(items), start, loose, at), i


def _item_at(
    lines: Sequence[str], i: int, indent: int, *, ordered: bool
) -> re.Match[str] | None:
    """Return the item of this list on line `i`, if one is there."""
    if i >= len(lines) or _indent(lines[i]) != indent:
        return None
    m = _ITEM.fullmatch(lines[i].lstrip(" "))
    if m is None or (m["number"] is not None) != ordered:
        return None
    return m


def _next_content(lines: Sequence[str], j: int, content_indent: int) -> int | None:
    """Return the next line of an item's content from `j`, if any.

    Blank lines are passed over only when a line indented to the content
    follows them.
    """
    k = j
    while k < len(lines) and not lines[k].strip():
        k += 1
    if k < len(lines) and _indent(lines[k]) >= content_indent:
        return k
    return None
