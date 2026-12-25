"""The blocks a markdown file is a tree of.

Each records the line it starts on, for findings to cite. The line takes
no part in equality, so a tree compares equal to itself re-printed.
"""

from dataclasses import dataclass, field, replace
from enum import Enum
lazy from collections.abc import Callable, Iterable, Iterator


@dataclass(frozen=True, slots=True)
class Heading:
    """`## text`, at `level` 1 to 6."""

    level: int
    text: str
    line: int = field(default=0, compare=False)


@dataclass(frozen=True, slots=True)
class Paragraph:
    """Running text, as the words it is filled from.

    A word is what filling never splits: a code span or a link with the
    spaces inside it is one word.
    """

    words: tuple[str, ...]
    line: int = field(default=0, compare=False)

    @property
    def text(self) -> str:
        """The words, joined by single spaces."""
        return " ".join(self.words)


@dataclass(frozen=True, slots=True)
class Fence:
    """A fenced example: its info string and its body.

    The body keeps each line's newline, as a file's text does, so an
    empty body and a body of one empty line differ. A fence its file or
    list item ends inside is read to that end and printed closed;
    `closed` says it was not, for `layout` to report the file as one
    that does not parse as written.
    """

    info: str
    body: str
    line: int = field(default=0, compare=False)
    closed: bool = field(default=True, compare=False)


class Align(Enum):
    """A table column's alignment, as its delimiter cell spells it."""

    NONE = "---"
    LEFT = ":---"
    RIGHT = "---:"
    CENTER = ":---:"


@dataclass(frozen=True, slots=True)
class Table:
    r"""A pipe table: header cells, alignments, body rows.

    A cell is kept as written, escapes included, so a `\|` inside a code
    span is still a `\|` when the table is printed.
    """

    header: tuple[str, ...]
    align: tuple[Align, ...]
    rows: tuple[tuple[str, ...], ...]
    line: int = field(default=0, compare=False)


@dataclass(frozen=True, slots=True)
class Item:
    """One list item: the blocks it holds."""

    blocks: tuple[Block, ...]
    line: int = field(default=0, compare=False)


@dataclass(frozen=True, slots=True)
class ListBlock:
    """A list: its items, where its numbering starts, and its spacing.

    `start` is None for a `-` list. A loose list has a blank line
    between items; a tight one has none.
    """

    items: tuple[Item, ...]
    start: int | None = None
    loose: bool = False
    line: int = field(default=0, compare=False)


class Alert(Enum):
    """The kind a GitHub alert names on its quote's first line."""

    NOTE = "NOTE"
    TIP = "TIP"
    IMPORTANT = "IMPORTANT"
    WARNING = "WARNING"
    CAUTION = "CAUTION"


@dataclass(frozen=True, slots=True)
class Quote:
    """A block quote: the blocks it holds, and the alert it is, if any.

    `> [!NOTE]` makes a quote an alert only on a line of its own; joined
    to the text after it, it is that text's first word. The alert is
    kept apart from the blocks so filling cannot join the two.

    `lazy` is the line straight after the quote's last `>` line when
    that line is not blank. A renderer that continues a quote lazily
    reads it into the quote; this parser reads it as the next block, and
    printing puts a blank line between them. Recorded, not compared, as
    `Fence.closed` is, for `prose` to report a quote that lost its `>`.
    """

    blocks: tuple[Block, ...]
    alert: Alert | None = None
    line: int = field(default=0, compare=False)
    lazy: int | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Divider:
    """A `---` rule between blocks."""

    line: int = field(default=0, compare=False)


type Block = Heading | Paragraph | Fence | Table | ListBlock | Quote | Divider


def walk(blocks: Iterable[Block]) -> Iterator[Block]:
    """Yield every block in `blocks`, nested ones included, in order.

    A list item's blocks and a quote's follow the list or quote that
    holds them, as they follow it in the file.
    """
    for block in blocks:
        yield block
        match block:
            case ListBlock(items):
                for item in items:
                    yield from walk(item.blocks)
            case Quote(inner):
                yield from walk(inner)
            case _:
                pass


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
