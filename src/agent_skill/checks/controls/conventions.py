"""The controls of `conventions`: each profile's own rules."""

lazy from typing import Final

from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    BUILD_CONSTANT,
    BV,
    CONCURRENCY,
    DATA,
    HEADER,
    PUB_FIELD,
    UNSAFE,
    ZS,
    edit,
)
from agent_skill.profiles import bevy_style, python_style, rust_style, zig_style

#: A line of a GOOD example in `DATA` with no comment in the three above
#: it.
_SIZED: Final = "    assert(@sizeOf(Record) == 16);\n"

#: The derive a Bevy system set carries.
_SYSTEM_SET: Final = "#[derive(SystemSet, Debug, Clone, Copy, PartialEq, Eq, Hash)]"

CONTROLS: Final = (
    Control(
        bevy_style.COMPONENT_DERIVE,
        edit(
            f"{BV}/references/ecs.md",
            "#[derive(Component, Debug, Clone, Copy, PartialEq, Reflect)]",
            "#[derive(Component, Clone, Copy, PartialEq, Reflect)]",
        ),
    ),
    # The derive kept: without it the component also lacks a derive,
    # which is the branch below.
    Control(
        bevy_style.COMPONENT_REFLECT,
        edit(
            f"{BV}/references/scheduling.md",
            "#[derive(Component, Debug, Reflect)]\n#[reflect(Component)]\n"
            "struct Velocity",
            "#[derive(Component, Debug, Reflect)]\nstruct Velocity",
        ),
    ),
    Control(
        bevy_style.PRIVATE_FIELD,
        edit(
            f"{BV}/references/scheduling.md",
            "struct Velocity(pub Vec3);",
            "struct Velocity(Vec3);",
        ),
    ),
    Control(
        bevy_style.PLUGIN_SUFFIX,
        edit(
            f"{BV}/references/architecture.md",
            "impl Plugin for CombatPlugin {",
            "impl Plugin for Combat {",
        ),
    ),
    Control(
        bevy_style.PLUGIN_DERIVE,
        edit(
            f"{BV}/references/architecture.md",
            "#[derive(Debug, Default)]\npub struct DecayPlugin;",
            "#[derive(Debug)]\npub struct DecayPlugin;",
        ),
    ),
    Control(
        bevy_style.SET_SUFFIX,
        edit(
            f"{BV}/references/scheduling.md",
            f"{_SYSTEM_SET}\npub enum CombatSystems {{",
            f"{_SYSTEM_SET}\npub enum Combat {{",
        ),
    ),
    Control(
        python_style.FUTURE,
        edit(
            CONCURRENCY,
            BUILD_CONSTANT,
            "from __future__ import annotations\n\n" + BUILD_CONSTANT,
        ),
    ),
    Control(
        python_style.AUGMENTED,
        edit(CONCURRENCY, BUILD_CONSTANT, "self.hits += 1\n" + BUILD_CONSTANT),
    ),
    Control(
        python_style.META_DOC,
        edit(
            CONCURRENCY,
            BUILD_CONSTANT,
            '"""This example shows the build."""\n' + BUILD_CONSTANT,
        ),
    ),
    Control(
        rust_style.BOOL_PARAMETER,
        edit(
            UNSAFE,
            HEADER,
            HEADER + "\nimpl Header {\n    pub fn toggle(&mut self, on: bool) {}\n}\n",
        ),
    ),
    # A pub field on a non-repr(C) type.
    Control(rust_style.PUBLIC_FIELD, edit(UNSAFE, HEADER, PUB_FIELD)),
    Control(
        rust_style.TUPLE_FIELD,
        edit(UNSAFE, HEADER, HEADER + "\npub struct Meters(pub u32);\n"),
    ),
    Control(
        rust_style.SETTER,
        edit(
            UNSAFE,
            HEADER,
            HEADER + "\nimpl Cursor {\n"
            "    pub fn offset(mut self, offset: usize) -> Self {\n"
            "        self.offset = offset;\n        self\n    }\n}\n",
        ),
    ),
    Control(
        rust_style.META_DOC,
        edit(
            UNSAFE,
            HEADER,
            HEADER + "\n/// This example shows a marker.\nstruct Shown;\n",
        ),
    ),
    Control(
        rust_style.PUBLIC_MODULE,
        edit(UNSAFE, HEADER, HEADER + "\npub mod raw {\n    pub struct Handle;\n}\n"),
    ),
    # Nothing but `pub use`, so it reads as a namespace; its one name
    # clashes with nothing, so it is a prelude.
    Control(
        rust_style.NAMESPACE,
        edit(
            UNSAFE,
            HEADER,
            HEADER + "\npub mod prelude {\n    pub use crate::Header;\n}\n",
        ),
    ),
    Control(
        rust_style.FREE_ITEM,
        edit(UNSAFE, HEADER, HEADER + "\npub fn header_len() -> usize {\n    4\n}\n"),
    ),
    Control(
        zig_style.CATCH,
        edit(DATA, _SIZED, f"{_SIZED}    _ = parse() catch unreachable;\n"),
    ),
    # `.?` in a GOOD example.
    Control(
        zig_style.UNWRAP,
        edit(
            DATA,
            '// verified — GOOD\nconst std = @import("std");',
            '// verified — GOOD\nconst std = @import("std");\n'
            "const injected: u8 = (@as(?u8, 3)).?;",
        ),
    ),
    Control(
        zig_style.AS_WRAPPER,
        edit(
            DATA,
            _SIZED,
            f"{_SIZED}    try std.testing.expectEqual(@as(u8, 3), size);\n",
        ),
    ),
    Control(
        zig_style.META_DOC,
        edit(DATA, _SIZED, f"{_SIZED}    /// This example shows a record.\n"),
    ),
    # `builtin` imported below `std`.
    Control(
        zig_style.IMPORT_ORDER,
        edit(
            f"{ZS}/references/interop.md",
            'const builtin = @import("builtin");\nconst std = @import("std");\n'
            "const assert = std.debug.assert;",
            'const std = @import("std");\nconst builtin = @import("builtin");\n'
            "const assert = std.debug.assert;",
        ),
    ),
)
