"""A throwaway copy of the repository, and the edits that break it.

Each edit is a function of what it changes that returns the defect: the
change itself, made once the copy exists. So a control is written as
data, `Control(branch, edit(file, old, new))`, and nothing is touched
until it runs. Every path is relative to the copy's root.
"""

import shutil
from functools import wraps
from pathlib import Path
lazy from collections.abc import Callable, Iterator
lazy from typing import Concatenate, Final

from agent_skill.checks import plugin
from agent_skill.errors import HarnessError
from agent_skill.layout import (
    ABSTRACT,
    CHANGELOG,
    CONTRIBUTING,
    DOCS,
    EVALS,
    PLUGIN,
    README,
    REFERENCES,
    RESULTS,
    SKILLS,
    WORKFLOWS,
    root_of,
)
from agent_skill.profiles import bevy_style, python_style, rust_style, zig_style
lazy from agent_skill.checks.controls.record import Defect, Edited

# Each shipped standard, by its directory. `PY` is the one the structure
# controls inject into.
BV: Final = (SKILLS / bevy_style.PROFILE.name).as_posix()
PY: Final = (SKILLS / python_style.PROFILE.name).as_posix()
RS: Final = (SKILLS / rust_style.PROFILE.name).as_posix()
ZS: Final = (SKILLS / zig_style.PROFILE.name).as_posix()

LICENSE: Final = "LICENSE"

# The chapters more than one check's controls edit.
CONCURRENCY: Final = f"{PY}/{REFERENCES}/concurrency.md"
TESTING: Final = f"{PY}/{REFERENCES}/testing.md"
UNSAFE: Final = f"{RS}/{REFERENCES}/unsafe.md"
DATA: Final = f"{ZS}/{REFERENCES}/data.md"

#: The opening of PS-CONC-01's example in `CONCURRENCY`.
BUILD_CONSTANT: Final = "import sys\nfrom typing import Final\n\nFREE_THREADED_BUILD"

#: A line of an example in `UNSAFE`, which an item is added after.
HEADER: Final = "const _: () = assert!(align_of::<Header>() == 4);\n"

#: `HEADER`, then a public field on a type whose layout nothing fixes.
PUB_FIELD: Final = HEADER + (
    "\n/// Not layout-sensitive; this field must not be public.\n"
    "#[derive(Debug)]\npub struct Cursor {\n    pub offset: usize,\n}\n"
)


class FixtureGoneError(HarnessError, LookupError):
    """The text a control edits is no longer in the repository."""

    def __init__(self, rel: str, sought: str = "") -> None:
        """Say which file, and what was sought in it."""
        super().__init__(f"{rel}: {sought[:60]!r}" if sought else rel)


def defect[**P](change: Callable[Concatenate[Path, P], Edited]) -> Callable[P, Defect]:
    """Make `change` a function of its arguments but the copy's root."""

    @wraps(change)
    def of(*args: P.args, **kwargs: P.kwargs) -> Defect:
        return lambda root: change(root, *args, **kwargs)

    return of


def each(*defects: Defect) -> Defect:
    """Return the one defect that is `defects`, made in order."""
    return lambda root: tuple(rel for make in defects for rel in make(root))


def untouched(_: Path) -> Edited:
    """Leave the copy as it is: the defect is in the profile."""
    return ()


# ------------------------------------------------------------------
# edits of any file


@defect
def edit(root: Path, rel: str, old: str, new: str, count: int = 1) -> Edited:
    """Replace the first `count` copies of `old` in one file.

    Raises `FixtureGoneError` when the file holds fewer copies than
    that.
    """
    path = root / rel
    text = path.read_text()
    if text.count(old) < count:
        raise FixtureGoneError(rel, old)
    path.write_text(text.replace(old, new, count))
    return (rel,)


@defect
def append(root: Path, rel: str, text: str) -> Edited:
    """Add `text` to the end of one file."""
    path = root / rel
    path.write_text(path.read_text() + text)
    return (rel,)


@defect
def write(root: Path, rel: str, text: str) -> Edited:
    """Write `text` as one file, new or replacing one."""
    (root / rel).write_text(text)
    return (rel,)


@defect
def remove(root: Path, rel: str) -> Edited:
    """Delete one file or directory."""
    path = root / rel
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()
    else:
        raise FixtureGoneError(rel)
    return (rel,)


@defect
def rename(root: Path, rel: str, name: str) -> Edited:
    """Rename one file, for a defect that is a file's name."""
    path = root / rel
    if not path.exists():
        raise FixtureGoneError(rel)
    path.rename(path.with_name(name))
    return (rel,)


@defect
def drop_line(root: Path, rel: str, start: str) -> Edited:
    """Delete the first line of one file that opens with `start`."""
    lines = (root / rel).read_text().splitlines(keepends=True)
    line = next((ln for ln in lines if ln.startswith(start)), None)
    if line is None:
        raise FixtureGoneError(rel, start)
    return edit(rel, line, "")(root)


@defect
def drop_paragraph(root: Path, rel: str, opening: str) -> Edited:
    """Delete the paragraph of one file that opens with `opening`."""
    text = (root / rel).read_text()
    start = text.find(f"\n{opening}") + 1
    if not start:
        raise FixtureGoneError(rel, opening)
    end = text.find("\n\n", start) + 2
    return write(rel, text[:start] + text[end:])(root)


# ------------------------------------------------------------------
# edits of a standard


def section_of(root: Path, rel: str, rid: str) -> tuple[str, int, int]:
    """Return a chapter's text, and where rule `rid`'s section spans.

    It ends at the next heading of a rule or a section.
    """
    text = (root / rel).read_text()
    start = text.find(f"\n### {rid} [")
    if start < 0:
        raise FixtureGoneError(rel, rid)
    ends = (text.find("\n### ", start + 1), text.find("\n## ", start))
    return text, start, min((i for i in ends if i > 0), default=len(text))


@defect
def drop_rule(root: Path, rel: str, rid: str) -> Edited:
    """Delete rule `rid`'s section from one chapter."""
    text, start, end = section_of(root, rel, rid)
    return write(rel, text[:start] + text[end:])(root)


@defect
def retype(root: Path, skill: str, lang: str) -> Edited:
    """Fence every `lang` example of a skill as text instead.

    For a defect that is having no examples at all.
    """
    edited: Edited = ()
    for path in sorted((root / skill).rglob("*.md")):
        if f"```{lang}\n" in (text := path.read_text()):
            rel = path.relative_to(root).as_posix()
            edited += write(rel, text.replace(f"```{lang}\n", "```text\n"))(root)
    return edited


# ------------------------------------------------------------------
# the copy


def throwaway_tree(skills: Path, into: Path) -> Path:
    """Copy a skills tree and what a check reads beside it into `into`.

    Returned is the copy's skills tree, laid out as the repository lays
    out its own. One definition, shared with the `scratch` fixture in
    the tests: two places deciding what a throwaway tree contains would
    agree until a check reads one more file beside the skills, and a
    control that fires in one runner and not the other is a control
    nobody can trust in either.
    """
    root = root_of(skills)
    shutil.copytree(skills, into / SKILLS, symlinks=True)
    for beside in _beside(root):
        source, target = root / beside, into / beside
        if source.is_file():
            shutil.copy2(source, target)
        elif source.is_dir():
            shutil.copytree(source, target, ignore=_results(root))
    return into / SKILLS


def _beside(root: Path) -> Iterator[Path]:
    """Yield each file and directory a check reads beside the skills.

    The documents, the license, the abstract standard, the workflows,
    the eval suite and the manifests, then each file the plugin keeps at
    its own root, such as the icon its manifest names.
    """
    yield from (
        README,
        CONTRIBUTING,
        CHANGELOG,
        DOCS,
        Path(LICENSE),
        ABSTRACT,
        WORKFLOWS,
        EVALS,
    )
    yield plugin.MARKETPLACE.parent
    yield PLUGIN / plugin.CLAUDE_MANIFEST.parent
    yield PLUGIN / plugin.ANTIGRAVITY_MANIFEST.parent
    if (root / PLUGIN).is_dir():
        kept = (path for path in (root / PLUGIN).iterdir() if path.is_file())
        yield from sorted(path.relative_to(root) for path in kept)


def _results(root: Path) -> Callable[[str, list[str]], list[str]]:
    """Return what `copytree` leaves behind: the eval suite's results.

    A run of the suite writes them beside it. They are no file of the
    suite's, and can be many.
    """
    kept_in = root / RESULTS.parent
    return lambda at, _: [RESULTS.name] if Path(at) == kept_in else []
