"""Negative controls, run.

"Every check carries a negative control" is a claim, and verified by
hand when each check is written it holds only until the next change —
the same shape as the defects the checks exist to catch. A check that
cannot fail looks exactly like a check that passes.

A control is named for one branch of one check: it copies the
repository, injects one defect, and asserts that this branch reports a
failure. Another branch of the same check reporting it does not count,
since the branch the control exists for could then be deleted with the
control still passing. A control that stops firing is itself a failure,
and so is a fixture whose anchor text has drifted out of the skill.

The controls of a check are the module here named after it, in the order
the check declares its branches. A branch with no control is in
`exempt`, with the reason.
"""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
lazy from collections.abc import Iterator, Sequence

from agent_skill.checks import check
from agent_skill.checks.controls import (
    anatomy,
    assets,
    citations,
    concepts,
    conventions,
    crossref,
    dialect,
    documented,
    evals,
    frontmatter,
    layout,
    lints,
    markers,
    pins,
    plugin,
    prose,
    self_application,
    sensitivity,
    shared_text,
    skeleton,
    spelling,
)
from agent_skill.checks.controls.exempt import EXEMPT, NEWER_RELEASE, SCOPE
from agent_skill.checks.controls.record import (
    BESIDE,
    ELSEWHERE,
    EMPTY_CORPUS,
    GONE,
    SILENT,
    UNEXERCISED,
    Control,
)
from agent_skill.checks.controls.scratch import FixtureGoneError, throwaway_tree
from agent_skill.ids import Location
from agent_skill.layout import SKILLS, root_of
from agent_skill.report import fail, unrun
lazy from agent_skill.checks import Check, by_name
lazy from agent_skill.lang import toolchain_for
lazy from agent_skill.model import SKILL_MD, Skill, Tree, discover
lazy from agent_skill.profiles import PROFILES
lazy from agent_skill.report import Finding, Result

#: The controls of each check, by the module named after it.
MODULES = (
    anatomy,
    assets,
    citations,
    concepts,
    conventions,
    crossref,
    dialect,
    documented,
    evals,
    frontmatter,
    layout,
    lints,
    markers,
    pins,
    plugin,
    prose,
    self_application,
    sensitivity,
    shared_text,
    skeleton,
    spelling,
)

CONTROLS: tuple[Control, ...] = tuple(
    control for module in MODULES for control in module.CONTROLS
)


@check(
    "controls",
    "each branch that can fail a run still fails on its own defect",
    covers=SCOPE,
)
def controls(tree: Tree, *, fast: bool = False) -> Iterator[Finding]:
    """Yield a finding for each control not firing as its branch.

    Nothing when they all do. A control on a slow check compiles and
    runs every example, the exact cost `--fast` exists to avoid, so a
    `fast` run leaves those out.
    """
    if (source := tree.directory) is None:
        return
    chosen = [c for c in CONTROLS if not (fast and target_of(c).slow)]
    yield from exercise_all(chosen, source)
    yield from _empty_corpus()


def exercise_all(chosen: Sequence[Control], source: Path) -> Iterator[Finding]:
    """Yield what `controls` says of each of `chosen`, in order.

    The one pool, which the `controls` check and the test suite both
    call: each control runs over its own copy of the tree, so nothing
    they share is written.
    """
    with ThreadPoolExecutor() as pool:
        for found in pool.map(partial(exercise, source=source), chosen):
            yield from found


def exercise(control: Control, source: Path) -> list[Finding]:
    """Return what `controls` says of a control: nothing, if it fires.

    `source` is the skills tree to copy. A per-skill check reads only
    the skills the injection landed in: what it finds in the others it
    found before the injection too. `Check.run` decides which checks
    those are, from how the check was written. An edit beside the skills
    names none, and the check reads every skill.
    """
    target = target_of(control)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        copy = throwaway_tree(source, Path(tmp))
        try:
            edited = control.inject(root_of(copy))
        except FixtureGoneError as e:
            said = f"{control.branch}: cannot be injected any more — {e}"
            return [fail(said, Location(), GONE)]
        tree = Tree.of(
            Skill(s.root, control.profiles.get(s.name)) for s in discover(copy)
        )
        names = {s.name for s in tree}
        about = {
            path.relative_to(SKILLS).parts[0]
            for path in map(Path, edited)
            if path.is_relative_to(SKILLS)
        }
        result = target.run(tree, about=about)
    return list(verdict(control, target, result, names & about or names))


def verdict(
    control: Control, target: Check, result: Result, read: set[str]
) -> Iterator[Finding]:
    """Yield what is wrong in how `target` met `control`'s defect.

    `read` names the skills it was reading. A per-skill check reads
    fewer skills under `--skill` and here, which drops only findings no
    one asked for if each finding it makes lies in one of them.
    """
    nowhere = Location()
    fired = {f.branch for f in result.fails}
    if control.branch not in fired:
        yield _silent(control, target, result)
        return
    # A release published upstream fires on every tree, the untouched
    # one included, so on the day it lands it fires beside every control
    # of its check. No injection brought it about, and the check reports
    # it once already.
    upstream = {b for b, why in EXEMPT.items() if why is NEWER_RELEASE}
    allowed = {control.branch, *control.also, *upstream}
    if beside := sorted(str(b) for b in fired - allowed):
        yield fail(
            f"{control.branch}: also fires {', '.join(beside)}, and the control "
            "does not say why the defect reaches it",
            nowhere,
            BESIDE,
        )
    if target.reads_one_skill:
        for f in result.findings:
            if f.where.skill not in read:
                yield fail(
                    f"{control.branch}: `{target.name}` read {sorted(read)} "
                    f"and found `{f}`",
                    nowhere,
                    ELSEWHERE,
                )


def _silent(control: Control, target: Check, result: Result) -> Finding:
    """Say that `control`'s branch did not fire.

    Whether it can is unknown, rather than false, when the check could
    not look: a toolchain is absent. `UNRUN` withholds the pass exactly
    as `FAIL` does.
    """
    if result.unrun:
        return unrun(
            f"{control.branch}: `{target.name}` could not run here, "
            "so the control was not exercised",
            Location(),
            UNEXERCISED,
        )
    instead = ", ".join(sorted({str(f.branch) for f in result.fails})) or "nothing"
    return fail(
        f"{control.branch}: the control no longer fires — "
        f"`{target.name}` reports {instead}",
        Location(),
        SILENT,
    )


def target_of(control: Control) -> Check:
    """Return the check `control`'s branch belongs to.

    Always registered: the bijection test holds every control's branch
    to a declared branch of a registered check.
    """
    target = by_name(control.branch.check)
    if target is None:
        msg = f"{control.branch} names no registered check"
        raise LookupError(msg)
    return target


def _empty_corpus() -> Iterator[Finding]:
    """Check that an empty skill extracts no blocks, in any toolchain.

    Extraction is the only place that can tell "no defects" from "no
    input": an extractor that silently yields nothing makes the whole
    toolchain check report clean. Every profile that names a toolchain
    is exercised, not a hardcoded pair.
    """
    for profile in PROFILES.values():
        tc = toolchain_for(profile.toolchain)
        if tc is None:
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp) / profile.name
            (root / "references").mkdir(parents=True)
            (root / SKILL_MD).write_text("---\nname: x\n---\n")
            if tc.extract(Skill(root), Path(tmp) / "out"):
                yield fail(
                    f"an empty {tc.name} corpus still extracts blocks",
                    Location(),
                    EMPTY_CORPUS,
                )
