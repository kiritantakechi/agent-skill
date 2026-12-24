"""Turning a skill's examples back into code a compiler will accept.

The markdown is the source of truth, not a crate kept alongside it:
examples kept in a crate and injected into the markdown leave an orphan
module behind when a block is deleted from the markdown, and no orphan
check can see it. Extracting in this direction makes that state
unreachable.

A toolchain is a pair of maps and the commands between them: `extract`
writes each `verified` block to a file of its own, and `restore` reads
every block back, so `restore ∘ extract` is the identity on block
bodies. What runs in between, and with what policy, is the driver's
(`checks.toolchain`), and `fmt` is `restore ∘ format ∘ extract`: no
toolchain verifies, mutates or formats with code of its own.

Each toolchain's module is also where everything else the harness knows
about that language lives, so no check outside `lang/` names one: how it
is read, which tools decide its `Decided by tools` rows and at which
levels, how its pins are compared, and what it asks of a shipped asset.
A check asks the toolchain the skill's profile names, through
`toolchain_for`.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Protocol
lazy from collections.abc import Callable, Iterable, Iterator, Mapping

from agent_skill.model import Block, located
from agent_skill.proc import run
from agent_skill.report import fail
from agent_skill.text import code_only, strip_comment, unquoted
lazy from agent_skill.ids import Branch, Location, Version
lazy from agent_skill.lang import python, rust, zig
lazy from agent_skill.model import Skill
lazy from agent_skill.proc import Ran
lazy from agent_skill.report import Finding

if TYPE_CHECKING:
    # Not `lazy`: `dataclass` evaluates field annotations as the class
    # is built, and reifying this one then would import `rust`, which
    # imports this package before `Extraction` exists.
    from agent_skill.lang.python import PythonSnippet
    from agent_skill.lang.rust import RustCrate
    from agent_skill.lang.zig import ZigBuild

#: How one skill's examples are built: the toolchain it names, and that
#: toolchain's settings for this skill.
type Config = PythonSnippet | RustCrate | ZigBuild


def no_tests(body: str) -> set[int]:  # noqa: ARG001 — the language marks no test
    """Return no line: the harness reads no test in this language."""
    return set()


@dataclass(frozen=True, slots=True)
class Language:
    """How the harness reads a fence's language: comments, files, tests.

    Declared beside the toolchain that compiles it, because each is a
    fact about the language. Python's comment is `#`, and `//` is floor
    division there; in Rust `'` opens a lifetime rather than a string; a
    Python test is a `def test_*` by indentation and a Zig test a `test`
    block by its braces. A language no toolchain declares is read with
    the defaults.

    The last four fields are the vocabulary of the one grammar a mutant
    is drawn from (`deletable`).
    """

    fence: str
    #: what opens a line comment
    comment: str = "//"
    #: what delimits a string
    quotes: str = '"'
    #: whether a string that opens a body is prose, as Python's
    #: docstrings are
    docstrings: bool = False
    #: what a file of it is named
    suffix: str = ".txt"
    #: body-line indices inside a test, for a rule scoped to test code
    tests: Callable[[str], set[int]] = no_tests
    #: Body-line indices that each hold one whole statement, for a
    #: language whose statements do not end in a terminator; None for
    #: one whose lines are read for `;` (`terminated`).
    statements: Callable[[str], set[int]] | None = None
    #: What opens a statement no mutant deletes: a declaration or a
    #: binding, whose deletion only stops the build; an assertion, which
    #: earns its place on the path the tests do not reach; a brace.
    kept: tuple[str, ...] = ()
    #: What ends a statement whose deletion is an equivalent mutant: no
    #: well-defined run can tell it from the original, so no test can
    #: kill it, and it is no mutant at all.
    equivalent: tuple[str, ...] = ()

    def uncommented(self, line: str) -> str:
        """Return `line` without its comment, as this language says."""
        return strip_comment(line, self.comment, self.quotes)

    def code(self, body: str) -> str:
        """Return `body`, every comment removed, its line count kept."""
        return code_only(body, self.comment, self.quotes)

    def whole(self, body: str) -> set[int]:
        """Return the body-line indices holding a whole statement."""
        if self.statements is not None:
            return self.statements(body)
        return terminated(self, body)


#: Each bracket that closes, and the one it closes.
_CLOSES = {")": "(", "]": "[", "}": "{"}


def terminated(language: Language, body: str) -> set[int]:
    """Return lines ending in `;` whose code leaves no bracket open.

    A whole statement, in a language that ends one with `;`. A line that
    closes what an earlier one opened (`));`) is the tail of a
    statement, and deleting it can only stop the build.
    """
    whole: set[int] = set()
    for i, line in enumerate(body.split("\n")):
        code = language.uncommented(line).strip()
        if code.endswith(";") and _balanced(unquoted(code, language.quotes)):
            whole.add(i)
    return whole


def _balanced(code: str) -> bool:
    """Return whether each bracket `code` opens closes, in order."""
    stack: list[str] = []
    for c in code:
        if c in "([{":
            stack.append(c)
        elif c in _CLOSES and (not stack or stack.pop() != _CLOSES[c]):
            return False
    return not stack


def deletable(language: Language, body: str) -> Iterator[tuple[int, str]]:
    """Yield each line of `body` a mutant deletes, and its statement.

    One grammar for every language, in that language's vocabulary: a
    line holding one whole statement, outside the block's tests, that no
    word the language keeps opens and none it calls equivalent ends.
    """
    lines = body.split("\n")
    for i in sorted(language.whole(body) - language.tests(body)):
        code = language.uncommented(lines[i]).strip()
        if (
            code
            and not code.startswith(language.kept)
            and not code.endswith(language.equivalent)
        ):
            yield i, code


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


@dataclass
class Extraction:
    """A skill's examples, written where a toolchain can build them.

    `root` is the build context every step runs in: the crate a Rust
    module file is compiled in, the directory a Python or Zig file is
    run from.
    """

    root: Path
    skill: Skill
    units: list[Unit] = field(default_factory=list)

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


def first_error(ran: Ran) -> str:
    """Return the line of a failed run's output saying what went wrong.

    The first line that names an error or a formatting diff, else the
    start of the output, and the exit status when there was no output at
    all.
    """
    said = (ran.err or ran.out).strip()
    lines = said.split("\n")
    first = next(
        (ln for ln in lines if ln.lstrip().startswith(("error", "Diff"))), said[:120]
    )
    return first.strip() or f"exited {ran.rc} and said nothing"


@dataclass(frozen=True, slots=True)
class Step:
    """One command a toolchain runs over its extraction.

    Data, so the policy of running one is stated once, in the driver: a
    step that times out or fails is a failure naming the step.
    """

    #: what the step is called in a finding: `clippy`, `tests`
    name: str
    cmd: tuple[str, ...]
    cwd: Path
    timeout: float
    env: Mapping[str, str] = field(default_factory=dict)
    #: The unit the step runs, or None for one over the whole
    #: extraction: a failure it cannot place lies there.
    unit: Unit | None = None
    #: whether the tool prints `file:line:col: message`, so a failure is
    #: placed at each line it names
    diagnostics: bool = False
    #: what the tool said, read from a failed run's output
    said: Callable[[Ran], str] = first_error


def execute(step: Step, timeout: float | None = None) -> Ran:
    """Run `step` in its own time, or in `timeout` when one is given."""
    return run(
        step.cmd,
        cwd=step.cwd,
        timeout=step.timeout if timeout is None else timeout,
        env=step.env,
    )


#: `path:line:col: message`, as a compiler, a linter or a type checker
#: names the line it means.
DIAGNOSTIC = re.compile(r"^(?P<file>[^:\s][^:]*):(?P<line>\d+):\d+:\s*(?P<rest>.+)$")

#: What opens a diagnostic that points at context rather than a defect:
#: the declaration an error refers to, or a suggested fix.
CONTEXT = ("note:", "help:")


def judged(
    step: Step, ran: Ran, ex: Extraction, *, failed: Branch, timeout: Branch
) -> list[Finding]:
    """Judge one run of `step` by the policy every step is held to.

    A step that did not finish in its time is a failure, worded alike in
    every language: nothing was verified, which is not a pass. A step
    that exits 0 in its time passed, whatever it printed. One that
    failed is a failure at each line of a unit the tool names, when it
    names lines, and otherwise one at what the step ran, with what the
    tool said first.
    """
    where = step.unit.where if step.unit is not None else ex.where
    if ran.timed_out:
        return [
            fail(f"{step.name} did not finish in {step.timeout:g}s", where, timeout)
        ]
    if ran.ok:
        return []
    named = list(_named(step, ran, ex, failed)) if step.diagnostics else []
    return named or [fail(f"{step.name}: {step.said(ran)[:120]}", where, failed)]


def _named(step: Step, ran: Ran, ex: Extraction, branch: Branch) -> Iterator[Finding]:
    """Yield each diagnostic `ran` printed, at its markdown line."""
    for line in f"{ran.out}\n{ran.err}".split("\n"):
        m = DIAGNOSTIC.match(line.strip())
        if m is None or m["rest"].startswith(CONTEXT):
            continue
        unit = ex.unit_at(step.cwd / m["file"])
        if unit is not None:
            said = m["rest"].strip()[:120]
            yield fail(
                f"{step.name}: {said}", unit.where_at(int(m["line"]) - 1), branch
            )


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

    ex = Extraction(root, skill)
    seen: Counter[str] = Counter()
    for block in extracted(skill, language):
        stem = Path(block.file).stem.replace("-", "_")
        path = root / f"{stem}_{seen[stem]:03d}{language.suffix}"
        seen[stem] += 1
        path.write_text(block.body)
        ex.units.append(Unit(path, block))
    return ex


def toolchains() -> tuple[Toolchain, ...]:
    """Return every toolchain the harness can verify examples with."""
    return (python.PYTHON_TOOLCHAIN, rust.RUST, zig.ZIG)


def toolchain_for(config: Config | None) -> Toolchain | None:
    """Return the toolchain `config` sets up, or None if it has none."""
    match config:
        case python.PythonSnippet():
            return python.PYTHON_TOOLCHAIN
        case rust.RustCrate():
            return rust.RUST
        case zig.ZigBuild():
            return zig.ZIG
        case None:
            return None


def needs(tools: Callable[[Toolchain], tuple[str, ...]]) -> tuple[str, ...]:
    """Return what each toolchain asks for, once, as `tools` reads."""
    return tuple(dict.fromkeys(t for tc in toolchains() for t in tools(tc)))


def language(fence: str) -> Language:
    """Return the language a fence tag names, or one with defaults."""
    found = (tc.language for tc in toolchains() if tc.language.fence == fence)
    return next(found, Language(fence))


def comments() -> tuple[str, ...]:
    """Return each token opening a line comment in a known language."""
    return tuple(dict.fromkeys(tc.language.comment for tc in toolchains()))
