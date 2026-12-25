"""The controls of `assets`."""

lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import assets
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    BV,
    PY,
    RS,
    ZS,
    append,
    defect,
    edit,
    remove,
    write,
)
from agent_skill.toolchains import zig
lazy from agent_skill.checks.controls.record import Edited

_RUSTFMT: Final = f"{RS}/assets/rustfmt.toml"


@defect
def _emptied(root: Path, rel: str) -> Edited:
    """Delete every file in one directory."""
    edited: Edited = ()
    for path in sorted((root / rel).iterdir()):
        edited += remove(path.relative_to(root).as_posix())(root)
    return edited


@defect
def _copied(root: Path, source: str, rel: str) -> Edited:
    """Write a second copy of one file."""
    return write(rel, (root / source).read_text())(root)


@defect
def _unended(root: Path, rel: str) -> Edited:
    """Take the final newline off one file."""
    return write(rel, (root / rel).read_text().rstrip("\n"))(root)


CONTROLS: Final = (
    Control(assets.NO_DIRECTORY, remove(f"{RS}/assets")),
    Control(assets.EMPTY, _emptied(f"{RS}/assets")),
    Control(assets.TAB, append(_RUSTFMT, "#\tafter a tab\n")),
    Control(assets.NEWLINE, _unended(_RUSTFMT)),
    Control(assets.TOML, append(_RUSTFMT, "\nbroken = = 1\n")),
    Control(assets.UNREFERENCED, write(f"{RS}/assets/orphan.toml", "x = 1\n")),
    Control(assets.CITES, edit(f"{BV}/assets/ci.yml", "BV-ARCH-01", "BV-ARCH-99")),
    # A distribution named `acme-widget` with its package `acmewidget`:
    # no backend can find the package.
    Control(
        assets.BUILD,
        edit(
            f"{PY}/assets/pyproject.toml", 'name = "acmewidget"', 'name = "acme-widget"'
        ),
    ),
    Control(
        assets.NO_PY_TYPED,
        append(
            f"{PY}/assets/pyproject.toml",
            '\n[tool.uv.build-backend]\nwheel-exclude = ["**/py.typed"]\n',
        ),
    ),
    Control(assets.WORKFLOW_KEY, edit(f"{RS}/assets/ci.yml", "\njobs:\n", "\nwork:\n")),
    Control(assets.ODD_INDENT, append(f"{RS}/assets/ci.yml", "   # three spaces in\n")),
    # A second copy of the anchor's file, which only drifts.
    Control(assets.DELTA_UNCHANGED, _copied(_RUSTFMT, f"{BV}/assets/rustfmt.toml")),
    Control(
        assets.DELTA_UNNAMED,
        edit(f"{BV}/SKILL.md", "`assets/rustfmt.toml` and ", "and "),
    ),
    Control(
        zig.ASSET_FMT,
        edit(
            f"{ZS}/assets/build.zig",
            'const std = @import("std");',
            'const std  = @import("std");',
        ),
    ),
    Control(
        zig.ASSET_AST,
        edit(
            f"{ZS}/assets/build.zig",
            "    const target = b.standardTargetOptions(.{});\n",
            "    const target = b.standardTargetOptions(.{});\n    const unused = 1;\n",
        ),
    ),
)
