"""A markdown file as a tree, and the one way it is written back.

`Doc.parse` reads a file into blocks and `str(doc)` prints them. The
printed form is the canonical one: blocks separated by one blank line,
no trailing whitespace, paragraphs filled greedily to `WIDTH`, list
items and table rows spelled one way. Printing inverts parsing on every
tree the parser can produce, so `str(Doc.parse(·))` is a projection onto
that form, and formatting a file is applying it.

The subset is the one the standards use: ATX headings, paragraphs,
backtick fences, pipe tables, `-` and `1.` lists, block quotes and
GitHub's alerts, `---` rules and YAML frontmatter. Inline markup is not
parsed beyond what filling needs: a code span or a link is one word,
never split. A hard line break is outside the subset: the standards have
none, and filling would move it.
"""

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
    each_text,
    walk,
)
from agent_skill.doc.document import Doc, canonical
from agent_skill.doc.inline import CODE_SPAN, WIDTH, opening_span, words, wrap
from agent_skill.doc.printer import entry, printed, text_of

__all__ = [
    "CODE_SPAN",
    "WIDTH",
    "Alert",
    "Align",
    "Block",
    "Divider",
    "Doc",
    "Fence",
    "Heading",
    "Item",
    "ListBlock",
    "Paragraph",
    "Quote",
    "Table",
    "canonical",
    "each_text",
    "entry",
    "opening_span",
    "printed",
    "text_of",
    "walk",
    "words",
    "wrap",
]
