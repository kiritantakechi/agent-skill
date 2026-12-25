"""What a skill is made of: its files, each parsed once.

One parse, shared by every check, so no predicate is implemented twice
and fixed once: two readers of one structure agree on the files they
were tried on and on nothing else.

Nothing here reads markdown. A file is parsed by the document model and
read as a chapter by its chapter layer (`agent_skill.doc`); this module
holds the files, parses each once, and says where an example and a
finding are.
"""

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Self, override
lazy from collections.abc import Collection, Iterable, Iterator
lazy from typing import Final

from agent_skill.doc import Doc, Fence, walk
from agent_skill.doc import chapter as layer
from agent_skill.examples import Block, Marker, marker_line
from agent_skill.ids import Location, RuleId
from agent_skill.layout import REFERENCES, SKILL_MD, in_repository, located, root_of
from agent_skill.profiles import Profile, profile_for
from agent_skill.vocabulary import RENAMES

#: The file under `references/` that every rename table lives in.
RENAMES_MD: Final = f"{RENAMES}.md"


# Not slotted: `cached_property` needs a `__dict__`.
@dataclass(frozen=True, eq=False)
class Chapter:
    """One markdown file of a skill, parsed once.

    A chapter under `references/`, or `SKILL.md` read for its examples.
    """

    path: Path
    skill: str  #: the name of the skill it belongs to

    @property
    def name(self) -> str:
        """The chapter's file name, as its blocks name it."""
        return self.path.name

    def where(self, line: int | None = None, rule: RuleId | None = None) -> Location:
        """Locate this chapter's `line`, under `rule` or the chapter."""
        return located(self.skill, self.name, line, rule)

    @cached_property
    def text(self) -> str:
        """The chapter's markdown, read once."""
        return self.path.read_text()

    @cached_property
    def doc(self) -> Doc:
        """The chapter as the document model parses it, once."""
        return Doc.parse(self.text)

    @cached_property
    def _layer(self) -> tuple[layer.Chapter, str | None]:
        """The chapter as the chapter layer reads it, and why not."""
        try:
            return layer.Chapter.read(self.doc), None
        except ValueError as e:
            return layer.Chapter("", (), None, ()), str(e)

    @property
    def typed(self) -> layer.Chapter:
        """Its rules, contents, tool rows and rename tables, typed.

        Empty when the chapter does not read as one, so a check reading
        it finds nothing rather than stopping the run: `refused` says
        why, and `skeleton` reports it.
        """
        return self._layer[0]

    @property
    def refused(self) -> str | None:
        """Why the chapter layer refused this file, if it did."""
        return self._layer[1]

    def blocks(self, lang: str) -> list[Block]:
        """Return each fenced `lang` example, with the rule it is under.

        Found in the tree, where a fence is recognized before anything
        else, so a fence inside an example is part of it and an example
        in a list item is an example. Under a rule is under its `###`
        heading, as `layer.owned` reads the file; a file the chapter
        layer refuses still has its examples.
        """
        return [
            Block(
                self.name,
                rule,
                fence.line + 1,
                fence.body,
                lang,
                Marker(marker_line(fence.body)),
                self.skill,
            )
            for top, rule in layer.owned(self.doc)
            for fence in walk((top,))
            if isinstance(fence, Fence) and fence.info == lang
        ]


#: A row of a chapter's `Decided by tools` table, and where it is.
type ToolRow = tuple[Location, layer.LintRow]


class Skill:
    """A skill directory, parsed once."""

    def __init__(self, root: Path, profile: Profile | None = None) -> None:
        """Read the skill at `root`.

        `profile` defaults to the one `profile_for` finds for the
        directory's name.
        """
        self.root = root
        self.name = root.name

        self.profile = profile or profile_for(self.name)

    @override
    def __repr__(self) -> str:
        """Return the skill's name, as `Skill(<name>)`."""
        return f"Skill({self.name})"

    @property
    def prefix(self) -> str:
        """The rule-ID prefix the profile declares, such as `RS`."""
        return self.profile.prefix

    @property
    def skill_md(self) -> Path:
        """The skill's `SKILL.md`."""
        return self.root / SKILL_MD

    @property
    def renames_md(self) -> Path:
        """`references/renames.md`, which holds every rename table."""
        return self.root / REFERENCES / RENAMES_MD

    def asset(self, rel: str) -> Path:
        """Return the file this skill applies at `rel`: `assets/ci.yml`.

        Its own; or, for a delta that does not ship one, its anchor's. A
        delta ships only the assets it departs in, so one it does not
        ship is its anchor's, and every reader asks this rather than
        joining the path itself.
        """
        own = self.root / rel
        anchor = self.profile.anchor
        if own.exists() or not anchor:
            return own
        return self.root.parent / anchor / rel

    @cached_property
    def text(self) -> str:
        """`SKILL.md`, read once."""
        return self.skill_md.read_text()

    @cached_property
    def doc(self) -> Doc:
        """`SKILL.md` as the document model parses it, once."""
        return Doc.parse(self.text)

    @cached_property
    def typed(self) -> layer.SkillMd:
        """`SKILL.md`'s title, sections and core rules."""
        return layer.SkillMd.read(self.doc)

    @cached_property
    def core(self) -> tuple[layer.Rule, ...]:
        """Every rule `SKILL.md` states, typed as a chapter's are."""
        return self.typed.core_rules

    @cached_property
    def chapter_rules(self) -> tuple[layer.Rule, ...]:
        """Every chapter rule, chapter by chapter, typed."""
        return tuple(r for c in self.chapters for r in c.typed.rules)

    @cached_property
    def ids(self) -> frozenset[RuleId]:
        """Every ID this skill gives a rule, in a chapter or `SKILL.md`.

        What a citation, a rename or an asset names to name a rule.
        """
        return frozenset(r.id for r in (*self.chapter_rules, *self.core))

    @cached_property
    def docs(self) -> dict[Path, Doc]:
        """Every markdown file parsed: the chapters, then `SKILL.md`."""
        return {c.path: c.doc for c in self.chapters} | {self.skill_md: self.doc}

    @cached_property
    def chapters(self) -> list[Chapter]:
        """Every chapter under `references/`, in file-name order."""
        return [
            Chapter(p, self.name) for p in sorted((self.root / REFERENCES).glob("*.md"))
        ]

    def chapter(self, stem: str) -> Chapter | None:
        """Return the chapter whose file is `stem`.md, if it is here."""
        return next((c for c in self.chapters if c.path.stem == stem), None)

    @cached_property
    def tool_rows(self) -> tuple[ToolRow, ...]:
        """Each `Decided by tools` row and where, chapter by chapter."""
        return tuple(
            (chapter.where(row.line), row)
            for chapter in self.chapters
            for row in chapter.typed.tools
        )

    @cached_property
    def documents(self) -> list[Chapter]:
        """`SKILL.md` and every chapter: everywhere an example can sit.

        Read as a chapter, `SKILL.md` has no `###` rules, so this serves
        the examples only; `chapters` stays the rule source.
        """
        return [Chapter(self.skill_md, self.name), *self.chapters]

    def path_of(self, document: str) -> Path:
        """Return the path `document` names: `SKILL.md` or a chapter."""
        if document == self.skill_md.name:
            return self.skill_md
        return self.root / REFERENCES / document

    def at(
        self,
        file: str | Path = "",
        line: int | None = None,
        rule: RuleId | None = None,
    ) -> Location:
        """Locate `line` of `file` in this skill, under `rule`.

        `file` is a path in the skill, or a document as a block or a
        chapter names it; "" is the skill as a whole.
        """
        if isinstance(file, Path):
            file = file.relative_to(self.root).as_posix()
        return located(self.name, file, line, rule)

    @property
    def markdown(self) -> list[Path]:
        """Every markdown file: the chapters, then `SKILL.md`."""
        return [c.path for c in self.chapters] + [self.skill_md]

    @property
    def assets(self) -> list[Path]:
        """Every file directly in `assets/`, in sorted order.

        Empty when the skill has no `assets/`.
        """
        d = self.root / "assets"
        return sorted(p for p in d.glob("*") if p.is_file()) if d.is_dir() else []

    def blocks(self, lang: str = "", *, verified: bool = False) -> list[Block]:
        """Return every fenced example, or only the `verified` ones.

        `lang` limits them to one language; without it they are drawn
        from each language the profile names.
        """
        langs = [lang] if lang else self.profile.languages
        out = [b for lg in langs for c in self.documents for b in c.blocks(lg)]
        return [b for b in out if b.marker.verified] if verified else out

    def advice(self, lang: str = "", *, verified: bool = False) -> list[Block]:
        """Return the blocks this standard gives as advice, not proof.

        `// verified — BAD` compiles, which is what the marker claims,
        and exists to contain the shape a rule forbids — which is what
        those patterns hunt. In the self-application corpus, a rule
        whose pattern matched its own illustration would fail for
        demonstrating itself correctly.

        Every check that leaves the advice out calls this, so the
        predicate is spelled once.
        """
        return [
            b for b in self.blocks(lang, verified=verified) if not b.marker.evidence
        ]


def load(root: Path) -> Skill:
    """Return the skill at `root`, read with the profile of its name."""
    return Skill(root)


def discover(skills_dir: Path) -> list[Skill]:
    """Return every skill in `skills_dir`, in name order.

    A skill is a directory there that holds a `SKILL.md`.
    """
    return [Skill(p) for p in sorted(skills_dir.iterdir()) if (p / SKILL_MD).is_file()]


@dataclass(frozen=True, slots=True)
class Tree:
    """Every skill a run reads: what each check is a function of.

    A check that compares a skill with its siblings always has them:
    choosing skills on the command line chooses which findings are
    shown. Only a check of one skill at a time is spared the others,
    since nothing it finds in them would be.
    """

    skills: tuple[Skill, ...]

    @classmethod
    def of(cls, skills: Iterable[Skill]) -> Self:
        """Return the tree holding `skills`, in the order given."""
        return cls(tuple(skills))

    def __iter__(self) -> Iterator[Skill]:
        """Iterate over each skill, in order."""
        return iter(self.skills)

    @property
    def directory(self) -> Path | None:
        """The directory the skills sit in; None when there is none."""
        return self.skills[0].root.parent if self.skills else None

    @property
    def repository(self) -> Path | None:
        """The root of the repository the skills sit in, if it is ours.

        None when there is no skill, or when the skills sit outside that
        layout, as a test's tree written straight under its temporary
        directory does: there is no root to read anything beside them
        from. What a check reads beside the skills — a document, the
        workflows, the manifests — it reads from here, so a control's
        copy is read rather than this checkout.
        """
        skills = self.directory
        if skills is None or not in_repository(skills):
            return None
        return root_of(skills)

    def only(self, names: Collection[str]) -> Tree:
        """Return the skills called one of `names`, in order."""
        return Tree(tuple(s for s in self.skills if s.name in names))
