"""The controls of `pins`."""

import re
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import pins
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import PY, RS, FixtureGoneError, edit
from agent_skill.harness import pinned
from agent_skill.lang.python import INTERPRETER
from agent_skill.lang.rust import RUST_RELEASE
from agent_skill.toolchains import python
lazy from agent_skill.checks.controls.record import Edited

_PYPROJECT: Final = f"{PY}/assets/pyproject.toml"

# The workflow each standard ships.
_PY_CI: Final = f"{PY}/assets/ci.yml"
_RS_CI: Final = f"{RS}/assets/ci.yml"

#: A `uses:` naming its action's commit, then the release it is; the
#: line's lead is what comes before the key: a step's `- `, and a `#`
#: when the line is commented out.
_PINNED: Final = re.compile(
    r"^(?P<lead>[ #-]*)uses: (?P<action>\S+)@(?P<commit>[0-9a-f]{40}) +# "
    r"(?P<release>\S+)$",
    re.MULTILINE,
)


def _pinned_use(root: Path, rel: str, *, kept: bool = False) -> re.Match[str]:
    """Return the first `uses:` of `rel` naming a commit and release.

    The first on a commented-out line, when `kept`.
    """
    found = _PINNED.finditer((root / rel).read_text())
    first = next((m for m in found if ("#" in m["lead"]) == kept), None)
    if first is None:
        raise FixtureGoneError(rel, "a `uses:` naming a commit and its release")
    return first


def _by_tag(root: Path) -> Edited:
    """Name python-style's first action by the release it was.

    `actions/checkout@v7.0.1`: a tag, which can be moved after review.
    """
    found = _pinned_use(root, _PY_CI)
    named = f"{found['lead']}uses: {found['action']}@{found['release']}"
    return edit(_PY_CI, found[0], named)(root)


def _no_release(root: Path) -> Edited:
    """Drop the release from rust-style's commented-out first action.

    Whoever enables the job copies the line as it stands, so a `uses:`
    commented out is held as one that runs.
    """
    found = _pinned_use(root, _RS_CI, kept=True)
    named = f"{found['lead']}uses: {found['action']}@{found['commit']}"
    return edit(_RS_CI, found[0], named)(root)


def _old_backend(root: Path) -> Edited:
    """Leave the template's `uv_build` range behind the uv of its CI."""
    found = python.BACKEND.search((root / _PYPROJECT).read_text())
    if found is None:
        raise FixtureGoneError(_PYPROJECT, "a range of `uv_build`")
    return edit(_PYPROJECT, found[0], "uv_build>=0.1.0,<0.2")(root)


def _no_uv_interpreter(root: Path) -> Edited:
    """Remove every `uv python install` from the workflow.

    Comparing only the lines that are there would pass a workflow with
    none, running whatever the runner has.
    """
    line = f"uv python install {INTERPRETER}"
    count = (root / _PY_CI).read_text().count(line)
    return edit(_PY_CI, line, "python --version", max(count, 1))(root)


CONTROLS: Final = (
    Control(python.WORKFLOW_NONE, _no_uv_interpreter),
    Control(
        python.WORKFLOW_OTHER,
        edit(_PY_CI, f"uv python install {INTERPRETER}", "uv python install 3.15t"),
    ),
    # The reader installs what the asset says; the harness verified
    # against what pyproject says. A silent disagreement hands them a
    # different build.
    Control(
        python.PROJECT_PIN,
        edit(
            _PYPROJECT, f'typecheck = ["{pinned("ty")}"]', 'typecheck = ["ty==0.0.60"]'
        ),
    ),
    # A floor is compared as an `==` is: left alone, it would hand the
    # reader any build at all and pass.
    Control(
        python.PROJECT_INEXACT,
        edit(_PYPROJECT, f'"{pinned("ty")}"', '"ty>=0.0.60"'),
        also={
            python.COOLDOWN_EXEMPT: (
                "a pin loosened to a floor is no longer exact, so the name the "
                "template exempts from the cooldown now floats"
            )
        },
    ),
    Control(
        python.COOLDOWN_MISSING, edit(_PYPROJECT, 'exclude-newer = "7 days"\n', "")
    ),
    # An exact pin left waiting out the week it was reviewed past.
    Control(python.COOLDOWN_EXEMPT, edit(_PYPROJECT, ", ty = false }", " }")),
    Control(python.BACKEND_RANGE, _old_backend),
    # An action named by a tag runs whatever the tag names by then; one
    # named by a bare commit says nothing of the release a bump leaves.
    Control(pins.MOVABLE_ACTION, _by_tag),
    Control(pins.UNVERSIONED_ACTION, _no_release),
    Control(
        pins.NUMERIC_VERSION,
        edit(
            _RS_CI,
            f'toolchain: "{RUST_RELEASE.version}"',
            f"toolchain: {RUST_RELEASE.version}",
        ),
    ),
)
