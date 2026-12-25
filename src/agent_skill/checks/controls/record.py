"""What a control is, and the branches `controls` reports through."""

from dataclasses import dataclass
from pathlib import Path
lazy from collections.abc import Callable, Mapping
lazy from typing import Final

from agent_skill.report import Branch, Level
lazy from agent_skill.profiles import Profile

# The branches a finding of this check comes from. A finding of it is
# about the controls in the harness, so it lies in no skill.
GONE: Final = Branch("controls", "gone", Level.FAIL)
UNEXERCISED: Final = Branch("controls", "unexercised", Level.UNRUN)
SILENT: Final = Branch("controls", "silent", Level.FAIL)
BESIDE: Final = Branch("controls", "beside", Level.FAIL)
ELSEWHERE: Final = Branch("controls", "elsewhere", Level.FAIL)
EMPTY_CORPUS: Final = Branch("controls", "empty_corpus", Level.FAIL)

#: The files a defect touched, each by its path from the root.
type Edited = tuple[str, ...]

#: One defect: given the root of a throwaway copy of the repository, it
#: edits the copy and returns the files it touched.
type Defect = Callable[[Path], Edited]


@dataclass(frozen=True, slots=True)
class Control:
    """A defect to inject, and the branch that must report it.

    `inject` edits a throwaway copy; a per-skill check then reads only
    the skills it touched. `also` names each other branch of the check
    the defect cannot help reaching, with why: any other branch
    reporting it fails the control.

    `profiles` reads a skill of the copy with a profile of its own, by
    the skill's name, in place of the one `PROFILES` gives: the demo
    standard's, which no skill ships with (`demo`).
    """

    branch: Branch
    inject: Defect
    also: Mapping[Branch, str] = frozendict()
    profiles: Mapping[str, Profile] = frozendict()
