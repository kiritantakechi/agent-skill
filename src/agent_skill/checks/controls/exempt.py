"""Why a branch that can fail a run has no control.

Branches share a reason, and each is still listed by name: a branch
added beside them is uncovered until someone decides which it is.
"""

lazy from collections.abc import Mapping
lazy from typing import Final

from agent_skill.checks import assets, pins, toolchain
from agent_skill.checks.controls.record import (
    BESIDE,
    ELSEWHERE,
    EMPTY_CORPUS,
    GONE,
    SILENT,
)
from agent_skill.toolchains import python, rust, zig
lazy from agent_skill.report import Branch

#: What `controls` covers, as its documented row must state it: the
#: rule, not a count, so the row stays true when a check or an exemption
#: is added.
SCOPE: Final = "every branch that can fail a run, except those exempted"

#: Fires on a release upstream newer than the pin: network state the
#: harness does not control, and no edit of the tree makes one exist.
NEWER_RELEASE: Final = (
    "fires on a newer release upstream, which the harness does not control and "
    "no edit of the tree brings about"
)

#: Fires on a tool other than the one installed here.
OTHER_TOOL: Final = (
    "fires on an installed tool that differs from, or behaves otherwise than, the "
    "pinned one; a control edits the tree and cannot install a tool"
)

#: A branch of the two checks that compile and run the examples.
COMPILES: Final = (
    "a branch of `toolchain` or `mutation`, which compile and run every example: "
    "a control would cost a toolchain run, `--fast` runs none on a slow check, "
    "and its documented row exempts both checks"
)

#: A branch of `controls` itself.
MECHANISM: Final = (
    "a branch of `controls`, the mechanism the controls run through; a control "
    "on it would assert that the asserting works by asserting"
)

EXEMPT: Final[Mapping[Branch, str]] = frozendict(
    {
        GONE: MECHANISM,
        SILENT: MECHANISM,
        BESIDE: MECHANISM,
        ELSEWHERE: MECHANISM,
        EMPTY_CORPUS: (
            "it builds an empty skill of its own rather than reading the tree; only an "
            "extractor that invents blocks reaches it, and that is harness code"
        ),
        pins.TOOL_STALE: NEWER_RELEASE,
        rust.RUST_STALE: NEWER_RELEASE,
        rust.LIBRARY_STALE: NEWER_RELEASE,
        python.INTERPRETER_STALE: NEWER_RELEASE,
        pins.TOOL_MISMATCH: OTHER_TOOL,
        rust.RUSTC_DIFFERS: OTHER_TOOL,
        zig.LOCAL_MOVED: OTHER_TOOL,
        zig.PROBE_COMPILES: OTHER_TOOL,
        zig.PROBE_OTHER: OTHER_TOOL,
        assets.NO_WHEEL: (
            "fires on a build backend that reports success and writes no wheel; the "
            "pinned one does not, and a control cannot install another"
        ),
        toolchain.EMPTY: COMPILES,
        toolchain.OUTSIDE: COMPILES,
        toolchain.TIMEOUT: COMPILES,
        toolchain.FAILED: COMPILES,
        toolchain.UNFORMATTED: COMPILES,
        toolchain.UNMUTATED_TIMEOUT: COMPILES,
        toolchain.UNMUTATED: COMPILES,
        toolchain.GONE_LIVE: COMPILES,
    }
)
