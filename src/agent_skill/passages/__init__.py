"""The text every standard shares, kept once.

Every `SKILL.md` carries the same reading procedure, tier table and
marker legend, and copies kept by hand are the same only *nearly*: a
word changed in one, a closing line in three of four, two orders for one
table's columns. Each skill still carries its own copy, because a skill
is installed alone and must read completely without its siblings. The
copy is what the template says, filled in with that skill's values, and
`shared-text` fails when it is not.

A template is markdown. `{name}` is a short value the profile declares
or the skill's own parse supplies. A block that is only `…` is a free
region: the skill writes its own paragraphs there, and the comparison
skips them. Everything else must appear in order, and the template and
the copy are compared as the trees they parse to, so how a paragraph is
filled is never a finding but changing a word is.
"""

from agent_skill.passages.comparison import (
    DIFFERS,
    MISSING,
    STRAY,
    compare,
    copies,
    rewrite,
)
from agent_skill.passages.outline import (
    MAP,
    REVIEW,
    REVIEW_SECTIONS,
    SEVERITIES,
    skill_sections,
    title,
)
from agent_skill.passages.templates import (
    PASSAGES,
    Passage,
    description,
    description_template,
    render,
    slots,
)

__all__ = [
    "DIFFERS",
    "MAP",
    "MISSING",
    "PASSAGES",
    "REVIEW",
    "REVIEW_SECTIONS",
    "SEVERITIES",
    "STRAY",
    "Passage",
    "compare",
    "copies",
    "description",
    "description_template",
    "render",
    "rewrite",
    "skill_sections",
    "slots",
    "title",
]
