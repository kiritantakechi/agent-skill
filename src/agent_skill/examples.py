"""A fenced example, and what its marker says of it.

Below the model and the profiles both: a profile's rules read an
example, and a skill is where the examples are.
"""

import re
from dataclasses import dataclass
lazy from typing import Final

from agent_skill.lang import language
from agent_skill.layout import located
from agent_skill.text import group
lazy from agent_skill.ids import Location, RuleId

#: Every fenced example declares what it is, and the marker leads the
#: block. A `//!` container-doc run may precede it, because that is
#: where a real Zig or Rust file puts its module documentation; nothing
#: else may.
#:
#: `rejected` names the tool that does the rejecting —
#: `// rejected — clippy: …` — because a language has several ways to be
#: wrong and one word for all of them names none of them: Python has the
#: interpreter, the type checker and the linter, and Rust has `rustc`
#: and `clippy`. Every standard uses these three words.
MARKERS: Final = ("verified", "fragment", "rejected")

#: `// verified — GOOD: the qualifier`. The comment syntax varies by
#: language and so does the vocabulary; the shape does not. `kind` is
#: matched loosely here and judged against the owning profile in
#: `checks/markers.py`, because a grammar that hardcodes the words
#: cannot be extended without being rewritten.
_MARKER: Final = re.compile(
    r"^(?://|#) (?P<kind>[a-z][a-z-]*)"
    r"(?: — (?P<verdict>GOOD|BAD))?"
    r"(?:[ :—] ?(?P<qualifier>.*))?$"
)


@dataclass(frozen=True, slots=True)
class Marker:
    """A fenced example's marker line, and what it declares."""

    raw: str

    @property
    def _m(self) -> re.Match[str] | None:
        return _MARKER.match(self.raw)

    @property
    def valid(self) -> bool:
        """Does the line have the shape of a marker at all?"""
        return self._m is not None

    @property
    def kind(self) -> str:
        """The marker word, such as `verified`; "" for no marker."""
        return group(self._m, "kind")

    @property
    def verdict(self) -> str:
        """`GOOD` or `BAD`, or "" when the marker gives no verdict."""
        return group(self._m, "verdict")

    @property
    def qualifier(self) -> str:
        """What follows the kind and verdict; "" when nothing does."""
        return group(self._m, "qualifier")

    @property
    def verified(self) -> bool:
        """Is the block marked `verified`?"""
        return self.kind == "verified"

    @property
    def tool(self) -> str:
        """The tool a `rejected` block names.

        "" when it names none.
        """
        return group(re.match(r"^(?:— )?([a-z][a-z-]*):", self.qualifier))

    @property
    def bad(self) -> bool:
        """The block that shows the wrong form.

        The marker classifies the block; the word appearing inside a
        prose qualifier does not. `// verified — BAD` yes, `… a BAD
        frame` no.
        """
        return self.verdict == "BAD"

    @property
    def quotation(self) -> bool:
        """Reproduced from someone else's source.

        The rules do not govern a quotation.
        """
        return "quoted from" in self.raw

    @property
    def evidence(self) -> bool:
        """Shown as evidence rather than offered as advice."""
        return self.bad or self.quotation


@dataclass(frozen=True, slots=True)
class Block:
    """One fenced example, and the rule it sits under.

    `rule` is None for an example outside every rule: in `SKILL.md`, a
    chapter's scope, or a section's lead.
    """

    file: str
    rule: RuleId | None
    line: int  #: 1-based line of the block's first body line
    body: str
    lang: str
    marker: Marker
    skill: str | None = None  #: the skill whose markdown holds it

    @property
    def where(self) -> Location:
        """The block's first body line, under its rule."""
        return self.where_at(0)

    def where_at(self, index: int) -> Location:
        """Locate body line `index` of the block, under its rule."""
        return located(self.skill, self.file, self.at(index), self.rule)

    @property
    def lines(self) -> list[str]:
        """The body, one string per line."""
        return self.body.split("\n")

    @property
    def code(self) -> str:
        """The body with every comment removed.

        Comments are found the way the block's own language spells them,
        and the line count is kept.
        """
        return language(self.lang).code(self.body)

    def at(self, index: int) -> int:
        """Return the file line number of body line `index`."""
        return self.line + index


def marker_line(body: str) -> str:
    """Return the block's marker line, or "" when it has none.

    The first line of the body that is not `//!` container
    documentation.
    """
    for line in body.split("\n"):
        if line.startswith("//!"):
            continue
        return line
    return ""
