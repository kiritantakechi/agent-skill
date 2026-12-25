"""The examples, compiled, run and mutated, by one driver.

`// verified` is a claim about a compiler, so a compiler is what settles
it. Extraction is also the only place that can tell "no defects" from
"no input": an empty crate builds, lints, tests and mutates clean.

A toolchain supplies data and the maps between markdown and files
(`agent_skill.toolchains`); this module is the only code that runs one,
so every language's steps and mutants run through one loop: a timeout is
a failure in each, a surviving mutant is a note in each, a mutant is
reported in the markdown's lines, and every language draws its mutants
with one grammar.
"""

import tempfile
from dataclasses import replace
from enum import Enum
from pathlib import Path
lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill.checks.record import check, per_skill
from agent_skill.lang.record import deletable
from agent_skill.report import Branch, Finding, Level
from agent_skill.toolchains import needs, toolchain_for
from agent_skill.toolchains.step import execute, first_error, judged
lazy from agent_skill.model import Skill
lazy from agent_skill.sections import gone_rows
lazy from agent_skill.toolchains import Toolchain
lazy from agent_skill.toolchains.extraction import Extraction, Unit
lazy from agent_skill.toolchains.step import Step

#: What every toolchain asks `have` for. Each declares it beside its
#: `missing`, because a toolchain's `tool` does not say it — Python's is
#: the interpreter, which is resolved through its venv rather than
#: `PATH`, and its `missing()` asks for `ty` and `ruff` as well.
TOOLCHAINS: Final = needs(lambda tc: tc.needs)

# The branches of `toolchain`. One set for every toolchain, because one
# policy decides them.
MISSING: Final = Branch("toolchain", "missing", Level.UNRUN)
EMPTY: Final = Branch("toolchain", "empty", Level.FAIL)
OUTSIDE: Final = Branch("toolchain", "outside", Level.FAIL)
TIMEOUT: Final = Branch("toolchain", "timeout", Level.FAIL)
FAILED: Final = Branch("toolchain", "failed", Level.FAIL)
UNFORMATTED: Final = Branch("toolchain", "unformatted", Level.FAIL)

# The branches of the migration table's `gone` rows.
GONE_LIVE: Final = Branch("toolchain", "gone_live", Level.FAIL)
GONE_UNPROBED: Final = Branch("toolchain", "gone_unprobed", Level.NOTE)

# The branches of `mutation`.
MUTATION_MISSING: Final = Branch("mutation", "missing", Level.UNRUN)
MUTATION_EMPTY: Final = Branch("mutation", "empty", Level.UNRUN)
UNMUTATED_TIMEOUT: Final = Branch("mutation", "unmutated_timeout", Level.FAIL)
UNMUTATED: Final = Branch("mutation", "unmutated", Level.FAIL)
INCONCLUSIVE: Final = Branch("mutation", "inconclusive", Level.NOTE)
SURVIVOR: Final = Branch("mutation", "survivor", Level.NOTE)


@check(
    "toolchain",
    "every // verified block compiles, and its tests run",
    slow=True,
    needs=TOOLCHAINS,
)
@per_skill
def toolchain(skill: Skill) -> Iterator[Finding]:
    """Compile every `// verified` block, and run the tests it ships."""
    tc = toolchain_for(skill.profile.toolchain)
    if tc is None:
        return
    absent = tc.missing()
    if absent:
        for what in absent:
            yield Finding(
                f"{what}, so nothing verified these examples", skill.at(), MISSING
            )
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        yield from gone(tc, skill, Path(work) / "gone")
        extraction = tc.extract(skill, Path(work) / "out")
        if not extraction:
            yield Finding(
                "no `// verified` block was extracted — is the skill still there?",
                skill.at(),
                EMPTY,
            )
            return
        yield from verify(tc, extraction)


def gone(tc: Toolchain, skill: Skill, out: Path) -> Iterator[Finding]:
    """Yield each migration row marked `gone` that the pin provides.

    A row says the target rejects its old spelling; the toolchain looks
    it up there, or compiles it under the edition its Since names
    (`Toolchain.probe`), so a row naming a live API fails rather than
    sending a reader to rewrite working code. A spelling the toolchain
    can do neither with — a shape, a call — is noted, not passed: the
    row stands unverified, and the note says so.
    """
    out.mkdir(parents=True, exist_ok=True)
    for row, where in gone_rows(skill):
        spelling = row.spelling or ""
        step = tc.probe(skill, spelling, out, row.landed)
        if step is None:
            yield Finding(
                f"`{spelling}` is marked gone, and {tc.name}'s probe cannot look it up "
                "in the pinned release, so nothing verified it",
                where,
                GONE_UNPROBED,
            )
            continue
        ran = execute(step)
        if ran.timed_out:
            yield Finding(
                f"{step.name} did not finish in {step.timeout:g}s", where, TIMEOUT
            )
        elif ran.ok:
            found = ran.out.strip().split("\n")[0][:100]
            yield Finding(
                f"`{spelling}` is marked gone, and the pinned release still provides it"
                + (f": {found}" if found else ""),
                where,
                GONE_LIVE,
            )
        elif ran.rc != 1:
            yield Finding(
                f"{step.name} `{spelling}`: {first_error(ran)[:100]}", where, FAILED
            )


@check(
    "mutation",
    "a shipped test must be able to fail",
    slow=True,
    needs=TOOLCHAINS,
)
@per_skill
def mutation(skill: Skill) -> Iterator[Finding]:
    """Find each statement no shipped test notices being deleted."""
    tc = toolchain_for(skill.profile.toolchain)
    if tc is None:
        return
    # Its own finding rather than a pointer at `toolchain`'s, so that
    # `--only mutation` does not pass having mutated nothing.
    absent = tc.missing()
    if absent:
        for what in absent:
            yield Finding(
                f"{what}, so no shipped test was mutated", skill.at(), MUTATION_MISSING
            )
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        extraction = tc.extract(skill, Path(work) / "out")
        if not extraction:
            # `toolchain` fails the empty extraction; what this check
            # says is that it had nothing to mutate, which is not a
            # mutation run that found every test pinned.
            yield Finding(
                "no `// verified` block was extracted, so no shipped test was mutated",
                skill.at(),
                MUTATION_EMPTY,
            )
            return
        yield from mutate(tc, extraction)


def verify(tc: Toolchain, ex: Extraction) -> Iterator[Finding]:
    """Run each step of `tc` over `ex`, then its formatter.

    A unit's steps stop at its first failure, since a test of a block
    that does not build only reports that again; a step over the whole
    extraction always runs. A block that reaches outside the directory
    it runs in is refused before anything runs it.
    """
    stopped: set[Path] = set()
    for unit in ex.units:
        if tc.outside is not None and tc.outside.search(unit.block.body):
            stopped.add(unit.path)
            c = tc.language.comment
            yield Finding(
                f"a `{c} verified` block may not need the network, the clock, "
                f"or stdin; mark it `{c} fragment`",
                unit.where,
                OUTSIDE,
            )
    for step in tc.steps(ex):
        if step.unit is not None and step.unit.path in stopped:
            continue
        found = judged(step, execute(step), ex, failed=FAILED, timeout=TIMEOUT)
        if found and step.unit is not None:
            stopped.add(step.unit.path)
        yield from found
    yield from _unformatted(tc, ex)


def _unformatted(tc: Toolchain, ex: Extraction) -> Iterator[Finding]:
    """Yield each block its formatter would rewrite.

    The formatter writes the extraction, and `restore` reads it back, so
    a block is judged exactly as `fmt` would rewrite it: at its own
    column, with nothing the extractor wrapped around it.
    """
    step = tc.formatter(ex)
    found = judged(step, execute(step), ex, failed=FAILED, timeout=TIMEOUT)
    if found:
        yield from found
        return
    restored = tc.restore(ex)
    for unit in ex.units:
        if restored[unit.block] != unit.block.body:
            yield Finding(
                f"not `{step.name}` clean — `agent-skill fmt` rewrites it",
                unit.where,
                UNFORMATTED,
            )


class Verdict(Enum):
    """What the tests made of one mutant."""

    KILLED = "killed"
    SURVIVED = "survived"
    INCONCLUSIVE = "inconclusive"


def mutate(tc: Toolchain, ex: Extraction) -> Iterator[Finding]:
    """Check that a shipped test is able to fail.

    Every unit whose block ships a test has each line `deletable` picks
    deleted in turn, and its tests run. The unmutated tests run first,
    once for each command (a crate's tests are one run for all its
    units): a mutant of code whose tests already fail says nothing.

    A survivor is a note, in every language: an illustrative example's
    test pins the case its name describes, and a guard outside that case
    is expected to survive, so which survivor is a test that cannot fail
    is a reader's judgment.
    """
    passed: dict[tuple[tuple[str, ...], Path], bool] = {}
    for unit in ex.units:
        if not tc.language.tests(unit.block.body):
            continue
        step = tc.tests(ex, unit)
        if step is None:
            continue
        key = (step.cmd, step.cwd)
        if key not in passed:
            unmutated = replace(step, name=f"the unmutated {step.name}")
            found = judged(
                unmutated,
                execute(unmutated),
                ex,
                failed=UNMUTATED,
                timeout=UNMUTATED_TIMEOUT,
            )
            passed[key] = not found
            yield from found
        if passed[key]:
            yield from _mutants(tc, unit, step)


def _mutants(tc: Toolchain, unit: Unit, step: Step) -> Iterator[Finding]:
    """Yield each line of `unit` its tests let be deleted unnoticed."""
    original = unit.path.read_text()
    lines = original.split("\n")
    for i, statement in deletable(tc.language, unit.block.body):
        unit.path.write_text("\n".join(lines[:i] + lines[i + 1 :]))
        try:
            verdict = _verdict(step, tc.mutant_timeout)
        finally:
            unit.path.write_text(original)
        if verdict is Verdict.INCONCLUSIVE:
            yield Finding(
                f"`{statement[:44]}` timed out — inconclusive: hung, or slow",
                unit.where_at(i),
                INCONCLUSIVE,
            )
        elif verdict is Verdict.SURVIVED:
            yield Finding(
                f"`{statement[:52]}` can be deleted and every test still passes",
                unit.where_at(i),
                SURVIVOR,
            )


def _verdict(step: Step, timeout: float) -> Verdict:
    """Return killed, survived, or neither: its tests did not finish.

    Deleting a loop increment turns a test into a hang, so a timeout is
    often the tests failing; but a busy machine times out too. Counted
    as killed, the run goes quiet under load and still reports clean.

    A survivor is run twice. Survivors are rare, so a second opinion is
    nearly free, and it is what stands between a transient — a build
    directory a killed run left half-written — and a reported survivor
    the example does not have.
    """
    for _ in range(2):
        ran = execute(step, timeout)
        if ran.timed_out:
            return Verdict.INCONCLUSIVE
        if not ran.ok:
            return Verdict.KILLED
    return Verdict.SURVIVED
