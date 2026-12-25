"""Every profile this build knows, and the one a skill has."""

lazy from collections.abc import Mapping

from agent_skill.profiles import bevy_style, python_style, rust_style, zig_style
from agent_skill.profiles.record import Profile

#: Every profile this build knows, by its skill's name.
#:
#: A check that needs the roster asks for it rather than restating it:
#: an empty-corpus guard that names two toolchains literally reports
#: clean on a third that silently extracts nothing.
PROFILES: Mapping[str, Profile] = {
    p.name: p
    for p in (
        bevy_style.PROFILE,
        python_style.PROFILE,
        rust_style.PROFILE,
        zig_style.PROFILE,
    )
}


def profile_for(name: str) -> Profile:
    """Return `name`'s profile, or a bare one if it has none."""
    if name in PROFILES:
        return PROFILES[name]
    return Profile(name=name, prefix=_guess_prefix(name))


def _guess_prefix(name: str) -> str:
    """Guess the prefix: `rust-style` -> `RS`.

    Only used for a skill that ships no profile.
    """
    parts = [p for p in name.replace("_", "-").split("-") if p]
    return "".join(p[0] for p in parts[:2]).upper() or "XX"
