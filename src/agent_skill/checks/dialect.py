r"""A pattern carrying syntax from a grammar it will not be read in.

`\|` is alternation in the basic regular expressions `grep` reads, and a
literal pipe to `rg`. A pattern that carries it over still compiles and
runs, exits 1 and matches nothing, which in a report is
indistinguishable from a check that found the code clean.

This is decided from the pattern's text, with no corpus and no run,
because a run cannot tell: a decisive pattern is required to match
nothing in the standard's own compliant examples, broken or not.

Only `\|` is refused. `\(` and `\{` are how `rg` spells a literal
parenthesis or brace. A literal pipe is written `[|]`.

A raw newline is the same defect from the other direction: a command
wrapped across a line of the markdown runs here, under `--multiline`,
and exits 2 for a reader running it as printed. It is not this check's
to find. The document model reads a code span as one word, so the Check
is read with the command on one line, and a file holding a wrapped span
is not canonical: `layout` reports it, and `fmt` joins it.
"""

lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill.checks.patterns import COMMAND, QUOTED, check_text
from agent_skill.checks.record import check, per_skill
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.model import Skill

# The branch a finding of this check comes from.
BRE_ALTERNATION: Final = Branch("dialect", "bre_alternation", Level.FAIL)


def outside_brackets(pattern: str, needle: str) -> bool:
    """Return whether `needle` occurs as an operator, not a literal.

    Inside a bracket expression every character stands for itself, and
    `[[:space:]]` closes on its *outer* `]` — a scan that stops at the
    first one reads the rest of the class as pattern text and accuses
    it.
    """
    i, n = 0, len(pattern)
    while i < n:
        if pattern.startswith(needle, i):
            return True
        if pattern[i] == "[":
            j = i + 1
            if j < n and pattern[j] == "^":
                j += 1
            if j < n and pattern[j] == "]":
                j += 1
            while j < n and pattern[j] != "]":
                if pattern[j] == "[" and j + 1 < n and pattern[j + 1] in ":.=":
                    kind = pattern[j + 1]
                    end = pattern.find(kind + "]", j + 2)
                    j = n if end == -1 else end + 2
                    continue
                j += 1
            i = j + 1
            continue
        i += 1 + (pattern[i] == "\\" and i + 1 < n)
    return False


@check("dialect", "a pattern carries no syntax from a grammar it will not be read in")
@per_skill
def dialect(skill: Skill) -> Iterator[Finding]:
    """Check each `rg` pattern a Check ships, as `rg` reads it."""
    for rule in skill.chapter_rules:
        for command in COMMAND.findall(check_text(rule)):
            for quoted in QUOTED.findall(command):
                pattern = quoted[0] or quoted[1]
                if pattern and outside_brackets(pattern, "\\|"):
                    yield Finding(
                        f"{rule.id}: `rg` pattern /{pattern}/ keeps BRE's `\\|`, "
                        "which is a literal pipe here — it matches nothing and "
                        "reports clean. Write `|` for alternation, or `[|]` for a "
                        "literal pipe",
                        skill.at(),
                        BRE_ALTERNATION,
                    )
