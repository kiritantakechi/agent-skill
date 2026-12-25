"""The controls of `markers`."""

lazy from typing import Final

from agent_skill.checks import markers
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import BUILD_CONSTANT, CONCURRENCY, ZS, edit
lazy from agent_skill.checks.controls.record import Defect


def _marked(marker: str) -> Defect:
    """Replace the marker of an example of `CONCURRENCY`."""
    verified = f"# verified — GOOD\n{BUILD_CONSTANT}"
    return edit(CONCURRENCY, verified, f"{marker}\n{BUILD_CONSTANT}")


CONTROLS: Final = (
    Control(markers.NO_MARKER, _marked("# does-not-compile — GOOD")),
    Control(markers.OFF_GRAMMAR, _marked("# verified1 — GOOD")),
    Control(markers.UNKNOWN_KIND, _marked("# verifieds — GOOD")),
    Control(markers.VERIFIED_FRAGMENT, _marked("# verified — GOOD: a fragment")),
    # `rejected` alone says the block is wrong, and not which tool says
    # so.
    Control(markers.REJECTED_TOOL, _marked("# rejected — the GIL is off")),
    Control(
        markers.SECOND_MARKER,
        edit(
            f"{ZS}/references/naming.md",
            "// fragment — BAD\n",
            "// fragment — BAD\n// GOOD\n",
        ),
    ),
)
