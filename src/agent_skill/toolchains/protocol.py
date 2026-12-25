"""What a language must provide for its examples to be verified.

A toolchain is a pair of maps and the commands between them: `extract`
writes each `verified` block to a file of its own, and `restore` reads
every block back, so `restore ∘ extract` is the identity on block
bodies. What runs in between, and with what policy, is the driver's
(`checks.toolchain`), and `fmt` is `restore ∘ format ∘ extract`: no
toolchain verifies, mutates or formats with code of its own.
"""

from typing import Protocol
lazy import re
lazy from collections.abc import Iterable, Mapping
lazy from pathlib import Path

lazy from agent_skill.examples import Block
lazy from agent_skill.ids import Location, Version
lazy from agent_skill.lang.record import Language
lazy from agent_skill.model import Skill
lazy from agent_skill.report import Finding
lazy from agent_skill.toolchains.extraction import Extraction, Unit
lazy from agent_skill.toolchains.step import Step


class Toolchain(Protocol):
    """What a language must provide for its examples to be verified.

    Data and the maps between markdown and files. Running is the
    driver's: one policy for every step, one grammar for every mutant,
    one composition for `fmt`.
    """

    name: str
    tool: str
    language: Language
    #: what `missing` asks for
    needs: tuple[str, ...]
    #: each `Decided by tools` row's tool, and the levels at which it
    #: fails a run
    rows: Mapping[str, frozenset[str]]
    #: the row tools that are the compiler itself, so no configuration
    #: enables what their rows say
    compilers: frozenset[str]
    #: what `cite`, `pins` and `asset` ask for
    cites_with: tuple[str, ...]
    pins_with: tuple[str, ...]
    assets_with: tuple[str, ...]
    #: the shipped assets `asset` reads, by suffix
    asset_suffixes: tuple[str, ...]
    #: how long one mutant's tests may run before it is inconclusive
    mutant_timeout: float
    #: What in a block's code means it reaches outside the directory it
    #: runs in, so it may not be `verified`; None for a toolchain that
    #: asks nothing of the kind.
    outside: re.Pattern[str] | None

    def missing(self) -> list[str]:
        """Return what this toolchain needs and cannot find.

        Each toolchain answers for itself, because looking one name up
        on PATH does not: Python needs an exact interpreter build, which
        no PATH names, and two tools beside it.
        """
        ...

    def extract(self, skill: Skill, out: Path) -> Extraction:
        """Write each of `skill`'s verified blocks under `out`."""
        ...

    def restore(self, ex: Extraction) -> Mapping[Block, str]:
        """Return each extracted block's body, read from its file."""
        ...

    def steps(self, ex: Extraction) -> Iterable[Step]:
        """Return what verifies the extraction: compile, lint, test."""
        ...

    def formatter(self, ex: Extraction) -> Step:
        """Return what rewrites each unit's file as formatted."""
        ...

    def tests(self, ex: Extraction, unit: Unit) -> Step | None:
        """Return what runs `unit`'s tests, or None if nothing can."""
        ...

    def cite(self, skill: Skill) -> Iterable[Finding]:
        """Return each row and citation the shipped assets miss."""
        ...

    def pins(self, skill: Skill) -> Iterable[Finding]:
        """Return each of `skill`'s pins that has fallen behind."""
        ...

    def asset(self, path: Path, where: Location) -> Iterable[Finding]:
        """Return what is wrong with a shipped asset of its kind."""
        ...

    def probe(
        self, skill: Skill, spelling: str, out: Path, since: Version | None = None
    ) -> Step | None:
        """Return what looks `spelling` up in the release `skill` pins.

        A step that exits 0 when the release still provides it and 1
        when it does not, any file it needs written under `out` and any
        cache it fills kept there; None for a spelling this toolchain
        cannot look up. `since` is the row's Since: an edition, where
        the language has them, is what made the change, and so what the
        spelling is compiled under. A migration row marked `gone` is
        verified by it, and the driver runs it.
        """
        ...

    def excused(self, skill: Skill) -> Mapping[str, str]:
        """Return what of its shipped config `skill`'s examples skip.

        Each lint code a fenced snippet cannot satisfy, with the reason;
        a reason left out fails the run, as any exemption without one
        does.
        """
        ...

    def configured(self, skill: Skill) -> Mapping[tuple[str, str], str]:
        """Return each lint `skill`'s shipped config sets one by one.

        As a `Decided by tools` row names it — its tool, then the lint —
        and the level it is set to, as a row states one. A group, or a
        selection of everything, sets nothing one by one, and a compiler
        ships no configuration. A row is owed to each set at a level
        that fails a run.
        """
        ...
