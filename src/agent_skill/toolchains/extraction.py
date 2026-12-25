"""A skill's examples, written where a toolchain can build them.

The markdown is the source of truth, not a crate kept alongside it:
examples kept in a crate and injected into the markdown leave an orphan
module behind when a block is deleted from the markdown, and no orphan
check can see it. Extracting in this direction makes that state
unreachable.
"""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from agent_skill.layout import located
lazy from agent_skill.examples import Block
lazy from agent_skill.ids import Location
lazy from agent_skill.lang.record import Language
lazy from agent_skill.model import Skill


@dataclass(frozen=True, slots=True)
class Unit:
    """One extracted block: the file it is written to, and the block.

    A file in every language, holding one block, whose body line `i` is
    the file's line `i`: a harness line goes after a body, never before
    it. That is what puts a finding about a line of the file — a
    diagnostic, a mutant — on the markdown line it came from.
    """

    path: Path
    block: Block

    @property
    def where(self) -> Location:
        """The block's first body line, under its rule."""
        return self.block.where

    def where_at(self, offset: int) -> Location:
        """Locate line `offset` of the unit's file, in the markdown.

        A line past the body is the harness's own, which no markdown
        line holds; it is placed at the block.
        """
        inside = 0 <= offset < self.block.body.count("\n")
        return self.block.where_at(offset if inside else 0)


@dataclass(frozen=True, slots=True)
class Extraction:
    """A skill's examples, written where a toolchain can build them.

    `root` is the build context every step runs in: the crate a Rust
    module file is compiled in, the directory a Python or Zig file is
    run from.
    """

    root: Path
    skill: Skill
    units: tuple[Unit, ...]

    def __bool__(self) -> bool:
        """Return whether any block was extracted at all."""
        return bool(self.units)

    @property
    def where(self) -> Location:
        """The skill, for a finding about the extraction as a whole."""
        return located(self.skill.name)

    def unit_at(self, path: Path) -> Unit | None:
        """Return the unit written to `path`, if any is."""
        resolved = path.resolve()
        return next((u for u in self.units if u.path.resolve() == resolved), None)


def extracted(skill: Skill, language: Language) -> list[Block]:
    """Return the blocks a toolchain extracts: each `verified` one.

    `SKILL.md` included, though it keeps its examples above every rule
    heading: a `verified` marker is a claim wherever it stands, in every
    language.
    """
    return skill.blocks(language.fence, verified=True)


def standalone(skill: Skill, language: Language, root: Path) -> Extraction:
    """Write each block `skill` verifies as a file of its own in `root`.

    `interop_003.zig`: the chapter, and the block's place in it. A file
    an earlier extraction left there is removed, since a tool run over
    the directory would judge it too.
    """
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    for stale in root.glob(f"*{language.suffix}"):
        stale.unlink()

    units: list[Unit] = []
    seen: Counter[str] = Counter()
    for block in extracted(skill, language):
        stem = Path(block.file).stem.replace("-", "_")
        path = root / f"{stem}_{seen[stem]:03d}{language.suffix}"
        seen[stem] += 1
        path.write_text(block.body)
        units.append(Unit(path, block))
    return Extraction(root, skill, tuple(units))
