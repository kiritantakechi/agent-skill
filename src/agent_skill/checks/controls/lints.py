"""The controls of `lints`."""

lazy from typing import Final

from agent_skill.checks import lints
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import RS, drop_line, edit

_CARGO: Final = f"{RS}/{lints.CARGO}"
_CLIPPY: Final = f"{RS}/{lints.CLIPPY}"

CONTROLS: Final = (
    Control(
        lints.UNVERIFIED,
        edit(
            _CARGO,
            'indexing_slicing = "deny"',
            'indexing_slicing = "deny"\ninjected_lint = "deny"',
        ),
    ),
    Control(lints.UNSHIPPED, drop_line(_CARGO, "indexing_slicing = ")),
    # Shipped lint weaker than the verified one.
    Control(
        lints.LEVEL,
        edit(_CARGO, 'indexing_slicing = "deny"', 'indexing_slicing = "warn"'),
    ),
    Control(
        lints.CLIPPY_CONFIG,
        edit(_CLIPPY, "allow-expect-in-tests = true", "allow-expect-in-tests = false"),
    ),
)
