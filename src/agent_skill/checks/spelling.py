"""English spelled one way: the American one.

A standard whose prose spells a word one way and whose examples' doc
comments spell it the other reads as two authors, and a review finds
only a few before the next edit brings them back. So the prose, the
comments and the docstrings of every standard and every asset are read
here against `spelling`'s table of British forms; the code is not, since
an identifier is spelled as its API spells it.
"""

lazy from collections.abc import Iterator
lazy from pathlib import Path

from agent_skill.checks import check, per_skill
from agent_skill.report import Level, declare, fail
from agent_skill.spelling import british, english, written_in
lazy from agent_skill.ids import Branch
lazy from agent_skill.model import Skill
lazy from agent_skill.report import Finding

# The branches a finding of this check comes from.
BRITISH_DOCUMENT = declare("spelling", "document", Level.FAIL)
BRITISH_ASSET = declare("spelling", "asset", Level.FAIL)


@check("spelling", "prose, comments and docstrings spell English the American way")
@per_skill
def spelling(skill: Skill) -> Iterator[Finding]:
    """Report each British spelling in a document or an asset."""
    for path in skill.markdown:
        yield from _british(skill, path, "markdown", BRITISH_DOCUMENT)
    for path in skill.assets:
        language = written_in(path)
        if language is not None:
            yield from _british(skill, path, language, BRITISH_ASSET)


def _british(
    skill: Skill, path: Path, language: str, branch: Branch
) -> Iterator[Finding]:
    """Yield a finding for each British word in `path`'s English."""
    for number, line in enumerate(english(path.read_text(), language), 1):
        for _, word, fixed in british(line):
            yield fail(
                f"`{word}` is the British spelling; write `{fixed}`",
                skill.at(path, number),
                branch,
            )
