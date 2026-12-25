"""One standard as a revision leaves it, before any respelling."""

from dataclasses import dataclass, field, replace
lazy from collections.abc import Callable, Container, Iterable, Mapping
lazy from pathlib import Path

from agent_skill import vocabulary
from agent_skill.doc import Doc, Heading, Paragraph, words
from agent_skill.doc import chapter as layer
from agent_skill.doc.chapter import (
    RENAMED,
    Demoted,
    LintRow,
    Removed,
    parse_becomes,
    print_becomes,
)
from agent_skill.ids import RuleId
from agent_skill.layout import SKILL_MD
from agent_skill.revise.chapters import placed, with_rows, without
from agent_skill.revise.plan import Moved, ReviseError
from agent_skill.revise.renames import (
    NAMED,
    SCOPE,
    TITLE,
    carried,
    extended,
    rowed,
    started,
)
from agent_skill.revise.skill_md import core_edited, remapped
lazy from agent_skill.model import Chapter, Skill
lazy from agent_skill.revise.plan import Becomes, Plan


# Not frozen: `name_renames` edits the migration chapter after the rest.
@dataclass(slots=True)
class Standard:
    """One standard as the revision leaves it, before any respelling."""

    skill: Skill
    #: each renamed chapter's path -> its new path
    moves: dict[Path, Path]
    #: each chapter the plan edits, as it reads after the edit
    edited: dict[Path, layer.Chapter]
    #: every chapter rule the revision keeps -> its ID after it
    sigma: dict[RuleId, RuleId]
    #: every rule the plan merges -> the merged-into rule's ID after it
    merged: dict[RuleId, RuleId]
    #: every rule the plan demotes or removes -> what its row will say
    gone: dict[RuleId, Demoted | Removed]
    #: each family, spelled with its prefix, that a rename moves
    families: dict[str, str]
    #: each renamed chapter's stem -> its new stem
    stems: dict[str, str]
    #: `SKILL.md` as the plan leaves it, when the plan names a core rule
    #: or creates or deletes a chapter
    skill_md: Doc | None = None
    #: each chapter a move creates, as it reads after the plan
    created: dict[Path, layer.Chapter] = field(default_factory=dict)
    #: each chapter the plan leaves with nothing in it, which goes
    deleted: frozenset[Path] = frozenset()
    #: every rule the plan moves to another chapter
    relocated: frozenset[RuleId] = frozenset()

    @classmethod
    def read(cls, skill: Skill, plan: Plan, chapters: Mapping[str, str]) -> Standard:
        """Return the plan applied to `skill`, and the renumbering."""
        if not skill.skill_md.is_file():
            msg = f"there is no skill called {skill.name}"
            raise ReviseError(msg)
        _readable(skill)
        stems = _stems(skill, chapters)
        asked = {rid: b for rid, b in plan.items() if rid.standard == skill.prefix}
        home = {r.id: c for c in skill.chapters for r in c.typed.rules}
        moving = {rid: b for rid, b in asked.items() if isinstance(b, Moved)}
        rows = _rows(skill, {r: b for r, b in asked.items() if r not in moving}, home)
        edited = {
            c.path: with_rows(
                without(c.typed, [rid for rid in asked if home.get(rid) is c]),
                rows.get(c.path, ()),
            )
            for c in skill.chapters
            if any(home.get(rid) is c for rid in asked)
        }
        created = {
            path: c.indexed() for path, c in placed(skill, moving, home, edited).items()
        }
        edited = {path: c.indexed() for path, c in edited.items()}
        deleted = frozenset(
            path for path, c in edited.items() if not c.rules and not c.sections
        )
        held = [
            (stems.get(c.path.stem, c.path.stem), edited.get(c.path, c.typed))
            for c in skill.chapters
            if c.path not in deleted
        ]
        held += [(path.stem, c) for path, c in created.items()]
        sigma = _numbered(skill.prefix, held)
        moves = {
            c.path: c.path.with_name(f"{stems[c.path.stem]}.md")
            for c in skill.chapters
            if c.path.stem in stems
        }
        merged = {
            rid: sigma.get(into, into)
            for rid, into in asked.items()
            if isinstance(into, RuleId)
        }
        gone: dict[RuleId, Demoted | Removed] = {
            rid: Demoted(b.tool, b.lint) if isinstance(b, LintRow) else b
            for rid, b in asked.items()
            if isinstance(b, (LintRow, Removed))
        }
        core = {rid: b for rid, b in asked.items() if rid not in home}
        skill_md = core_edited(skill, core, home) if core else None
        if created or deleted:
            md = skill_md or skill.doc
            skill_md = remapped(skill, md, created, deleted)
        return cls(
            skill,
            moves=moves,
            edited=edited,
            sigma=sigma,
            merged=merged,
            gone=gone,
            families=_families(sigma, moving),
            stems=stems,
            skill_md=skill_md,
            created=created,
            deleted=deleted,
            relocated=frozenset(moving),
        )

    @property
    def renamed(self) -> dict[RuleId, layer.Becomes]:
        """Every old ID the revision changes, and what it is now."""
        moved = {old: new for old, new in self.sigma.items() if old != new}
        return moved | self.merged | self.gone

    @property
    def ids(self) -> dict[RuleId, RuleId]:
        """What every rule ID a citation can keep is respelled as."""
        return {old: new for old, new in self.sigma.items() if old != new} | self.merged

    def now(self, rid: RuleId) -> layer.Becomes | None:
        """Return what `rid`, if it names a rule before, names after.

        A core rule keeps its ID unless the plan names it: core rules
        are `SKILL.md`'s, not a family's, so no renumbering moves one,
        and one with an inserted letter keeps it. None for an ID that
        names no rule.
        """
        if rid in self.renamed:
            return self.renamed[rid]
        if rid in self.sigma or rid in self.skill.ids:
            return rid
        return None

    def name_renames(self) -> None:
        """Name `renames.md` in the migration chapter, if this opens it.

        The migration chapter is where a reader holding an old ID is
        sent, so the file the revision opens is named there, once.
        """
        if not self.renamed or self.skill.renames_md.is_file():
            return
        migration = next(
            (
                c
                for c in self.skill.chapters
                if self.stems.get(c.path.stem, c.path.stem) == vocabulary.MIGRATION
            ),
            None,
        )
        if migration is None:
            msg = (
                f"{self.skill.name} has no references/migration.md to name "
                "references/renames.md in"
            )
            raise ReviseError(msg)
        typed = self.edited.get(migration.path, migration.typed)
        if "renames.md" in str(typed.doc()):
            return
        scope = (*typed.scope, Paragraph(words(NAMED)))
        self.edited[migration.path] = replace(typed, scope=scope)

    def renames(self, doc: Doc | None, title: str) -> str | None:
        """Carry `renames.md` through the revision; None if unchanged.

        `doc` is the file as it stands with its prose respelled, or None
        when there is no file yet. Each table maps the IDs from before
        one version to the IDs now, so every change moves each of its
        originals forward. The one under `title`, for the version this
        revision ships in, is started if an ID changed and it is
        missing, and goes again once its rows are gone, as when a move
        is moved back: it records no change.
        """
        if doc is None:
            if not self.renamed:
                return None
            doc = Doc(None, (Heading(1, TITLE), Paragraph(words(SCOPE))))
        read = layer.Chapter.read(doc)
        sections = [
            carried(s, self.now) if RENAMED.fullmatch(s.title) else s
            for s in read.sections
        ]
        core = self._core_renamed()
        sections = [
            extended(s, core, self.now) if s.title == title and core else s
            for s in sections
        ]
        if self.renamed and not any(s.title == title for s in sections):
            before = [*(r.id for r in self.skill.chapter_rules), *core]
            sections.append(started(title, before, self.now))
        sections = [s for s in sections if s.title != title or rowed(s)]
        text = str(replace(read, sections=tuple(sections)).doc())
        on_disk = self.skill.renames_md
        return None if on_disk.is_file() and text == on_disk.read_text() else text

    def _core_renamed(self) -> tuple[RuleId, ...]:
        """Return every core rule if the plan names any, else none.

        A table that records one core rule states the core family's
        range, so its unlisted core IDs read as unchanged, which they
        are.
        """
        core = tuple(r.id for r in self.skill.core)
        return core if any(rid in self.renamed for rid in core) else ()

    def verify(self, writes: Mapping[Path, str], swap: Callable[[str], str]) -> None:
        """Check each kept rule, and only they, keep their title.

        Read from the text that would be written, so the whole rewrite
        is checked and not only the map it was built from. A title can
        itself cite a rule, so the title expected is the old one with
        the same rewrite applied.
        """
        after: dict[RuleId, str] = {}
        kept = [
            (c.name, c.typed, writes.get(self.moves.get(c.path, c.path)))
            for c in self.skill.chapters
            if c.path not in self.deleted
        ]
        kept += [
            (path.name, typed, writes[path]) for path, typed in self.created.items()
        ]
        for name, was, text in kept:
            try:
                typed = was if text is None else layer.Chapter.read(Doc.parse(text))
            except ValueError as e:
                msg = f"the revision would leave `{name}` unreadable: {e}"
                raise ReviseError(msg) from None
            after |= {r.id: r.title for r in typed.rules}
        titles = {r.id: r.title for r in self.skill.chapter_rules}
        wrong = [
            f"{old} → {new}: `{titles[old]}` became `{after.get(new, 'nothing')}`"
            for old, new in self.sigma.items()
            if after.get(new) != swap(titles[old])
        ]
        if wrong:
            raise ReviseError(
                "a citation would change meaning:\n  " + "\n  ".join(wrong[:10])
            )
        if len(after) != len(self.sigma):
            msg = f"{len(self.sigma)} rules kept and {len(after)} after the rewrite"
            raise ReviseError(msg)


def _readable(skill: Skill) -> None:
    """Check each chapter reads as one; only `renames.md` has a table.

    A chapter the layer refuses reads as one with no rules, which would
    renumber as if it had none. A rename table anywhere else would not
    be carried through the revision.
    """
    for c in skill.chapters:
        if c.refused is not None:
            msg = f"`{c.name}` does not read as a chapter: {c.refused}"
            raise ReviseError(msg)
    elsewhere = [
        c.name for c in skill.chapters if c.path != skill.renames_md and c.typed.renames
    ]
    if any(RENAMED.fullmatch(s.title) for s in skill.typed.sections):
        elsewhere.append(SKILL_MD)
    if elsewhere:
        msg = (
            f"{skill.name} keeps a rename table in {', '.join(elsewhere)}; "
            "every one belongs in references/renames.md"
        )
        raise ReviseError(msg)


def _numbered(
    prefix: str, held: Iterable[tuple[str, layer.Chapter]]
) -> dict[RuleId, RuleId]:
    """Return each rule's ID once every chapter counts from 1.

    `held` is each chapter the revision keeps, under the name it will
    have, whose family code its rules take.
    """
    sigma: dict[RuleId, RuleId] = {}
    for stem, typed in held:
        code = vocabulary.code_for(stem)
        if typed.rules and not code:
            msg = f"`{stem}.md` has no family code, and it holds rules"
            raise ReviseError(msg)
        for i, rule in enumerate(typed.rules, 1):
            sigma[rule.id] = RuleId(prefix, code, i)
    return sigma


def _families(
    sigma: Mapping[RuleId, RuleId], moving: Container[RuleId]
) -> dict[str, str]:
    """Return each family, with its prefix, that a rename moves whole.

    A moved rule leaves its family and renames none, so it does not
    count toward what its family becomes.
    """
    became: dict[str, set[str]] = {}
    for old, new in sigma.items():
        if old not in moving:
            family = became.setdefault(f"{old.standard}-{old.family}", set())
            family.add(f"{new.standard}-{new.family}")
    return {
        old: new
        for old, (new, *more) in ((k, sorted(v)) for k, v in became.items())
        if not more and new != old
    }


def _stems(skill: Skill, chapters: Mapping[str, str]) -> dict[str, str]:
    """Return the chapters of `skill` `chapters` renames, by stem."""
    have = {c.path.stem for c in skill.chapters}
    stems = {old: new for old, new in chapters.items() if old in have and old != new}
    for old, new in stems.items():
        if vocabulary.RENAMES in (old, new):
            msg = "`renames.md` is the rename history, not a chapter to rename"
            raise ReviseError(msg)
        if not vocabulary.allowed(new):
            msg = f"`{new}` is not a chapter name in the shared vocabulary"
            raise ReviseError(msg)
    targets = [stems.get(s, s) for s in have]
    if len(set(targets)) != len(targets):
        msg = f"two chapters of {skill.name} would share a name: {sorted(targets)}"
        raise ReviseError(msg)
    return stems


def _rows(
    skill: Skill, asked: Mapping[RuleId, Becomes], home: Mapping[RuleId, Chapter]
) -> dict[Path, list[LintRow]]:
    """Return each chapter's new lint rows, checking each of `asked`.

    A rule merges into a chapter rule this standard keeps; a row it
    becomes is added to its chapter unless the standard lists that lint
    already, and then it has to be the row listed. A core rule merges or
    goes: it abbreviated a chapter rule, and a row is a chapter's.
    """
    kept = {r for r in home if r not in asked}
    core = {r.id for r in skill.core}
    listed = {(row.tool, row.lint): row for _, row in skill.tool_rows}
    out: dict[Path, list[LintRow]] = {}
    for rid, becomes in asked.items():
        if rid not in home and rid not in core:
            msg = f"{skill.name} has no chapter rule or core rule {rid}"
            raise ReviseError(msg)
        if rid in core and isinstance(becomes, LintRow):
            msg = (
                f"{rid} is a core rule: it merges into the chapter rule it "
                "abbreviated, or goes, and a lint row is a chapter's"
            )
            raise ReviseError(msg)
        match becomes:
            case RuleId() if becomes not in kept:
                msg = f"{rid}: {becomes} is not a chapter rule this standard keeps"
                raise ReviseError(msg)
            case Removed(reason) if not reason.strip():
                msg = f"{rid}: a removal needs its reason"
                raise ReviseError(msg)
            case LintRow():
                key = Demoted(becomes.tool, becomes.lint)
                if parse_becomes(print_becomes(key)) != key:
                    msg = f"{rid}: `{key.tool}:{key.lint}` is not a lint a row can name"
                    raise ReviseError(msg)
                have = listed.setdefault((key.tool, key.lint), becomes)
                if have is becomes:
                    out.setdefault(home[rid].path, []).append(becomes)
                elif (have.level, have.forbids) != (becomes.level, becomes.forbids):
                    msg = (
                        f"{rid}: `{key.tool}:{key.lint}` is listed already, at "
                        f"{have.level}, and the plan's row says otherwise"
                    )
                    raise ReviseError(msg)
            case _:
                pass
    return out
