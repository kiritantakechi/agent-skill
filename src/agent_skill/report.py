"""What a check produces, and how it is shown.

A check returns findings. It does not print and it does not exit, so the
same function backs a command-line report, a pytest assertion, and a
negative control that asserts the check *can* fail.
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import override
lazy from collections.abc import Collection
lazy from typing import Final

lazy from agent_skill.ids import Location


class Level(Enum):
    """A finding blocks, informs, or says that the check could not look.

    The third because a check that cannot run looks exactly like a check
    that passes: a zig probe in code the compiler never analyzes reports
    every symbol present, a fake one included, and clippy exits 0 on a
    warning. `UNRUN` blocks like `FAIL` but reads differently, because
    "there is a defect here" and "nobody looked" call for different
    actions.
    """

    FAIL = "FAIL"
    UNRUN = "unrun"
    NOTE = "note"


#: A check's name, as the command line spells it: `shared-text`.
_CHECK: Final = re.compile(r"[a-z][a-z0-9-]*")

#: A branch's name within its check, as Python spells a name:
#: `disabled_code`.
_NAME: Final = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True, slots=True)
class Branch:
    """The place in a check a finding comes from: `layout.canonical`.

    A negative control is named for the branch it exists to make fire,
    so a finding has to say which branch produced it. A branch reports
    at one level, so which branches can fail a run is read off the
    branches rather than off the sites that report them. It is printed,
    and never read back.
    """

    check: str
    name: str
    level: Level

    def __post_init__(self) -> None:
        """Refuse a name its own printer could not spell."""
        if not (_CHECK.fullmatch(self.check) and _NAME.fullmatch(self.name)):
            msg = f"not a branch: {self!r}"
            raise ValueError(msg)

    @override
    def __str__(self) -> str:
        """Return `check.name`."""
        return f"{self.check}.{self.name}"


@dataclass(frozen=True, slots=True)
class Finding:
    """One thing a check found: what it says, where, and which branch.

    `where` is printed by `Location`'s one printer.
    """

    message: str
    where: Location
    branch: Branch

    @property
    def level(self) -> Level:
        """What the finding does to the run, as its branch says."""
        return self.branch.level

    @override
    def __str__(self) -> str:
        """Return the message, led by `where` when it names anything."""
        where = str(self.where)
        return f"{where}: {self.message}" if where else self.message


@dataclass(frozen=True, slots=True)
class Result:
    """What one check found."""

    name: str
    findings: tuple[Finding, ...]

    @property
    def fails(self) -> list[Finding]:
        """The findings that name a defect."""
        return [f for f in self.findings if f.level is Level.FAIL]

    @property
    def unrun(self) -> list[Finding]:
        """The findings that say the check could not look."""
        return [f for f in self.findings if f.level is Level.UNRUN]

    @property
    def notes(self) -> list[Finding]:
        """The findings that only inform."""
        return [f for f in self.findings if f.level is Level.NOTE]

    @property
    def ok(self) -> bool:
        """Green means every check ran and every one of them passed.

        Work that could not be done is not work that succeeded, so
        `UNRUN` withholds the pass exactly as `FAIL` does.
        """
        return not self.fails and not self.unrun

    def within(self, skills: Collection[str]) -> Result:
        """Keep only the findings in one of `skills`, or in no skill.

        A finding in no skill is about the repository or the run, so no
        selection of skills leaves it out.
        """
        kept = (f for f in self.findings if f.where.skill in {None, *skills})
        return Result(self.name, tuple(kept))
