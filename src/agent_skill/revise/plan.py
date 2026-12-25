"""What a revision is asked for, and a plan as a file states it."""

from collections.abc import Mapping
from dataclasses import dataclass
lazy from typing import Final

from agent_skill.doc.chapter import Demoted, LintRow, Removed
from agent_skill.errors import HarnessError
from agent_skill.ids import RuleId
lazy from agent_skill.model import Skill


@dataclass(frozen=True, slots=True)
class Moved:
    """A rule moved to another chapter of its standard, and where in it.

    `chapter` is the stem of the chapter it goes to, `references/x.md`
    as `x`. `after` is the rule it follows there, or the title of the
    section it opens, `## Streams` as `Streams`. A chapter the standard
    does not ship is created, in the chapter template, with its scope
    left for its author to write. The rule takes the target family's
    code, and dense renumbering closes both families.
    """

    chapter: str
    after: RuleId | str


#: What a plan says an old ID becomes: the rule it merges into, the
#: lint-table row that replaces it, its removal and why, or the place
#: it moves to. A row is whole, since a demotion may have to add it;
#: the rename table records its tool and lint, `Demoted`, which is all
#: a table cell says. A moved rule is renumbered, so its row is its new
#: ID.
type Becomes = RuleId | LintRow | Removed | Moved


#: Some chapter rules, each with what it becomes. Every other rule is
#: kept, and dense renumbering closes the plan.
type Plan = Mapping[RuleId, Becomes]


class ReviseError(HarnessError):
    """The revision cannot be done as asked; nothing was written."""


class PlanError(ReviseError, ValueError):
    """What was given as a plan is not one."""


# ------------------------------------------------------------------
# a plan, as a file states it


#: The five things a plan's entry can say, each the key of its object.
KINDS: Final = ("rows", "lint", "merge", "remove", "move")

#: What each kind of entry holds, said as the refusal of anything else.
_SHAPES: Final = frozendict(
    {
        "rows": "rows are [[tool, lint, level, forbids]]: the one row the rule becomes",
        "lint": "a lint is [tool, lint]",
        "merge": "a merge names the rule it went into",
        "remove": "a removal needs its reason",
        "move": (
            'a move names the chapter and what the rule follows there: {"move": '
            '"<chapter>", "after": "<rule ID>"}, or "after": "## <section>" to open it'
        ),
    }
)


#: How a move's `after` names a section, rather than a rule.
_HEADING: Final = "## "


def read_plan(raw: object, skill: Skill) -> Plan:
    """Read `raw`, a plan as `json.loads` reads it, as its plan.

    It maps each rule ID to an object holding one of `KINDS`: `{"rows":
    [[tool, lint, level, forbids]]}`, the row the rule becomes;
    `{"lint": [tool, lint]}`, a row `skill` lists already; `{"merge":
    "ID"}`, the rule it was folded into; `{"remove": "reason"}`; or
    `{"move": "stem", "after": "ID"}`, the chapter it moves to and the
    rule it follows there, `"after": "## Title"` for the first rule of
    that section. Anything else stops here, before a rule is read.
    """
    if not isinstance(raw, Mapping) or not raw:
        msg = "a plan is a JSON object naming at least one rule"
        raise PlanError(msg)
    return dict(_read(str(key), what, skill) for key, what in raw.items())


def _read(key: str, what: object, skill: Skill) -> tuple[RuleId, Becomes]:
    """Return the rule one entry of a plan names, and what it becomes.

    A `lint` entry names a row by its key alone, so the row is the one
    `skill` lists.
    """
    rid = RuleId.try_parse(key)
    if rid is None:
        msg = f"{key}: not a rule ID"
        raise PlanError(msg)
    kind, becomes = _entry(what)
    if becomes is None:
        shape = _SHAPES.get(kind, f"say exactly one of {', '.join(KINDS)}")
        msg = f"{rid}: {shape}"
        raise PlanError(msg)
    if not isinstance(becomes, Demoted):
        return rid, becomes
    for _, row in skill.tool_rows:
        if (row.tool, row.lint) == (becomes.tool, becomes.lint):
            return rid, row
    msg = f"{rid}: no chapter lists the lint `{becomes.tool}:{becomes.lint}`"
    raise PlanError(msg)


def _entry(what: object) -> tuple[str, Becomes | Demoted | None]:
    """Return the kind of thing one entry says, and what it says.

    None for an entry that is not in its kind's shape (`_SHAPES`), and
    "" for one that is of no kind.
    """
    said: tuple[str, Becomes | Demoted | None] = ("", None)
    match what:
        case {"move": str(chapter), "after": str(after), **rest} if not rest:
            said = "move", _move(chapter, after)
        case {"move": _}:
            said = "move", None
        case {"rows": [[str(tool), str(lint), str(level), str(forbids)]], **rest} if (
            not rest
        ):
            said = "rows", LintRow(tool, lint, level, forbids)
        case {"lint": [str(tool), str(lint)], **rest} if not rest:
            said = "lint", Demoted(tool, lint)
        case {"merge": str(into), **rest} if not rest:
            said = "merge", RuleId.try_parse(into)
        case {"remove": str(reason), **rest} if not rest and reason.strip():
            said = "remove", Removed(reason.strip())
        case {**entry} if len(entry) == 1:
            said = str(next(iter(entry))), None
        case _:
            pass
    return said


def _move(chapter: str, after: str) -> Moved | None:
    """Return a move after a rule's ID, or opening `## Title`."""
    if after.startswith(_HEADING) and (title := after.removeprefix(_HEADING).strip()):
        return Moved(chapter, title)
    rid = RuleId.try_parse(after)
    return Moved(chapter, rid) if rid is not None else None
