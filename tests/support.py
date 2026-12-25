"""What the tests share: the demo standard, draws, what is bound.

There is one demo, `checks.controls.demo`: a standard of three rules in
normal form, which the controls break one property at a time. `build`
writes it under a test's directory, `edit` and `reparse` read it again,
`repository` lays it out with its delta and its abstract standard, and
`versioned` gives the plugin around it a version.
"""

import importlib
import json
import pkgutil
import random
lazy from pathlib import Path
lazy from typing import Final

import agent_skill
from agent_skill import passages
from agent_skill.checks.controls import demo
from agent_skill.layout import CLAUDE_MANIFEST, PLUGIN, SKILLS
from agent_skill.model import Skill, Tree
lazy from agent_skill.profiles import Profile

#: The demo's profile: a standard verified against Demo 1.2.3.
DEMO: Final = demo.PROFILE


def build(root: Path, profile: Profile | None = None) -> Skill:
    """Write the demo under `root/demo-style` and return it parsed.

    Read with `profile` when one is given, and its shared passages
    filled for it, as `fmt` would fill them: a fence's comment, the
    target the title names.
    """
    demo.build(root)
    skill = Skill(root / DEMO.name, profile or DEMO)
    if profile is not None:
        passages.rewrite(skill)
    return reparse(skill)


def reparse(skill: Skill) -> Skill:
    """Return the same skill read again, after a test edited it."""
    return Skill(skill.root, skill.profile)


def edit(skill: Skill, rel: str, old: str, new: str) -> Skill:
    """Return `skill`, the first `old` in `rel` replaced, read again."""
    path = skill.root / rel
    text = path.read_text()
    assert old in text, f"{rel}: {old!r} not found"
    path.write_text(text.replace(old, new, 1))
    return reparse(skill)


def repository(root: Path) -> Tree:
    """Lay out the demo, its delta and the demo abstract standard.

    The skills go where a plugin keeps them under `root`, and the
    abstract standard at the root, so a check that reads what sits
    beside the skills finds it. Each standard is read with its own
    profile.
    """
    skills = root / SKILLS
    skills.mkdir(parents=True)
    demo.build(skills)
    demo.build_delta(skills)
    demo.build_abstract(root)
    return Tree.of(Skill(skills / name, p) for name, p in demo.PROFILES.items())


def versioned(repo: Path, version: str) -> None:
    """Write the manifest that states the version the plugin is at."""
    manifest = repo / PLUGIN / CLAUDE_MANIFEST
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"version": version}))


def seeded(seed: int) -> random.Random:
    """Return a generator that draws the same cases on every run."""
    return random.Random(seed)  # noqa: S311 — reproducible test cases, not secrets


def snapshot(root: Path) -> dict[Path, bytes]:
    """Return every file under `root`, by its path."""
    return {p: p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def bound[T](kind: type[T]) -> list[T]:
    """Return each `kind` some module of the harness binds, once.

    Every module is imported, so what is returned is every one there is:
    a value two modules share is one, and two equal values are two.
    """
    modules = [
        importlib.import_module(info.name)
        for info in pkgutil.walk_packages(agent_skill.__path__, "agent_skill.")
        if info.name != "agent_skill.__main__"
    ]
    values = {id(v): v for module in modules for v in vars(module).values()}
    return [v for v in values.values() if isinstance(v, kind)]
