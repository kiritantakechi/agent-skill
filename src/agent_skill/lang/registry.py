"""Every language a toolchain compiles, by its fence tag."""

lazy from collections.abc import Mapping
lazy from typing import Final

from agent_skill.lang import python, rust, zig
from agent_skill.lang.python import PythonSnippet
from agent_skill.lang.record import Language
from agent_skill.lang.rust import RustCrate
from agent_skill.lang.zig import ZigBuild

#: How one skill's examples are built: the toolchain it names, and that
#: toolchain's settings for this skill.
type Config = PythonSnippet | RustCrate | ZigBuild

#: Every language a toolchain compiles, by its fence tag.
LANGUAGES: Final[Mapping[str, Language]] = frozendict(
    (known.fence, known) for known in (python.LANGUAGE, rust.LANGUAGE, zig.LANGUAGE)
)


def language(fence: str) -> Language:
    """Return the language a fence tag names, or one with defaults."""
    return LANGUAGES.get(fence) or Language(fence)


def comments() -> tuple[str, ...]:
    """Return each token opening a line comment in a known language."""
    return tuple(dict.fromkeys(known.comment for known in LANGUAGES.values()))
