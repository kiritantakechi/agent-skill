"""A skill's copies of the shared passages: compared, and rewritten."""

from dataclasses import dataclass
lazy from collections.abc import Iterator
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.doc import Block, Doc, Heading
from agent_skill.passages.alignment import Alignment, align, first_difference, flat
from agent_skill.passages.templates import FREE, PASSAGES, Passage, render, slots
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.ids import Location
lazy from agent_skill.layout import located
lazy from agent_skill.model import Skill

# The branches of `shared-text` that `compare` finds through, and of
# `fmt` that `rewrite` reports through.
MISSING: Final = Branch("shared-text", "missing", Level.FAIL)
DIFFERS: Final = Branch("shared-text", "differs", Level.FAIL)
STRAY: Final = Branch("shared-text", "stray", Level.FAIL)
FREE_REGION: Final = Branch("fmt", "free_region", Level.FAIL)
REWRITTEN: Final = Branch("fmt", "rewritten", Level.NOTE)

#: What every finding of `compare` ends with.
REWRITES: Final = " — `agent-skill fmt` rewrites it"


@dataclass(frozen=True, slots=True)
class Copy:
    """One passage as a skill carries it, aligned to its template."""

    skill: str
    passage: Passage
    path: Path
    doc: Doc
    #: the passage's blocks, as a range of `doc.blocks`
    span: tuple[int, int]
    alignment: Alignment

    def where(self, block: Block | None = None) -> Location:
        """Return the copy's line `block` is on, or its heading's."""
        at = block or self.doc.blocks[self.span[0] - 1]
        return located(self.skill, self.passage.document, at.line or None)


def copies(skill: Skill) -> Iterator[Copy]:
    """Yield every shared passage the skill carries, aligned.

    A missing section is skipped: the skeleton check owns the shape, and
    reporting it twice is one defect as two. Each file is read when its
    passage is reached, so a passage rewritten before it is seen as
    written.
    """
    values = slots(skill)
    for passage in PASSAGES:
        path = skill.root / passage.document
        if not path.is_file():
            continue
        doc = Doc.parse(path.read_text())
        span = _span(doc, passage.section)
        if span is None:
            continue
        actual = doc.blocks[span[0] : span[1]]
        aligned = align(render(passage, values), actual)
        yield Copy(skill.name, passage, path, doc, span, aligned)


def compare(skill: Skill) -> Iterator[Finding]:
    """Yield every way a skill's copies differ from the template."""
    for copy in copies(skill):
        al = copy.alignment
        for t, block in enumerate(al.template):
            if block == FREE:
                continue
            a = al.pairs.get(t)
            if a is None:
                yield Finding(
                    f"missing shared text: `{flat(block)[:70]}`{REWRITES}",
                    copy.where(),
                    MISSING,
                )
            elif al.actual[a] != block:
                differs = first_difference(block, al.actual[a])
                yield Finding(
                    f"differs from the shared template — {differs}{REWRITES}",
                    copy.where(al.actual[a]),
                    DIFFERS,
                )
        for t, extra in al.gaps():
            if not al.free_before(t):
                stray = al.actual[extra[0]]
                yield Finding(
                    f"text the template has no place for: `{flat(stray)[:70]}`"
                    f"{REWRITES}",
                    copy.where(stray),
                    STRAY,
                )


def rewrite(skill: Skill) -> list[Finding]:
    """Rewrite every copy from the template.

    What the skill wrote in the free regions is kept. A section with
    text outside any free region is left alone and reported as a
    failure: the rewrite would have to drop that text or guess where it
    goes, and neither is a formatter's decision. Each copy rewritten is
    a note, and the file it is in is printed in its canonical form.
    """
    changed: list[Finding] = []
    for copy in copies(skill):
        al = copy.alignment
        where = copy.where()
        if any(not al.free_before(t) for t, _ in al.gaps()):
            changed.append(
                Finding("text outside a free region; not rewritten", where, FREE_REGION)
            )
            continue
        gaps = dict(al.gaps())
        out: list[Block] = []
        for t, block in enumerate(al.template):
            if block != FREE:
                out.append(block)
                continue
            owner = min((k for k in gaps if k > t), default=None)
            if owner is not None:
                out.extend(al.actual[a] for a in gaps.pop(owner))
        doc, (start, end) = copy.doc, copy.span
        new = Doc(doc.frontmatter, (*doc.blocks[:start], *out, *doc.blocks[end:]))
        if new != doc:
            copy.path.write_text(str(new))
            changed.append(Finding("rewritten from the template", where, REWRITTEN))
    return changed


def _span(doc: Doc, heading: str) -> tuple[int, int] | None:
    """Return the blocks under the H2 `heading`, to the next H2 or H1.

    None when `doc` has no such heading.
    """
    blocks = doc.blocks
    title = Heading(2, heading)
    start = next((i + 1 for i, b in enumerate(blocks) if b == title), None)
    if start is None:
        return None
    end = next(
        (
            i
            for i in range(start, len(blocks))
            if isinstance(b := blocks[i], Heading) and b.level <= title.level
        ),
        len(blocks),
    )
    return start, end
