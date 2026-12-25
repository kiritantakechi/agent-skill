"""Where the repository keeps what it ships.

The skills are a Claude Code plugin, so they live inside it: a plugin
installed from a marketplace is copied whole, and keeping it in its own
directory keeps the harness, its tests and its specs out of that copy.
Every path below but `CHECKOUT` is relative to the repository root.
"""

from pathlib import Path

#: The checkout this package runs from: `src/agent_skill/` sits two
#: levels below it. The one place the harness finds its own repository
#: rather than the one a tree sits in, which `Tree.repository` names.
#: An installed distribution has no checkout, and nothing named under
#: this path is there.
CHECKOUT = Path(__file__).resolve().parents[2]

#: The plugin this repository publishes: its manifest, and its skills.
PLUGIN = Path("plugins") / "style-standards"

#: Every skill, one directory each.
SKILLS = PLUGIN / "skills"

#: The plugin's behavioral eval suite, as `claude plugin eval` reads it
#: and `agent-skill evals` writes it: a directory per standard, a case
#: per directory under it. Inside the plugin, where the command looks.
EVALS = PLUGIN / "evals"

#: Where each run of the suite writes its results: ignored by git, and
#: left alone by the harness, which neither writes nor compares them.
RESULTS = EVALS / "results"

#: The abstract standard: one file per abstract chapter, and the design
#: questions. Outside the plugin, since no skill reads it: it is the
#: harness's and the authors', and installs with nothing.
ABSTRACT = Path("abstract")

#: The repository's own CI: the workflows GitHub runs on it. Outside the
#: plugin, since they check the repository rather than ship with it.
WORKFLOWS = Path(".github") / "workflows"

#: The documents a person reads about the repository: what it is, how to
#: work on it, and, under `DOCS`, how a standard is written and held.
README = Path("README.md")
CONTRIBUTING = Path("CONTRIBUTING.md")
DOCS = Path("docs")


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
