"""The shipped lint table and the one the examples are verified against.

They must be the same table: a reader who copies the shipped one has to
get the lints the examples pass under, each at the level its rule names.
"""

import tomllib
lazy from collections.abc import Iterator

from agent_skill.checks import check, per_skill
from agent_skill.lang.rust import CARGO, CLIPPY, lint_table
from agent_skill.report import Finding, Level, declare, fail
lazy from agent_skill.model import Skill

# The branches a finding of this check comes from.
UNVERIFIED = declare("lints", "unverified", Level.FAIL)
UNSHIPPED = declare("lints", "unshipped", Level.FAIL)
LEVEL = declare("lints", "level", Level.FAIL)
CLIPPY_CONFIG = declare("lints", "clippy_config", Level.FAIL)


@check("lints", "the shipped lint table equals the verified one")
@per_skill
def lints(skill: Skill) -> Iterator[Finding]:
    """Yield how the shipped lint tables differ from those verified."""
    manifest = skill.root / CARGO
    crate = skill.profile.crate
    if crate is None or not manifest.exists():
        return
    shipped = lint_table(manifest.read_text(), "workspace.")
    verified = {f"{s}.{k}": v for s, t in crate.lints.items() for k, v in t.items()}

    where = skill.at(CARGO)
    for key in sorted(set(shipped) - set(verified) - crate.unverifiable):
        yield fail(f"ships `{key}` that nothing verifies", where, UNVERIFIED)
    for key in sorted(set(verified) - set(shipped)):
        yield fail(
            f"the verified crate has `{key}` the shipped asset does not",
            where,
            UNSHIPPED,
        )
    for key in sorted(set(shipped) & set(verified)):
        if shipped[key] != verified[key]:
            yield fail(
                f"`{key}` is {shipped[key]} in the asset, "
                f"{verified[key]} in the verified crate",
                where,
                LEVEL,
            )

    # clippy's own configuration: the same two tables, compared the same
    # way.
    asset = skill.asset(CLIPPY)
    shipped_clippy = tomllib.loads(asset.read_text()) if asset.exists() else {}
    if shipped_clippy != crate.clippy:
        yield fail(
            f"is {shipped_clippy} and the verified crate's is {crate.clippy}",
            skill.at(CLIPPY),
            CLIPPY_CONFIG,
        )
