"""OpenSpec's workflow skills: one copy each, read through a link.

`openspec update` writes each skill under `.agents/skills/`, where any
agent may read it, and links it into `.claude/skills/`. A second copy
would go stale by itself, and a skill with no link would never load.
"""

lazy from typing import Final

from agent_skill.layout import CHECKOUT

SKILLS: Final = CHECKOUT / ".agents" / "skills"
CLAUDE: Final = CHECKOUT / ".claude" / "skills"


def test_claude_code_reads_every_workflow_skill_by_link() -> None:
    skills = {path.parent.name: path.parent for path in SKILLS.glob("*/SKILL.md")}
    assert skills
    assert {path.name: path.resolve() for path in CLAUDE.iterdir()} == skills
    assert all(path.is_symlink() for path in CLAUDE.iterdir())
