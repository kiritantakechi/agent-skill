"""A superseded pin should say so, not be remembered.

The alternative is a calendar entry: "on 1 September, move the
interpreter pin." That is a note nobody reads, in a place nobody looks,
about a date nobody remembers — and this repository's whole position is
that a check which cannot fail looks exactly like a check that passes.
So the expiry is a check.

It fails rather than notes, because moving a pin is a reviewed event,
and a red build is what causes a review to happen.

The harness's own tool pins are compared here. A skill's pins are its
toolchain's to compare (`Toolchain.pins`): what a release of Rust, of
CPython or of Zig is, and where to ask for the newest, differs for each.
So is every action a workflow names, shipped or run here: by the commit
it runs, with the release that commit is beside it. And a version it
hands an action is a string, since YAML reads `1.100` as the number 1.1.
"""

import re
from functools import partial
lazy from collections.abc import Callable, Iterator
lazy from typing import Final

from agent_skill import workflow
from agent_skill.checks.record import check, per_skill
from agent_skill.harness import HARNESS, pinned, version_mismatch
from agent_skill.ids import Location, Version
from agent_skill.proc import have, run, tool_path
from agent_skill.report import Branch, Finding, Level
from agent_skill.toolchains import needs, toolchain_for
lazy from agent_skill.harness import Tool
lazy from agent_skill.model import Skill, Tree

# The branches a finding of this check comes from. Each toolchain
# declares those its pins report through.
TOOL_ABSENT: Final = Branch("pins", "tool_absent", Level.UNRUN)
TOOL_SILENT: Final = Branch("pins", "tool_silent", Level.UNRUN)
TOOL_MISMATCH: Final = Branch("pins", "tool_mismatch", Level.FAIL)
INDEX_SILENT: Final = Branch("pins", "index_silent", Level.UNRUN)
INDEX_UNREAD: Final = Branch("pins", "index_unread", Level.UNRUN)
INDEX_UNORDERED: Final = Branch("pins", "index_unordered", Level.UNRUN)
TOOL_STALE: Final = Branch("pins", "tool_stale", Level.FAIL)
MOVABLE_ACTION: Final = Branch("pins", "movable_action", Level.FAIL)
UNVERSIONED_ACTION: Final = Branch("pins", "unversioned_action", Level.FAIL)
NUMERIC_VERSION: Final = Branch("pins", "numeric_version", Level.FAIL)


def _tool_pins() -> Iterator[Finding]:
    """Check each tool pin against what runs and the newest release.

    Both directions, because they fail differently. A running version
    that is not the pinned one means every claim about what was verified
    is false. A pin the index has moved past means the claim is still
    true and going stale, and moving it is a reviewed event rather than
    a note nobody reads.
    """
    for tool in HARNESS.tools:
        found = _not_as_pinned(tool.binary) or _superseded(tool)
        if found is not None:
            yield found


def _not_as_pinned(tool: str) -> Finding | None:
    """Return why `tool` is not known to run at its pin, or None."""
    where = HARNESS.where
    if not have(tool) or (located := tool_path(tool)) is None:
        return Finding(
            f"`{tool}` is not available, so its pin was not verified",
            where,
            TOOL_ABSENT,
        )
    answered = run([located, "--version"], timeout=30)
    if not answered.ok:
        return Finding(f"`{tool}` did not answer `--version`", where, TOOL_SILENT)
    if complaint := version_mismatch(tool, answered.out):
        return Finding(complaint, where, TOOL_MISMATCH)
    return None


def _superseded(tool: Tool) -> Finding | None:
    """Return why the pin of `tool` is not known newest, or None.

    No environment is involved: resolving a bare requirement asks the
    index what the newest release is and installs nothing.
    """
    where, package = HARNESS.where, tool.package
    resolved = run(
        ["uv", "pip", "compile", "-", "--no-header", "--quiet"],
        timeout=120,
        stdin=package,
    )
    if not resolved.ok or not resolved.out.strip():
        return Finding(
            f"the index did not answer for `{package}`, so its pin was not compared",
            where,
            INDEX_SILENT,
        )
    found = re.search(
        rf"^{re.escape(package)}==(\S+)", resolved.out, re.MULTILINE | re.IGNORECASE
    )
    if not found:
        return Finding(
            f"could not read a version for `{package}` from the index",
            where,
            INDEX_UNREAD,
        )
    newest = found[1]
    pin = pinned(tool.binary)
    pinned_at = str(pin.version) if pin else ""
    here, there = Version.released(pinned_at), Version.released(newest)
    if here is None or there is None:
        return Finding(
            f"`{package}` was not compared: "
            f"{(newest if there is None else pinned_at)!r} is not a version "
            "this can order, and a release it cannot order is not one it "
            "has ruled out",
            where,
            INDEX_UNORDERED,
        )
    if there > here:
        return Finding(
            f"`{tool.binary}` is pinned to {pinned_at} and {newest} is available — "
            f"move the pin in `{HARNESS.declared_in}`, re-run the suite, and read "
            "what moved before trusting it",
            where,
            TOOL_STALE,
        )
    return None


@check(
    "pins",
    "a superseded pin is a finding, not a diary entry",
    needs=tuple(
        dict.fromkeys(("uv", *HARNESS.binaries, *needs(lambda tc: tc.pins_with)))
    ),
)
def pins(tree: Tree) -> Iterator[Finding]:
    """Check each skill's pins and the harness's against what runs.

    The harness's tool pins are asked once, when a skill verified with
    those tools is read; they pin the repository rather than a skill, so
    their findings lie in no skill, as a finding in the repository's own
    workflow does.
    """
    yield from per_skill(_skill_pins)(tree)
    yield from _actions(tree)
    if any(set(_verifies_with(skill)) & set(HARNESS.binaries) for skill in tree):
        yield from _tool_pins()


def _actions(tree: Tree) -> Iterator[Finding]:
    """Check each action and version a workflow names, shipped or run.

    The workflows a skill ships in `assets/`, and the repository's own.
    A tag or a branch can be moved after review, and the commit it names
    moves with it; a commit with no release beside it leaves a reader
    unable to tell what a bump moves from. A `uses:` kept as a comment
    counts, since enabling it copies it as it stands.

    A local action (`./…`) and a `docker://` image are out of scope: the
    first is the repository's own code, at the commit being run, and the
    second names an image rather than a repository's release.
    """
    for skill in tree:
        for path in workflow.shipped(skill.assets):
            yield from _actions_in(path.read_text(), partial(skill.at, path))
    if (root := tree.repository) is None:
        return
    for path in workflow.run_by(root):
        rel = path.relative_to(root).as_posix()
        yield from _actions_in(
            path.read_text(), lambda line, rel=rel: Location(file=rel, line=line)
        )


def _actions_in(text: str, at: Callable[..., Location]) -> Iterator[Finding]:
    """Yield what a workflow names loosely: an action, or a version.

    Each `uses:` not named by commit and release, and each version that
    reaches its action as a number. `at` locates a line of the workflow.
    """
    for line, value in workflow.decimals(text):
        yield Finding(
            f"`{value}` is a number to YAML, which drops a trailing zero, so "
            f'`1.100` installs 1.1; quote it (`"{value}"`)',
            at(line=line),
            NUMERIC_VERSION,
        )
    for uses in workflow.uses(text):
        if not uses.third_party:
            continue
        if not uses.commit:
            yield Finding(
                f"`uses: {uses.named}` names the action by a ref that can be moved "
                "after review; name the commit, all 40 hexadecimal digits, with its "
                "release in a comment",
                at(line=uses.line),
                MOVABLE_ACTION,
            )
        elif not uses.comment:
            yield Finding(
                f"`uses: {uses.named}` names a commit and not the release it is; "
                "give the release in a comment after it (`# v7.0.1`), or the branch "
                "it was taken from for an action that publishes none",
                at(line=uses.line),
                UNVERSIONED_ACTION,
            )


def _skill_pins(skill: Skill) -> Iterator[Finding]:
    """Check one skill's pins, as its toolchain compares them."""
    if (toolchain := toolchain_for(skill.profile.toolchain)) is not None:
        yield from toolchain.pins(skill)


def _verifies_with(skill: Skill) -> tuple[str, ...]:
    """Return the tools `skill`'s examples are verified with, if any."""
    toolchain = toolchain_for(skill.profile.toolchain)
    return toolchain.needs if toolchain is not None else ()
