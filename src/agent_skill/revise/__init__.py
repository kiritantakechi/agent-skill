"""Revise a standard's rules: one operation, with laws.

Removing, merging, demoting, moving and renumbering rules, and renaming
the chapters that hold them, are one map here, never two commands run in
order with a hand edit between them. A plan says what some old IDs
become: the rule each merged into, the lint-table row that replaces it,
its removal and why, or the place in another chapter it moves to. Dense
renumbering closes it, mapping the rules each family keeps, in order,
onto 01, 02, ….

A move is a permutation of places before the renumbering, so the same
renumbering closes it: the rule takes its new chapter's code, and both
families close up. A move into a chapter the standard does not ship
creates it, in the chapter template with its scope left to write, and
section 6 names it; a chapter a plan leaves with nothing in it goes,
with its row. A core rule `SKILL.md` states of its own may be merged
into the chapter rule it abbreviated, or removed: its item in section 4
becomes that rule's line, or goes.

One rewrite then applies the renumbering and the plan's merges to every
rule ID in the repository at once, so an ID that dense numbering hands
to another rule is never rewritten twice. It reaches the abstract
standard, whose rows each name a rule, and `references/renames.md`
records what every old ID became.

Nothing is written unless the result means what the input meant. Every
rule keeps its title under its new ID; no citation names a rule the plan
takes away; and no citation of an ID that named no rule comes to name
one. The last is the capture a person cannot see afterwards, because a
captured citation reads exactly like a correct one.

The laws are tested on throwaway copies of the shipped standards
(`tests/test_revise_laws.py`): a pure renumbering or chapter rename,
followed by its inverse, restores every file byte for byte; so does a
move followed by the move back to the rule's old place; an empty plan
writes nothing and reports nothing; and every ID cited before a revision
names the same rule after it, or the rename table says what it became.
"""

from dataclasses import dataclass
lazy from collections.abc import Iterator, Mapping, Sequence
lazy from pathlib import Path

from agent_skill import shared
from agent_skill.doc.chapter import print_becomes
from agent_skill.layout import SKILLS, root_of
from agent_skill.model import Skill
from agent_skill.proc import run
from agent_skill.revise.corpus import Corpus
from agent_skill.revise.plan import (
    Becomes,
    Moved,
    Plan,
    PlanError,
    ReviseError,
    read_plan,
)
from agent_skill.revise.rewrite import Rewrite
from agent_skill.revise.skill_md import reprojected
from agent_skill.revise.standard import Standard
lazy from agent_skill.doc.chapter import Becomes as Became
lazy from agent_skill.ids import RuleId
lazy from agent_skill.model import Tree

__all__ = [
    "Becomes",
    "Moved",
    "Plan",
    "PlanError",
    "ReviseError",
    "Revision",
    "read_plan",
    "revise",
]


@dataclass(frozen=True, slots=True)
class Revision:
    """What a revision moves and writes, checked, and nothing done yet.

    Its parts are what the command line shows before writing, so a dry
    run and the run that writes are one computation.
    """

    repo: Path
    skills: tuple[Skill, ...]
    #: every old ID the revision changes -> what it is after it
    renamed: Mapping[RuleId, Became]
    #: how many chapter rules the revised standards held before
    rules: int
    #: chapter path -> its new path
    moves: Mapping[Path, Path]
    #: path, as it will be after the moves -> its new text
    writes: Mapping[Path, str]
    #: what a person should look at: citations left as they were
    leftovers: tuple[str, ...]
    #: each chapter the plan leaves with nothing in it, which goes
    deleted: tuple[Path, ...] = ()

    @property
    def empty(self) -> bool:
        """Does the revision change nothing and report nothing?"""
        return not (self.moves or self.writes or self.leftovers or self.deleted)

    def apply(self) -> None:
        """Move the chapters, write every file, restate shared passages.

        A move goes through a name of its own first, so chapters that
        swap names — a permutation, like any renumbering — do not land
        on each other. A shared passage carries a rule count of its own,
        which a removal changed.
        """
        aside = {old: old.with_name(f".{old.name}.revising") for old in self.moves}
        for old, new in (
            *aside.items(),
            *((aside[o], n) for o, n in self.moves.items()),
        ):
            _move(self.repo, old, new)
        for path, text in self.writes.items():
            path.write_text(text)
        for path in self.deleted:
            path.unlink()
        if self.moves or self.writes:
            for skill in self.skills:
                shared.rewrite(Skill(skill.root, skill.profile))


def _move(repo: Path, old: Path, new: Path) -> None:
    """Move `old` to `new`, through git when git tracks it.

    A repository without git, or a file git does not track, is moved as
    any other file is.

    Raises:
        OSError: git tracks `old` and refused to move it.
    """
    if not run(["git", "ls-files", "--error-unmatch", str(old)], cwd=repo).ok:
        old.rename(new)
        return
    moved = run(["git", "mv", str(old), str(new)], cwd=repo)
    if not moved.ok:
        msg = f"git mv {old} {new}: {moved.err.strip() or f'exited {moved.rc}'}"
        raise OSError(msg)


def revise(
    tree: Tree, plan: Plan | None = None, chapters: Mapping[str, str] | None = None
) -> Revision:
    """Return everything revising `tree` by `plan` would do, checked.

    Every standard in `tree` is renumbered densely, family by family;
    `plan` names chapter rules of those standards and what each becomes;
    `chapters` renames a chapter, by stem, in every standard of `tree`
    that has it. The rewrite reaches every file a citation can live in:
    every skill in the repository the tree sits in, its `src/`, its
    `tests/` and its documents.
    """
    asked: dict[RuleId, Becomes] = dict(plan) if plan is not None else {}
    stems: dict[str, str] = dict(chapters) if chapters is not None else {}
    repo = _repo(tree)
    # Every path is compared with the corpus's, which are resolved.
    skills = [Skill(s.root.resolve(), s.profile) for s in tree]
    _all_named(skills, asked, stems)
    standards = [Standard.read(skill, asked, stems) for skill in skills]
    for std in standards:
        std.name_renames()
    rewrite = Rewrite(standards)
    corpus = Corpus(repo, standards, rewrite)
    _refuse(standards, corpus.cites)
    writes = dict(corpus.writes)
    for std in standards:
        if (
            renames := std.renames(corpus.renames.get(std.skill.renames_md))
        ) is not None:
            writes[std.skill.renames_md] = renames
    for std in standards:
        if std.relocated and (md := reprojected(std, writes)) is not None:
            writes[std.skill.skill_md] = md
    for std in standards:
        std.verify(writes, rewrite.swap(std))
    leftovers = [
        line
        for path, lines in corpus.leftovers.items()
        if path in writes
        for line in lines
    ]
    return Revision(
        repo,
        tuple(s.skill for s in standards),
        {k: v for s in standards for k, v in s.renamed.items()},
        sum(len(s.skill.chapter_rules) for s in standards),
        {k: v for s in standards for k, v in s.moves.items()},
        writes,
        tuple(sorted(set(leftovers + corpus.unnamed))),
        tuple(sorted(p for s in standards for p in s.deleted)),
    )


def _repo(tree: Tree) -> Path:
    """Return the repository every skill in `tree` sits in.

    A rewrite reaches the repository's `src/`, `tests/` and documents as
    well as its skills, so a tree outside one has nowhere to rewrite.
    """
    if not tree.skills:
        msg = "there is no standard to revise"
        raise ReviseError(msg)
    where = {s.root.parent.resolve() for s in tree}
    skills = where.pop()
    if (
        where
        or len(skills.parts) <= len(SKILLS.parts)
        or root_of(skills) / SKILLS != skills
    ):
        msg = f"the skills are not one repository's `{SKILLS}`"
        raise ReviseError(msg)
    return root_of(skills)


def _all_named(
    skills: Sequence[Skill], plan: Plan, chapters: Mapping[str, str]
) -> None:
    """Check each standard the plan names and chapter renamed exist."""
    prefixes = {s.prefix for s in skills}
    for rid in plan:
        if rid.standard not in prefixes:
            msg = f"{rid}: no standard being revised has the prefix {rid.standard}"
            raise ReviseError(msg)
    stems = {c.path.stem for s in skills for c in s.chapters}
    for old in chapters:
        if old not in stems:
            msg = f"no standard being revised has a chapter `{old}.md`"
            raise ReviseError(msg)


def _refuse(standards: Sequence[Standard], cites: Mapping[RuleId, list[Path]]) -> None:
    """Stop when a citation would name a rule it did not name before.

    Two ways. A citation of a rule the plan demotes or removes would
    name nothing, or — once dense numbering hands its ID on — the next
    rule down; whether it should name the lint, another rule, or nothing
    is a reading decision. And a citation of an ID that names no rule
    would come to name one if the renumbering gives that ID to a rule:
    left as it was, it silently cites that rule, and nothing afterwards
    can tell it from a correct one.
    """
    stranded = [
        f"{rid}, cited in {', '.join(map(str, cites[rid]))}, is "
        f"{print_becomes(std.gone[rid])} in the plan"
        for std in standards
        for rid in sorted(std.gone.keys() & cites.keys())
    ]
    captured = [
        f"{rid}, cited in {', '.join(map(str, cites[rid]))}, names no rule, and "
        f"would name the rule that is {owner} now"
        for std in standards
        for rid, owner in _owners(std, cites)
    ]
    reasons = []
    if stranded:
        reasons.append(
            "resolve these citations first; the plan takes their rules away:\n  "
            + "\n  ".join(stranded)
        )
    if captured:
        reasons.append(
            "resolve these citations first; renumbering would give each ID to "
            "another rule:\n  " + "\n  ".join(captured)
        )
    if reasons:
        raise ReviseError("\n".join(reasons))


def _owners(
    std: Standard, cites: Mapping[RuleId, list[Path]]
) -> Iterator[tuple[RuleId, RuleId]]:
    """Yield each cited ID naming no rule that would, and whose."""
    owner = {new: old for old, new in std.sigma.items()}
    for rid in sorted(cites):
        if rid in owner and rid.standard == std.skill.prefix and std.now(rid) is None:
            yield rid, owner[rid]
