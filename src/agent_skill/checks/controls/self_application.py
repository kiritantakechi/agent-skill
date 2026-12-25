"""The controls of `self-application`."""

import re
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import self_application
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    CONCURRENCY,
    HEADER,
    PUB_FIELD,
    PY,
    RS,
    UNSAFE,
    ZS,
    FixtureGoneError,
    edit,
    retype,
)
from agent_skill.layout import WORKFLOWS
from agent_skill.profiles import python_style
lazy from agent_skill.checks.controls.record import Edited

#: The repository's own workflow.
_CHECK_YML: Final = f"{WORKFLOWS.as_posix()}/check.yml"

#: How the repository's workflow gives uv its version, and the version
#: no release of uv has.
_UV_VERSION: Final = re.compile(r'with: \{ version: "[^"]*" \}')
_NO_UV: Final = 'with: { version: "0.0.0" }'


def _uv_elsewhere(root: Path) -> Edited:
    """Make the repository's workflow set uv up at another version.

    The asset's step otherwise, so it is the same step, moved.
    """
    found = _UV_VERSION.search((root / _CHECK_YML).read_text())
    if found is None:
        raise FixtureGoneError(_CHECK_YML, "a step given uv's version")
    return edit(_CHECK_YML, found[0], _NO_UV)(root)


CONTROLS: Final = (
    Control(self_application.EMPTY, retype(PY, python_style.PROFILE.languages[0])),
    # An exemption quoting words the rule no longer says.
    Control(
        self_application.STALE_EXEMPTION,
        edit(f"{ZS}/references/build.md", "has this block", "carries the guard"),
    ),
    # Its Check unlabeled, so the exemption claims nothing.
    Control(
        self_application.ORPHAN_EXEMPTION,
        edit(
            f"{RS}/references/performance.md",
            "**Check:** look for `Vec::new`, `String::new`",
            "Look for `Vec::new`, `String::new`",
        ),
    ),
    # A Check ending in `| rg -v` still runs its patterns, so one that
    # `rg` rejects is rejected.
    Control(
        self_application.FILTERED_NO_ANSWER,
        edit(
            f"{RS}/references/api.md",
            "`rg -n 'pub use' -g '*.rs' src/ | rg -v",
            "`rg -n 'pub use(' -g '*.rs' src/ | rg -v",
        ),
    ),
    Control(
        self_application.NO_ANSWER,
        edit(CONCURRENCY, "`rg -n 'f_locals' src/`", "`rg -n 'f_locals(' src/`"),
    ),
    # A rule its own pattern would catch.
    Control(self_application.DECIDES, edit(UNSAFE, HEADER, PUB_FIELD)),
    # The repository's workflow moves a step it shares with the asset.
    Control(self_application.DRIFTED_STEP, _uv_elsewhere),
)
