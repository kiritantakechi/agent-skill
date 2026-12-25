"""Where the repository keeps what it ships.

The skills are a Claude Code plugin, so they live inside it: a plugin
installed from a marketplace is copied whole, and keeping it in its own
directory keeps the harness, its tests and its specs out of that copy.
Every path below but `CHECKOUT` is relative to the repository root.
"""

from pathlib import Path
lazy from typing import Final

from agent_skill.ids import Location
lazy from agent_skill.ids import RuleId

#: The checkout this package runs from: `src/agent_skill/` sits two
#: levels below it. The one place the harness finds its own repository
#: rather than the one a tree sits in, which `Tree.repository` names.
#: An installed distribution has no checkout, and nothing named under
#: this path is there.
CHECKOUT: Final = Path(__file__).resolve().parents[2]

#: The plugin this repository publishes: its manifest, and its skills.
PLUGIN: Final = Path("plugins") / "style-standards"

#: Where each host reads the plugin's manifest, from the plugin's root.
#: Beside a `.claude-plugin/`, Antigravity's docs give its own folder,
#: which wins over a `plugin.json` at the root.
CLAUDE_MANIFEST: Final = Path(".claude-plugin") / "plugin.json"
ANTIGRAVITY_MANIFEST: Final = Path(".antigravity-plugin") / "plugin.json"

#: Where Claude Code reads the marketplace.
MARKETPLACE: Final = Path(".claude-plugin") / "marketplace.json"

#: Every skill, one directory each.
SKILLS: Final = PLUGIN / "skills"

#: The plugin's behavioral eval suite, as `claude plugin eval` reads it
#: and `agent-skill evals` writes it: a directory per standard, a case
#: per directory under it. Inside the plugin, where the command looks.
EVALS: Final = PLUGIN / "evals"

#: Where each run of the suite writes its results: ignored by git, and
#: left alone by the harness, which neither writes nor compares them.
RESULTS: Final = EVALS / "results"

#: The abstract standard: one file per abstract chapter, and the design
#: questions. Outside the plugin, since no skill reads it: it is the
#: harness's and the authors', and installs with nothing.
ABSTRACT: Final = Path("abstract")

#: The repository's own CI: the workflows GitHub runs on it. Outside the
#: plugin, since they check the repository rather than ship with it.
WORKFLOWS: Final = Path(".github") / "workflows"

#: The documents a person reads about the repository: what it is, how to
#: work on it, and, under `DOCS`, how a standard is written and held.
README: Final = Path("README.md")
CONTRIBUTING: Final = Path("CONTRIBUTING.md")
DOCS: Final = Path("docs")

#: What each version changed, for whoever follows the standards. History
#: rather than one of `documents`: an entry cites a rule by the ID it
#: had, which no revision rewrites.
CHANGELOG: Final = Path("CHANGELOG.md")

#: The file every skill is read from first.
SKILL_MD: Final = "SKILL.md"

#: The directory a skill keeps its chapters in.
REFERENCES: Final = "references"


def documents(root: Path) -> list[Path]:
    """Return the documents at the repository `root`, README first."""
    named = (root / README, root / CONTRIBUTING, *sorted((root / DOCS).glob("*.md")))
    return [path for path in named if path.is_file()]


def root_of(skills: Path) -> Path:
    """Return the repository root a skills directory sits in.

    A copy of the tree is laid out the same way, so a check that reads a
    document beside the root reads the copy's, not the original's.
    """
    return skills.parents[len(SKILLS.parts) - 1]


def in_repository(skills: Path) -> bool:
    """Return whether `skills` is a skills directory laid out as ours.

    A test's tree written straight under its temporary directory is not,
    and has no root to read anything beside it from.
    """
    return len(skills.parts) > len(SKILLS.parts) and root_of(skills) / SKILLS == skills


def located(
    skill: str | None,
    document: str = "",
    line: int | None = None,
    rule: RuleId | None = None,
) -> Location:
    """Locate `line` of `document` in `skill`, under `rule`, if known.

    A block or a chapter names its document by file name alone —
    `SKILL.md`, or a chapter's `errors.md` — while a location names a
    file by its path in the skill, so a bare chapter name is put under
    `references/`; a name with a directory in it is already a path.
    """
    file = None
    if document:
        bare = document != SKILL_MD and "/" not in document
        file = f"{REFERENCES}/{document}" if bare else document
    return Location(skill, file, line, rule)
