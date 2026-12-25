"""What a check is, and how a function becomes one."""

import inspect
from dataclasses import dataclass
lazy from collections.abc import Callable, Collection, Iterable, Iterator, Mapping

from agent_skill.report import Finding, Result
lazy from agent_skill.model import Skill, Tree


@dataclass(frozen=True, slots=True)
class PerSkill:
    """A check about one skill, as a check of the whole tree.

    `per_skill` makes one; this is the only place the two shapes meet.
    Every finding it makes while reading a skill lies in that skill, so
    reading fewer skills drops only findings no one asked for: that is
    what lets `--skill` and the controls read less.
    """

    each: Callable[[Skill], Iterable[Finding]]

    def __call__(self, tree: Tree) -> Iterator[Finding]:
        """Yield what `each` finds in `tree`, skill by skill."""
        for skill in tree:
            yield from self.each(skill)

    @property
    def __wrapped__(self) -> Callable[[Skill], Iterable[Finding]]:
        """The function lifted, as `inspect.unwrap` asks for it."""
        return self.each


def per_skill(each: Callable[[Skill], Iterable[Finding]]) -> PerSkill:
    """Lift `each`, a check of one skill, to a check of the tree."""
    return PerSkill(each)


@dataclass(frozen=True, slots=True)
class Check:
    """A check: its name, its label, and what it runs."""

    name: str
    label: str
    #: a function of the tree, and of what else `run` passes it by name
    fn: Callable[..., Iterable[Finding]]
    slow: bool = False  #: needs cargo or zig
    #: External binaries without which this check cannot look.
    #:
    #: Declared rather than inferred, because inference cannot see an
    #: indirection: `pins` asks `have(tool)` in a loop over a tuple, so
    #: reading the source finds `uv` and misses `ruff`, `ty`, `pytest`
    #: and `rg`. The guarantee that a missing tool withholds the pass
    #: runs over what is declared here; `test_unrun` cross-checks it
    #: against what the source does name, so forgetting to declare one
    #: is a failure rather than a gap.
    needs: tuple[str, ...] = ()
    #: What the documented row for this check must say it covers, when
    #: that is a rule over a set that changes — every branch, except
    #: those exempted — rather than the set itself. A row stating a
    #: count, or an "every", goes stale the next time the set changes
    #: and nobody edits the table. "" for a row that may say anything.
    covers: str = ""

    @property
    def reads_one_skill(self) -> bool:
        """Is this a check of one skill at a time, lifted?"""
        return isinstance(self.fn, PerSkill)

    def of(self, skill: Skill) -> list[Finding]:
        """Return what this check finds in `skill`, read alone."""
        return list(self.fn(Tree.of([skill])))

    def run(
        self,
        tree: Tree,
        checks: Mapping[str, Check],
        *,
        about: Collection[str] = (),
        fast: bool = False,
    ) -> Result:
        """Run this check over `tree` and collect what it finds.

        `about` names the skills the caller wants findings in, every one
        when empty. A per-skill check then reads only those of them the
        tree holds; any other check reads the whole tree, since what it
        says about one skill depends on the others. Nothing is filtered
        here: `Result.within` is the filter.

        `checks`, every check there is, and `fast`, whether the run
        leaves the slow ones out, reach only a check whose signature
        names them: one that is about the checks themselves.
        """
        wanted = {s.name for s in tree} & set(about)
        read = tree.only(wanted) if wanted and self.reads_one_skill else tree
        taken = inspect.signature(self.fn).parameters
        said = {"checks": checks, "fast": fast}
        found = self.fn(read, **{k: v for k, v in said.items() if k in taken})
        return Result(self.name, tuple(found))


def check(
    name: str,
    label: str,
    *,
    slow: bool = False,
    needs: tuple[str, ...] = (),
    covers: str = "",
) -> Callable[[Callable[..., Iterable[Finding]]], Check]:
    """Make the decorated function of the tree the check called `name`.

    A check of one skill is lifted first: `@check(...)` above
    `@per_skill`. Nothing is registered: `CHECKS` lists every check.
    """

    def wrap(fn: Callable[..., Iterable[Finding]]) -> Check:
        return Check(name, label, fn, slow, needs, covers)

    return wrap
