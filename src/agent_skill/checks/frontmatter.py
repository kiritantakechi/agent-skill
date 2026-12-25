"""The block Claude Code reads before anything else."""

import re
lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill import passages
from agent_skill.checks.record import check, per_skill
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.model import Skill

ALLOWED: Final = frozenset(
    {
        "name",
        "description",
        "license",
        "allowed-tools",
        "metadata",
        "compatibility",
    }
)

# The branches a finding of this check comes from.
MISSING: Final = Branch("frontmatter", "missing", Level.FAIL)
EXTRA_KEYS: Final = Branch("frontmatter", "extra_keys", Level.FAIL)
REQUIRED: Final = Branch("frontmatter", "required", Level.FAIL)
NAME: Final = Branch("frontmatter", "name", Level.FAIL)
FOLDED: Final = Branch("frontmatter", "folded", Level.FAIL)
ANGLE_BRACKET: Final = Branch("frontmatter", "angle_bracket", Level.FAIL)

# The branches of the shared template.
TEMPLATE: Final = Branch("frontmatter", "template", Level.FAIL)
COUNTED: Final = Branch("frontmatter", "counted", Level.FAIL)
BOUNDED: Final = Branch("frontmatter", "bounded", Level.FAIL)

#: A description is this short or shorter: a use case, what triggers it,
#: and a target; well under the specification's 1024 characters.
BOUND: Final = 500

#: A count of rules, as a description states one: `a 262-rule library`.
_COUNT: Final = re.compile(r"\b\d+[- ]rules?\b", re.IGNORECASE)


def described(body: str) -> str | None:
    """Return the description a frontmatter block folds, on one line.

    None when it holds no `>-` folded description, which is the one
    shape every standard's takes.
    """
    # The body ends without a newline, so the last line of a description
    # that is the last key ends at the end of the body.
    block = re.search(r"description: >-\n((?:  .*(?:\n|\Z))+)", body)
    if block is None:
        return None
    return " ".join(line.strip() for line in block.group(1).splitlines())


@check("frontmatter", "the block Claude Code reads first")
@per_skill
def frontmatter(skill: Skill) -> Iterator[Finding]:
    """Report a missing or reshaped field as a finding, not a traceback.

    A malformed frontmatter is reported by the checker, never a crash of
    it. The block is the one the document model reads, as every other
    reader of `SKILL.md` reads it; its keys are YAML's to say.
    """
    where = skill.at()
    body = skill.doc.frontmatter
    if body is None:
        yield Finding("SKILL.md has no frontmatter block", where, MISSING)
        return
    keys = set(re.findall(r"^([a-z-]+):", body, re.MULTILINE))
    if extra := keys - ALLOWED:
        yield Finding(f"non-spec frontmatter keys {sorted(extra)}", where, EXTRA_KEYS)
    for required in ("name", "description"):
        if required not in keys:
            yield Finding(f"frontmatter has no `{required}`", where, REQUIRED)

    name = re.search(r"^name:\s*(\S+)", body, re.MULTILINE)
    if name and name.group(1) != skill.name:
        yield Finding(f"frontmatter name {name.group(1)!r} != directory", where, NAME)

    folded = described(body)
    if "description" in keys and folded is None:
        yield Finding("description is not a `>-` folded block", where, FOLDED)
    desc = folded or ""
    if "<" in desc or ">" in desc:
        yield Finding("angle bracket in description", where, ANGLE_BRACKET)
    yield from _templated(skill, desc)


def _templated(skill: Skill, desc: str) -> Iterator[Finding]:
    """Check that the description fills the shared template.

    The use case first, the artifacts that trigger it, the target
    (`passages/description.md`); no count of rules, which every revision
    changes and which tells a reader nothing; and well under the limit.
    """
    where = skill.at()
    if desc and passages.description(skill).fullmatch(desc) is None:
        yield Finding(
            "description does not fill the shared template "
            f"`{passages.description_template()}`",
            where,
            TEMPLATE,
        )
    if (m := _COUNT.search(desc)) is not None:
        yield Finding(
            f"description counts rules (`{m.group(0)}`); the count changes with every "
            "revision and tells a reader nothing",
            where,
            COUNTED,
        )
    if len(desc) > BOUND:
        yield Finding(f"description {len(desc)} > {BOUND}", where, BOUNDED)
