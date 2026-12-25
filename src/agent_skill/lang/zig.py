"""Zig as the harness reads it, and the compiler a skill's examples use.

A block becomes a file of its own, since Zig has no container to put one
in, which is also the stronger claim: this text compiles as written.
"""

import re
from dataclasses import dataclass
lazy from typing import Final

from agent_skill.ids import Pin
from agent_skill.lang.record import Language


def inside_tests(body: str) -> set[int]:
    """Return indices of the lines in a `test` block, by brace depth.

    Several rules are scoped to test bodies ("no `std.debug.print` in a
    test"), and a `const log = std.log.scoped(...)` at container scope
    is not what they hunt. Container scope is order-independent, so a
    `test` may sit anywhere.
    """
    inside: set[int] = set()
    depth, active = 0, False
    for i, line in enumerate(body.split("\n")):
        code = LANGUAGE.uncommented(line)
        if not active and re.match(r"^\s*test\b", code):
            active, depth = True, 0
        if active:
            depth += code.count("{") - code.count("}")
            inside.add(i)
            if depth <= 0 and "}" in code:
                active = False
    return inside


#: A mutant deletes no binding or discard, which Zig refuses to compile
#: unused or missing, and no assertion: a defensive assertion earns its
#: place on the path the tests do *not* reach, and deleting one and
#: staying green is what it is for, not a gap. Nor a store of
#: `undefined`, the poison write zig-style ends every `deinit` with:
#: reading `undefined` is illegal behavior, so the store changes only
#: what an illegal read would see, and no test can kill its deletion.
LANGUAGE: Final = Language(
    "zig",
    suffix=".zig",
    tests=inside_tests,
    kept=(
        *("const ", "var ", "pub const", "pub var", "}", "_ = "),
        *("assert(", "std.debug.assert("),
    ),
    equivalent=(" = undefined;",),
)

#: The Zig release a build uses unless it says otherwise.
ZIG_RELEASE: Final = Pin.parse("zig==0.17.1")


@dataclass(frozen=True, slots=True)
class ZigBuild:
    """How a skill's zig examples are built: the compiler they run on.

    The pin follows this machine's `zig` rather than upstream's newest
    release, so `pins` compares it with `zig version` only: the skill
    moves when the compiler here does.
    """

    compiler: Pin = ZIG_RELEASE

    @property
    def pin(self) -> Pin:
        """The compiler release the examples are verified against."""
        return self.compiler
