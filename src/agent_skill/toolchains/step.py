"""One command a toolchain runs, and how its run is judged.

What a toolchain runs is its own. Under what policy is stated here,
once, and applied by the driver (`checks.toolchain`) and by `fmt`.
"""

import re
from dataclasses import dataclass, field
lazy from collections.abc import Callable, Iterator, Mapping
lazy from pathlib import Path

from agent_skill.proc import run
from agent_skill.report import fail
lazy from agent_skill.ids import Branch
lazy from agent_skill.proc import Ran
lazy from agent_skill.report import Finding
lazy from agent_skill.toolchains.extraction import Extraction, Unit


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
