"""A markdown file as a tree: what `Doc` reads and writes."""

from dataclasses import dataclass
from typing import Self, override

from agent_skill.doc.parser import parsed
from agent_skill.doc.printer import printed
lazy from agent_skill.doc.blocks import Block


@dataclass(frozen=True, slots=True)
class Doc:
    """A file: its frontmatter, if it has any, and its blocks."""

    frontmatter: str | None
    blocks: tuple[Block, ...]

    @classmethod
    def parse(cls, text: str) -> Self:
        """Return the tree `text` is read as. Every text reads as one.

        A file whose first line of text is `---` opens with frontmatter,
        which runs to the next `---` line, or to the end. Read
        otherwise, a leading rule would print as frontmatter.
        """
        lines = [line.rstrip() for line in text.split("\n")]
        top = next((i for i, line in enumerate(lines) if line), len(lines))
        if top == len(lines) or lines[top].strip() != "---":
            return cls(None, parsed(lines, 1))
        close = next(
            (i for i in range(top + 1, len(lines)) if lines[i].strip() == "---"),
            len(lines),
        )
        body = parsed(lines[close + 1 :], close + 2)
        return cls("\n".join(lines[top + 1 : close]), body)

    @override
    def __str__(self) -> str:
        """Return the canonical text of this tree."""
        parts = [] if self.frontmatter is None else [f"---\n{self.frontmatter}\n---"]
        parts.extend("\n".join(printed(block)) for block in self.blocks)
        return "\n\n".join(parts) + "\n" if parts else ""


def canonical(text: str) -> str:
    """Return `text` in canonical form: the tree it reads as, printed.

    Every writer of a standard's markdown ends here, so a file a writer
    produced and the same file formatted are one text, and formatting a
    file that is already canonical changes nothing.
    """
    return str(Doc.parse(text))
