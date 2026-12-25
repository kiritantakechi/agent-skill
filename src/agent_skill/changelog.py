"""The changelog, by version: what a release publishes as its notes."""

from itertools import pairwise
lazy from typing import Final

from agent_skill.doc import Doc, Heading

#: The level a version's heading has: `## 3.0.0`.
_VERSION: Final = 2


def notes(text: str, version: str) -> str | None:
    """Return what the changelog `text` says of `version`, or None.

    Its section as markdown, without the heading: a release states the
    version itself.
    """
    blocks = Doc.parse(text).blocks
    versions = [
        (i, block.text)
        for i, block in enumerate(blocks)
        if isinstance(block, Heading) and block.level == _VERSION
    ]
    for (start, named), (end, _) in pairwise([*versions, (len(blocks), "")]):
        if named == version and end > start + 1:
            return str(Doc(None, blocks[start + 1 : end]))
    return None
