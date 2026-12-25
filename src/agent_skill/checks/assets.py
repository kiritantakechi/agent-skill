"""The files a skill ships in `assets/`, checked as files.

Assets are the one part of a skill a reader copies verbatim rather than
adapts, so a `build.zig` that does not parse is worse than a wrong
example: it is handed over as ready to use.
"""

import re
import tempfile
import tomllib
import zipfile
from functools import partial
from pathlib import Path
lazy from collections.abc import Callable, Iterator
lazy from typing import Final

from agent_skill.checks.record import check, per_skill
from agent_skill.ids import cited
from agent_skill.proc import have, run
from agent_skill.report import Branch, Finding, Level
from agent_skill.toolchains import TOOLCHAINS, needs
lazy from agent_skill.ids import Location
lazy from agent_skill.model import Skill
lazy from agent_skill.text import Toml

#: A workflow is not YAML we can parse without a dependency, so check
#: the shape a broken one loses first: the top-level keys and the
#: absence of tabs.
WORKFLOW_KEYS: Final = ("name:", "on:", "jobs:")

# The branches a finding of this check comes from. A toolchain that
# reads an asset of its own declares the branches it reports through.
NO_DIRECTORY: Final = Branch("assets", "no_directory", Level.FAIL)
EMPTY: Final = Branch("assets", "empty", Level.FAIL)
TAB: Final = Branch("assets", "tab", Level.FAIL)
NEWLINE: Final = Branch("assets", "newline", Level.FAIL)
TOML: Final = Branch("assets", "toml", Level.FAIL)
UNREFERENCED: Final = Branch("assets", "unreferenced", Level.FAIL)
CITES: Final = Branch("assets", "cites", Level.FAIL)
UV_ABSENT: Final = Branch("assets", "uv_absent", Level.UNRUN)
BUILD: Final = Branch("assets", "build", Level.FAIL)
NO_WHEEL: Final = Branch("assets", "no_wheel", Level.FAIL)
NO_PY_TYPED: Final = Branch("assets", "no_py_typed", Level.FAIL)
WORKFLOW_KEY: Final = Branch("assets", "workflow_key", Level.FAIL)
ODD_INDENT: Final = Branch("assets", "odd_indent", Level.FAIL)
DELTA_UNCHANGED: Final = Branch("assets", "delta_unchanged", Level.FAIL)
DELTA_UNNAMED: Final = Branch("assets", "delta_unnamed", Level.FAIL)


@check(
    "assets",
    "the files a reader copies verbatim",
    needs=("uv", *needs(lambda tc: tc.assets_with)),
)
@per_skill
def assets(skill: Skill) -> Iterator[Finding]:
    """Check each asset: well formed, referenced, citing real rules."""
    directory = skill.root / "assets"
    if not directory.is_dir():
        yield Finding("no assets/ directory", skill.at(), NO_DIRECTORY)
        return
    if not skill.assets:
        yield Finding("assets/ is empty", skill.at(), EMPTY)
        return

    referenced = "\n".join(str(doc) for doc in skill.docs.values())
    for path in skill.assets:
        yield from _asset(skill, path, referenced)
    yield from _delta(skill, referenced)


def _delta(skill: Skill, referenced: str) -> Iterator[Finding]:
    """Check a delta's assets: its anchor's, replaced where it departs.

    So it ships an asset only where its own differs from its anchor's,
    and every one of its anchor's it does not ship is named in its text,
    which is how a reader learns the anchor's file applies. One asset,
    one copy: a delta shipping its anchor's file unchanged holds a
    second copy of a file that will drift from the first.
    """
    anchor = skill.profile.anchor
    theirs = skill.root.parent / anchor / "assets"
    if not anchor or not theirs.is_dir():
        return
    for path in sorted(theirs.iterdir()):
        own = skill.root / "assets" / path.name
        rel = f"assets/{path.name}"
        if own.exists() and _same(own, path):
            yield Finding(
                f"ships {anchor}'s `{rel}` unchanged; the anchor's applies",
                skill.at(own),
                DELTA_UNCHANGED,
            )
        elif not own.exists() and rel not in referenced:
            yield Finding(
                f"applies {anchor}'s `{rel}` and never says so",
                skill.at(),
                DELTA_UNNAMED,
            )


def _same(a: Path, b: Path) -> bool:
    """Return whether `a` equals `b`: as data if TOML, else as text."""
    if a.suffix == ".toml":
        try:
            return tomllib.loads(a.read_text()) == tomllib.loads(b.read_text())
        except tomllib.TOMLDecodeError:
            return False
    return a.read_text() == b.read_text()


def _asset(skill: Skill, path: Path, referenced: str) -> Iterator[Finding]:
    """Check an asset: whitespace, its kind's checks, citations."""
    tag = skill.at(path)
    text = path.read_text()
    if "\t" in text:
        yield Finding("hard tab", tag, TAB)
    if not text.endswith("\n"):
        yield Finding("no trailing newline", tag, NEWLINE)

    yield from _kind(skill, path, text)

    # An asset nobody points at is not part of the skill.
    if f"assets/{path.name}" not in referenced:
        yield Finding("shipped but never referenced from the skill", tag, UNREFERENCED)

    # An asset cites rules to say why it is shaped the way it is, and
    # `_references` reads the chapters and `SKILL.md`, not `assets/`, so
    # those citations are checked here.
    for rid in sorted(set(cited(text, skill.prefix)) - skill.ids):
        yield Finding(f"cites {rid}, which is not a rule", tag, CITES)


def _kind(skill: Skill, path: Path, text: str) -> Iterator[Finding]:
    """Check what one asset's kind asks of it.

    A toolchain reads the assets in its own language; a manifest is
    parsed, and built if it describes a project; a workflow is read for
    its shape.
    """
    tag = skill.at(path)
    for toolchain in TOOLCHAINS:
        if path.suffix in toolchain.asset_suffixes:
            yield from toolchain.asset(path, tag)
    match path.suffix:
        case ".toml":
            try:
                data = tomllib.loads(text)
            except tomllib.TOMLDecodeError as e:
                yield Finding(str(e), tag, TOML)
            else:
                yield from _build(data, text, tag)
        case ".yml" | ".yaml":
            yield from _workflow(text, partial(skill.at, path))
        case _:
            pass  # its toolchain, where it has one, is all that reads it


def _build(data: Toml, text: str, tag: Location) -> Iterator[Finding]:
    """Build the project the metadata describes, if it describes one.

    Parsing is not verification. A `pyproject.toml` can be valid TOML,
    agree with every rule that owns it, be cited by name from three
    chapters, and still not build: a distribution named `acme-widget`
    sends the backend looking for `src/acme_widget/` while the package
    is `acmewidget`. Only handing it to a backend finds that.
    """
    name = data.get("project", {}).get("name")
    if not name or "build-system" not in data:
        return  # a config file, not a project
    if not have("uv"):
        # `UNRUN`, not `NOTE`: `Result.ok` is `not fails and not unrun`,
        # so a note lets a run where nothing built this template report
        # ALL CHECKS PASSED. `citations`, `pins` and `toolchain` use
        # `unrun` for the same reason.
        yield Finding(
            "`uv` is not on PATH, so nothing built this project", tag, UV_ABSENT
        )
        return

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        # The directory is the *distribution* name, not the name a
        # backend normalizes it to. That is the point: PS-MOD-06
        # requires the two to match, so a name needing an override fails
        # here rather than silently working because the fixture was
        # built to suit it.
        package = root / "src" / name
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("")
        (package / "py.typed").write_text("")
        (root / "pyproject.toml").write_text(text)
        readme = data["project"].get("readme")
        if isinstance(readme, str):
            (root / readme).write_text(f"# {name}\n")
        for terms in data["project"].get("license-files", []):
            if not set(terms) & set("*?["):
                (root / terms).write_text("Copyright\n")

        result = run(
            ["uv", "build", "--wheel", "--out-dir", str(root / "dist")],
            cwd=root,
            timeout=300,
        )
        if not result.ok:
            first = next(
                (
                    ln
                    for ln in result.err.split("\n")
                    if ln.strip().startswith(("Error", "error:"))
                ),
                result.err.strip()[:90],
            )
            yield Finding(f"does not build: {first.strip()[:88]}", tag, BUILD)
            return

        # A rule claims the marker ships. Read it off the artifact
        # rather than off the backend's documentation, which is where
        # the claim came from.
        wheels = list((root / "dist").glob("*.whl"))
        if not wheels:
            yield Finding("build reported success but produced no wheel", tag, NO_WHEEL)
            return
        shipped = zipfile.ZipFile(wheels[0]).namelist()
        if not any(n.endswith("/py.typed") for n in shipped):
            yield Finding("built wheel ships no `py.typed`", tag, NO_PY_TYPED)


def _workflow(text: str, at: Callable[..., Location]) -> Iterator[Finding]:
    """Check that a workflow has its top-level keys and indents by two.

    `at` locates a line of it, or the whole file given no line.
    """
    for key in WORKFLOW_KEYS:
        if not re.search(rf"^{re.escape(key)}", text, re.MULTILINE):
            yield Finding(f"no top-level `{key}`", at(), WORKFLOW_KEY)
    for i, line in enumerate(text.split("\n"), 1):
        if line.strip() and (len(line) - len(line.lstrip(" "))) % 2:
            yield Finding(
                "odd indent, which YAML reads as a different level", at(i), ODD_INDENT
            )
