"""Every check, by its name."""

lazy from collections.abc import Mapping
lazy from typing import Final

from agent_skill.checks import (
    anatomy,
    assets,
    citations,
    concepts,
    controls,
    conventions,
    crossref,
    dialect,
    documented,
    evals,
    frontmatter,
    layout,
    lints,
    markers,
    pins,
    plugin,
    prose,
    self_application,
    sensitivity,
    shared_text,
    skeleton,
    spelling,
    toolchain,
)
lazy from agent_skill.checks.record import Check

#: Every check there is, in the order a run reports them.
CHECKS: Final[Mapping[str, Check]] = frozendict(
    (check.name, check)
    for check in (
        anatomy.anatomy,
        assets.assets,
        citations.citations,
        concepts.concepts,
        controls.controls,
        conventions.conventions,
        crossref.crossref,
        dialect.dialect,
        documented.documented,
        evals.evals,
        frontmatter.frontmatter,
        layout.layout,
        lints.lints,
        markers.markers,
        pins.pins,
        plugin.plugin,
        prose.prose,
        self_application.self_application,
        sensitivity.sensitivity,
        shared_text.shared_text,
        skeleton.skeleton,
        spelling.spelling,
        toolchain.toolchain,
        toolchain.mutation,
    )
)
