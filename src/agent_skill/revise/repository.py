"""Every file of the repository a citation can live in, rewritten."""

import re
from dataclasses import dataclass, field
lazy from collections.abc import Callable, Collection, Sequence
lazy from pathlib import Path
lazy from typing import Final, Self

from agent_skill import vocabulary
from agent_skill.doc import Doc, text_of
from agent_skill.doc.chapter import history
from agent_skill.ids import RuleId, cited
from agent_skill.layout import ABSTRACT, SKILLS, documents
from agent_skill.revise.projection import counted
from agent_skill.revise.rewrite import respelled
lazy from agent_skill.revise.rewrite import Rewrite
lazy from agent_skill.revise.standard import Standard

#: The suffixes of the files a citation can live in; "" is a file with
#: none, such as a `LICENSE`.
_TEXT: Final = frozenset(
    {".md", ".toml", ".yml", ".yaml", ".zig", ".zon", ".py", ".rs", ""}
)


def files(repo: Path) -> list[Path]:
    """Return every file a citation can live in.

    The abstract standard is one: each realization row names a rule. The
    archived OpenSpec changes are history, and keep the IDs they were
    written with.
    """
    skills = repo / SKILLS
    out = [p for p in sorted(skills.rglob("*")) if p.is_file() and p.suffix in _TEXT]
    out += sorted((repo / ABSTRACT).glob("*.md"))
    out += sorted((repo / "src").rglob("*.py")) + sorted((repo / "tests").rglob("*.py"))
    return out + documents(repo)


# Not frozen: `read` fills it a file at a time.
@dataclass(slots=True)
class Repository:
    """Every file of the repository, read once and rewritten once.

    What each cites is gathered from the text as the plan leaves it and
    before it is respelled: the plan has already taken a removed rule's
    heading and contents entry away, so what still cites it is a
    citation the plan would strand.
    """

    root: Path
    standards: Sequence[Standard]
    rewrite: Rewrite
    #: every ID cited under a revised standard's prefix -> where
    cites: dict[RuleId, list[Path]] = field(default_factory=dict, repr=False)
    #: path after the moves -> its new text, for what changes
    writes: dict[Path, str] = field(default_factory=dict, repr=False)
    #: each standard's `renames.md`, its prose respelled
    renames: dict[Path, Doc] = field(default_factory=dict, repr=False)
    #: per path written, what a person should look at
    leftovers: dict[Path, list[str]] = field(default_factory=dict, repr=False)
    #: files outside the skills that name a renamed chapter bare
    unnamed: list[str] = field(default_factory=list, repr=False)

    @classmethod
    def read(cls, root: Path, standards: Sequence[Standard], rewrite: Rewrite) -> Self:
        """Read and rewrite every file of the repository at `root`."""
        out = cls(root, standards, rewrite)
        for path in files(root):
            out._file(path)
        for std in standards:
            out._created(std)
        return out

    def _file(self, path: Path) -> None:
        """Rewrite one file, and record what it cites and leaves."""
        own = next((s for s in self.standards if _owns(self.root, s, path)), None)
        target = own.moves.get(path, path) if own else path
        swap = self.rewrite.swap(own)
        text = path.read_text()
        skills = self.root / SKILLS
        new: str | None
        if path.suffix == ".md" and (
            skills in path.parents or self.root / ABSTRACT in path.parents
        ):
            new, said = self._markdown(path, text, own, swap)
        else:
            new, said = swap(text), text
            if new == text and target == path:
                new = None
        if own is not None and path in own.deleted:
            new = None
        self._cited(path, said)
        if new is not None:
            self.writes[target] = new
            self.leftovers[target] = self._unknown(path, self._found(said))
        if skills not in path.parents and own is None:
            where = path.relative_to(self.root)
            self.unnamed += _bare(where, new or text, self.standards)

    def _created(self, std: Standard) -> None:
        """Write each chapter the plan has `std` open."""
        for path, chapter in std.created.items():
            doc = chapter.doc()
            self._cited(path, "\n\n".join(text_of((b,)) for b in doc.blocks))
            self.writes[path] = str(respelled(doc, self.rewrite.swap(std), keep=True))

    def _found(self, said: str) -> set[RuleId]:
        """Return each ID `said` cites under a revised prefix."""
        return {rid for s in self.standards for rid in cited(said, s.skill.prefix)}

    def _cited(self, path: Path, said: str) -> None:
        """Record what `said`, the citing text of `path`, cites."""
        where = path.relative_to(self.root)
        for rid in sorted(self._found(said)):
            self.cites.setdefault(rid, []).append(where)

    def _markdown(
        self, path: Path, text: str, own: Standard | None, swap: Callable[[str], str]
    ) -> tuple[str | None, str]:
        """Return a standard's markdown, rewritten through its tree.

        Returns its new text, or None when nothing in it changes, and
        the text whose IDs are citations. A standard's own rename tables
        are history and are kept; another standard's cite this one's IDs
        to say what replaced a rule of its own, which is a live citation
        and follows the revision. Another standard's file whose text the
        rewrite leaves as it is is not read as a tree at all: nothing in
        it would change.
        """
        if own is None and swap(text) == text:
            return None, text
        original = _parsed(path, own) or Doc.parse(text)
        doc = own.edited[path].doc() if own and path in own.edited else original
        cored = own.skill_md if own and path == own.skill.skill_md else None
        if cored is not None:
            doc = cored
        keep = own is not None
        said = "\n\n".join(
            [doc.frontmatter or ""]
            + [text_of((b,)) for b, held in history(doc) if not (keep and held)]
        )
        new = respelled(doc, swap, keep=keep)
        if own is not None and path == own.skill.skill_md:
            new = counted(new, own)
        if own is not None and path == own.skill.renames_md:
            self.renames[path] = new
            return None, said
        moved = own is not None and path in own.moves
        edited = own is not None and (path in own.edited or cored is not None)
        if new == original and not (moved or edited):
            return None, said
        return str(new), said

    def _unknown(self, path: Path, found: Collection[RuleId]) -> list[str]:
        """Return each citation in `path` of an ID naming no rule."""
        out = []
        for std in self.standards:
            for rid in sorted(found):
                if rid.standard == std.skill.prefix and std.now(rid) is None:
                    if rid.family == vocabulary.CORE:
                        continue
                    out.append(
                        f"{path.relative_to(self.root)}: cites {rid}, which "
                        f"{std.skill.name} does not define; left as it was"
                    )
        return out


def _owns(repo: Path, std: Standard, path: Path) -> bool:
    """Return whether `path` is `std`'s own: its skill or profile."""
    module = f"{std.skill.name.replace('-', '_')}.py"
    profile = repo / "src" / "agent_skill" / "profiles" / module
    return std.skill.root in path.parents or path == profile


def _parsed(path: Path, own: Standard | None) -> Doc | None:
    """Return `own`'s parse of `SKILL.md` or a chapter, read already."""
    if own is None:
        return None
    if path == own.skill.skill_md:
        return own.skill.doc
    return next((c.doc for c in own.skill.chapters if c.path == path), None)


def _bare(where: Path, text: str, standards: Sequence[Standard]) -> list[str]:
    """Return each renamed chapter `text` names without saying whose."""
    return [
        f"{where}: names `references/{old}.md` without its skill"
        for s in standards
        for old in s.stems
        if re.search(rf"(?<![\w/-])references/{re.escape(old)}\.md", text)
    ]
