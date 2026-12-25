"""The physical shape of the markdown.

Nothing else measures width, and this is the sole owner of the physical
checks: a second check repeating them at another severity would make one
defect two findings.

A file is in shape when it is canonical: the text `fmt` prints from the
tree the file parses to. That one comparison owns everything the printer
decides — paragraph width, trailing whitespace, blank lines, list
numbering, the final newline — so none of it is scanned for here a
second way. A branch of its own is kept only for what the printer leaves
as written: an example's body (its tabs, CRs and width), a line no fill
can shorten, a table row's cells, and a fence the file never closes,
which is a file that does not parse as written.
"""

import re
from functools import partial
lazy from collections.abc import Callable, Iterator, Sequence
lazy from typing import Final

from agent_skill.checks.record import check, per_skill
from agent_skill.doc import (
    WIDTH,
    Block,
    Doc,
    Fence,
    Heading,
    ListBlock,
    Paragraph,
    Table,
    canonical,
    entry,
    walk,
    words,
)
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.ids import Location
lazy from agent_skill.model import Skill

#: A line of the file a finding is about, as its location.
type At = Callable[[int], Location]

#: What a line may open with before its text: a quote's `>`, an item's
#: marker.
_MARKS: Final = re.compile(r">|-|\d{1,9}\.")

# The branches a finding of this check comes from.
UNCLOSED: Final = Branch("layout", "unclosed", Level.FAIL)
CANONICAL: Final = Branch("layout", "canonical", Level.FAIL)
TAB: Final = Branch("layout", "tab", Level.FAIL)
CR: Final = Branch("layout", "cr", Level.FAIL)
CODE_WIDTH: Final = Branch("layout", "code_width", Level.FAIL)
TITLE_WIDTH: Final = Branch("layout", "title_width", Level.NOTE)
SPAN_WIDTH: Final = Branch("layout", "span_width", Level.NOTE)
PROSE_WIDTH: Final = Branch("layout", "prose_width", Level.FAIL)
INLINE_FENCE: Final = Branch("layout", "inline_fence", Level.FAIL)
TABLE_CELLS: Final = Branch("layout", "table_cells", Level.FAIL)


@check("layout", "canonical form, examples' tabs and width, table cells")
@per_skill
def layout(skill: Skill) -> Iterator[Finding]:
    """Check the physical shape of every markdown file in the skill.

    The file is read as it is on disk, newlines untranslated, since the
    usual way turns every CR into a line break before anything can see
    it. Everything after the canonical comparison is measured on the
    canonical text, so a defect the printer removes is reported once, by
    that comparison, and a line number is the one the file has once
    `fmt` has run.
    """
    for path in skill.markdown:
        text = path.read_text(newline="")
        at = partial(skill.at, path)
        opened = next((b for b in walk(Doc.parse(text).blocks) if _open(b)), None)
        if opened is not None:
            yield Finding(
                "an example's fence is never closed", at(opened.line), UNCLOSED
            )
            continue
        want = canonical(text)
        tree = Doc.parse(want)
        yield from _canonical(text, want, at)
        yield from _kept(want, at)
        yield from _widths(want, tree, at)
        yield from _inline_fences(want, tree, at)
        yield from _table_cells(tree, at)


def _open(block: Block) -> bool:
    """Return whether `block` is a fence its file or item ends in."""
    return isinstance(block, Fence) and not block.closed


def _code(tree: Doc) -> set[int]:
    """Return every line a fence of `tree` is on, its own included."""
    return {
        i
        for b in walk(tree.blocks)
        if isinstance(b, Fence)
        for i in range(b.line, b.line + b.body.count("\n") + 2)
    }


def _canonical(text: str, want: str, at: At) -> Iterator[Finding]:
    """Yield the first line where the file is not as `fmt` prints."""
    if text == want:
        return
    have, wanted = text.split("\n"), want.split("\n")
    i = next(
        (k for k, (a, b) in enumerate(zip(have, wanted, strict=False)) if a != b),
        min(len(have), len(wanted)),
    )
    if f"{text}\n" == want:
        differs = "the file does not end in a newline"
    else:
        differs = f"the line is {_shown(have, i)}, canonical is {_shown(wanted, i)}"
    yield Finding(
        f"not in canonical form: {differs} — `agent-skill fmt` re-prints it",
        at(i + 1),
        CANONICAL,
    )


def _shown(lines: Sequence[str], i: int) -> str:
    """Quote line `i` of `lines`, its tabs and CRs made visible."""
    if i >= len(lines):
        return "the end of the file"
    line = lines[i][:60].replace("\t", "\\t").replace("\r", "\\r")
    return f"`{line}`"


def _kept(want: str, at: At) -> Iterator[Finding]:
    """Yield a tab or CR the printer keeps: in an example, span, cell.

    One in running text is whitespace the printer removes, which
    `_canonical` reports.
    """
    for char, name, branch in (("\t", "hard tab", TAB), ("\r", "CR present", CR)):
        if (found := want.find(char)) >= 0:
            yield Finding(name, at(want.count("\n", 0, found) + 1), branch)


def _titles(blocks: tuple[Block, ...]) -> Iterator[int]:
    """Yield each line a rule's heading or contents entry is on.

    Each names its rule by ID, tier and title, and is one line by
    construction, so a long one is a title that is long: a note, not a
    line to wrap.
    """
    for block in blocks:
        match block:
            case Heading(text=text) if entry(words(text)) is not None:
                yield block.line
            case ListBlock(items, start=None):
                for item in items:
                    if (
                        item.blocks
                        and isinstance(first := item.blocks[0], Paragraph)
                        and entry(first.words) is not None
                    ):
                        yield item.line
                    yield from _titles(item.blocks)
            case ListBlock(items):
                for item in items:
                    yield from _titles(item.blocks)
            case _:
                pass


def _lone(line: str) -> bool:
    """Return whether `line`, past markers, is one unsplittable word."""
    found = list(words(line))
    while found and _MARKS.fullmatch(found[0]):
        found.pop(0)
    return len(found) == 1


def _widths(want: str, tree: Doc, at: At) -> Iterator[Finding]:
    """Yield each line past `WIDTH` that no fill could bring under it.

    An example's line is the example's to shorten, and fails. A rule
    title is one line by construction, and a code span or link is never
    split, so either may pass the limit alone; each is a note. The
    frontmatter and a table row, an example's included, are not
    measured: neither can wrap.
    """
    head = 0 if tree.frontmatter is None else tree.frontmatter.count("\n") + 3
    code = _code(tree)
    titles = set(_titles(tree.blocks))
    for i, line in enumerate(want.split("\n"), 1):
        if len(line) <= WIDTH or i <= head or line.lstrip(" >").startswith("|"):
            continue
        where = at(i)
        if i in code:
            yield Finding(
                f"code line is {len(line)} columns (limit {WIDTH})", where, CODE_WIDTH
            )
        elif i in titles:
            yield Finding(
                f"rule title makes the line {len(line)} columns", where, TITLE_WIDTH
            )
        elif _lone(line):
            yield Finding(
                f"a code span or link no line can hold makes the line {len(line)} "
                "columns",
                where,
                SPAN_WIDTH,
            )
        else:
            yield Finding(
                f"prose line is {len(line)} columns (limit {WIDTH})", where, PROSE_WIDTH
            )


def _inline_fences(want: str, tree: Doc, at: At) -> Iterator[Finding]:
    """Yield three backticks in running text, read apart by each."""
    code = _code(tree)
    for i, line in enumerate(want.split("\n"), 1):
        if i not in code and re.search(r"\S```", line):
            yield Finding("inline triple backtick", at(i), INLINE_FENCE)


def _table_cells(tree: Doc, at: At) -> Iterator[Finding]:
    r"""Check that every row of a table has as many cells as its header.

    A `|` inside a code span in a cell, `X | None`, splits that cell on
    GitHub. The printer keeps the cells it read, so a row split that way
    is canonical, and only this sees it.
    """
    for table in (b for b in walk(tree.blocks) if isinstance(b, Table)):
        for k, row in enumerate(table.rows):
            if len(row) != len(table.header):
                yield Finding(
                    f"a table row has {len(row)} cells where its header has "
                    f"{len(table.header)}; write a `|` inside a cell as `\\|`",
                    at(table.line + 2 + k),
                    TABLE_CELLS,
                )
