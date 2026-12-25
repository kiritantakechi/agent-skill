"""The examples a pattern is run over, one file each.

Separate from the search: this module says what is searched, `search`
says how.
"""

import bisect
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from weakref import WeakKeyDictionary
lazy from collections.abc import Iterable
lazy from typing import Final

lazy from agent_skill.checks.patterns import Pattern
lazy from agent_skill.ids import Location, RuleId
lazy from agent_skill.lang import language
lazy from agent_skill.layout import located
lazy from agent_skill.model import Skill


@dataclass(frozen=True, slots=True)
class Unit:
    """One example, written as its own file.

    Its own file, and not a region of a shared one, because a multi-line
    pattern matches across whatever it is given: over a concatenated
    corpus, a `try:` in one example pairs with a `finally:` in the next
    and reports a hit neither example contains. A file boundary is the
    only separator a pattern cannot cross — no sentinel line survives
    `(?s).*`.
    """

    chapter: str
    rule: RuleId | None
    raw: list[str]
    code: list[str]
    at: list[int]  #: the line each local line came from, in the chapter
    skill: str | None = None  #: the skill whose markdown holds it


# Not frozen: `add` writes a unit and records it.
@dataclass(slots=True)
class Corpus:
    """Every line a rule's pattern may be run over, and its origin."""

    #: The language the units are written in, which decides what a
    #: comment is: whether a pattern means the comment, and so which
    #: copy it runs over.
    lang: str
    #: the directory the units are written in
    work: Path
    units: list[Unit] = field(default_factory=list)
    #: The global line before each unit's first, so a hit can be
    #: numbered across the corpus without an entry for every line.
    starts: list[int] = field(default_factory=list)
    #: the 0-based global index of each line inside a test
    in_test: set[int] = field(default_factory=set)

    @property
    def raw_dir(self) -> Path:
        """Where each unit is written with its comments."""
        return self.work / "raw"

    @property
    def code_dir(self) -> Path:
        """Where each unit is written without them."""
        return self.work / "code"

    @property
    def blocks(self) -> int:
        """How many examples the corpus holds, one unit each."""
        return len(self.units)

    def add(self, unit: Unit, tests: Iterable[int] = ()) -> None:
        """Write `unit` as the last, `tests` its lines in a test."""
        base = self.starts[-1] + len(self.units[-1].raw) if self.units else 0
        name = f"{len(self.units):04d}{language(self.lang).suffix}"
        for directory, lines in ((self.raw_dir, unit.raw), (self.code_dir, unit.code)):
            directory.mkdir(parents=True, exist_ok=True)
            (directory / name).write_text("\n".join(lines) + "\n")
        self.units.append(unit)
        self.starts.append(base)
        self.in_test |= {base + i for i in tests}

    def origin(self, line: int) -> tuple[Location, str]:
        """Return a global line's origin, and the start of what it says.

        Derived rather than tabulated: a unit already knows its chapter,
        its rule, and which source line each of its lines came from, so
        an array kept in lockstep beside it would be a second record.
        """
        i = bisect.bisect_right(self.starts, line - 1) - 1
        unit = self.units[i]
        local = line - 1 - self.starts[i]
        where = located(unit.skill, unit.chapter, unit.at[local], unit.rule)
        return where, unit.raw[local].strip()[:64]

    def lines_for(self, pattern: Pattern) -> list[str]:
        """Return every line, as `pattern` is searched against it."""
        which = "raw" if pattern.over_comments(self.lang) else "code"
        return [line for unit in self.units for line in getattr(unit, which)]


def _read(skill: Skill, lang: str, work: Path) -> Corpus:
    """Return `skill`'s verified `lang` advice as a corpus in `work`."""
    corpus = Corpus(lang, work)
    read = language(lang)
    for b in skill.advice(lang, verified=True):
        # The marker classifies the block; it is not part of the
        # example.
        raw = ["" if line == b.marker.raw else line for line in b.lines]
        code = [read.uncommented(line) for line in raw]
        at = [b.at(i) for i in range(len(raw))]
        corpus.add(Unit(b.file, b.rule, raw, code, at, b.skill), read.tests(b.body))
    return corpus


#: One corpus per skill as read, because two checks want the same one.
#: Keyed by the `Skill` object, never by its name: `controls` copies the
#: tree, injects a defect, and re-runs a check over the copy, so sharing
#: by name would hand it the unmodified corpus and the control would
#: stop firing while still reporting.
#:
#: Weakly, so a corpus and its directory go when the tree read goes:
#: `controls` reads one tree per control, several at once, and evicting
#: by count would delete a corpus another thread is still searching.
_BUILT: Final[
    WeakKeyDictionary[Skill, dict[str, tuple[Corpus, tempfile.TemporaryDirectory[str]]]]
] = WeakKeyDictionary()
_GUARD: Final = threading.Lock()  # guards: `_BUILT` holds one corpus a language


def corpus_for(skill: Skill, lang: str) -> Corpus:
    """Return the corpus for this skill, built once and shared."""
    with _GUARD:
        found = _BUILT.get(skill, {}).get(lang)
    if found is not None:
        return found[0]
    holder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    built = _read(skill, lang, Path(holder.name))
    with _GUARD:
        return _BUILT.setdefault(skill, {}).setdefault(lang, (built, holder))[0]
