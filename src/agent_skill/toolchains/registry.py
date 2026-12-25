"""Every toolchain, and the one a skill's settings name."""

lazy from collections.abc import Callable
lazy from typing import Final

from agent_skill.toolchains import python, rust, zig
lazy from agent_skill.lang import Config

#: Every toolchain there is. One added is given what the others have, or
#: is an error where the driver asks it for what it lacks.
type Toolchain = python.Python | rust.Rust | zig.Zig

#: Every toolchain the harness can verify examples with.
TOOLCHAINS: Final[tuple[Toolchain, ...]] = (
    python.TOOLCHAIN,
    rust.TOOLCHAIN,
    zig.TOOLCHAIN,
)


def toolchain_for(config: Config | None) -> Toolchain | None:
    """Return the toolchain `config` sets up, or None if it has none."""
    match config:
        case python.PythonSnippet():
            return python.TOOLCHAIN
        case rust.RustCrate():
            return rust.TOOLCHAIN
        case zig.ZigBuild():
            return zig.TOOLCHAIN
        case None:
            return None


def needs(tools: Callable[[Toolchain], tuple[str, ...]]) -> tuple[str, ...]:
    """Return what each toolchain asks for, once, as `tools` reads."""
    return tuple(dict.fromkeys(t for tc in TOOLCHAINS for t in tools(tc)))
