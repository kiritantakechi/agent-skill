"""Every block declares what it is exactly once, led by its marker.

A marker spelled across two lines, `// fragment` then `// BAD`, leaves
the tools unable to recognize the illustration blocks they exempt.
"""

import re
lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill.checks.record import check, per_skill
from agent_skill.examples import MARKERS
from agent_skill.lang import comments
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.examples import Block
lazy from agent_skill.model import Skill


def _stray_verdict() -> re.Pattern[str]:
    """Return a verdict on its own line, after any comment token.

    A standard's example is one fence per half, its verdict the marker:
    a `// bad` / `// good` or `// BAD` / `// GOOD` line opening a
    section inside a fence is a leftover.
    """
    opens = "|".join(re.escape(c) for c in comments())
    return re.compile(rf"^(?:{opens}) (GOOD|BAD)( —|:|$)", re.IGNORECASE)


# The branches a finding of this check comes from.
NO_MARKER: Final = Branch("markers", "no_marker", Level.FAIL)
OFF_GRAMMAR: Final = Branch("markers", "off_grammar", Level.FAIL)
UNKNOWN_KIND: Final = Branch("markers", "unknown_kind", Level.FAIL)
VERIFIED_FRAGMENT: Final = Branch("markers", "verified_fragment", Level.FAIL)
REJECTED_TOOL: Final = Branch("markers", "rejected_tool", Level.FAIL)
SECOND_MARKER: Final = Branch("markers", "second_marker", Level.FAIL)


def _leads(words: tuple[str, ...]) -> tuple[str, ...]:
    """Return each word, after each language's comment token.

    Every marked fence takes either token, whatever its tag: a `toml` or
    `bash` block comments with `#`, which no toolchain declares.
    """
    return tuple(f"{c} {m}" for c in comments() for m in words)


@check("markers", "one block, one marker, and the marker leads it")
@per_skill
def markers(skill: Skill) -> Iterator[Finding]:
    """Hold every block's marker to its profile's marker grammar."""
    leads = _leads(MARKERS)
    named = " / ".join(f"`{w}`" for w in MARKERS)
    for lang in skill.profile.all_marked:
        for b in skill.blocks(lang):
            yield from _leading(b, skill, leads, named)
            yield from _second(b, leads)


def _leading(
    b: Block, skill: Skill, leads: tuple[str, ...], named: str
) -> Iterator[Finding]:
    """Yield what is wrong with the marker that opens `b`."""
    where = b.where
    if not b.marker.raw.startswith(leads):
        yield Finding(f"no leading {named} marker", where, NO_MARKER)
    elif not b.marker.valid:
        yield Finding(f"marker off-grammar: `{b.marker.raw[:60]}`", where, OFF_GRAMMAR)
    elif b.marker.kind not in MARKERS:
        # The grammar is deliberately loose; this is where the word is
        # judged.
        yield Finding(
            f"marker `{b.marker.kind}` is not one of {named}", where, UNKNOWN_KIND
        )
    if b.marker.kind == "verified" and "fragment" in b.marker.raw:
        yield Finding("marked both verified and fragment", where, VERIFIED_FRAGMENT)
    if b.marker.kind == "rejected" and b.marker.tool not in skill.profile.tools:
        tools = " / ".join(f"`{t}`" for t in skill.profile.tools) or "no tool"
        yield Finding(
            f"`rejected` must name the tool that rejects it — "
            f"`rejected — <tool>: …`, one of {tools}",
            where,
            REJECTED_TOOL,
        )


def _second(b: Block, leads: tuple[str, ...]) -> Iterator[Finding]:
    """Yield every line in `b`, but its marker, that reads as one."""
    stray = _stray_verdict()
    for j, line in enumerate(b.lines):
        if line == b.marker.raw:
            continue
        if line.startswith(leads) or stray.match(line):
            yield Finding(
                f"a second marker line, `{line[:40]}` — one block, one marker",
                b.where_at(j),
                SECOND_MARKER,
            )
