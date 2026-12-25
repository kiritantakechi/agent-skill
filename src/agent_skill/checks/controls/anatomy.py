"""The controls of `anatomy`."""

import re
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import anatomy
from agent_skill.checks.controls.demo import DEMO_ERRORS, EXIT_CHECK, on_demo
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    DATA,
    PY,
    TESTING,
    FixtureGoneError,
    append,
    defect,
    drop_line,
    each,
    edit,
    section_of,
    write,
)
lazy from agent_skill.checks.controls.record import Edited

#: The Why of the demo's DS-ERR-02, whose Check is `EXIT_CHECK`.
_HOST_WHY: Final = (
    "**Why:** a library that stops its host takes the decision from the one place "
    "that can make it."
)

#: python-style's output chapter, and the relaxed form of its `[M!]`
#: PS-OUT-04.
_OUTPUT: Final = f"{PY}/references/output.md"
_DISPLAY: Final = "*Relaxed form:* `replace` at a display boundary, without a comment."


@defect
def _off_by_one(root: Path, rel: str, up: str, down: str) -> Edited:
    """Miscount a map: one more rule in `up`, one fewer in `down`.

    The counts are read from the file, so a move between chapters leaves
    the control standing.
    """
    text = (root / rel).read_text()
    edited: Edited = ()
    for family, step in ((up, 1), (down, -1)):
        found = re.search(rf"`PS-{family}` \((\d+)\)", text)
        if found is None:
            raise FixtureGoneError(rel, f"PS-{family} count")
        count = int(found.group(1)) + step
        edited += edit(rel, found.group(0), f"`PS-{family}` ({count})")(root)
    return edited


def _why_at(root: Path, rel: str, rid: str) -> tuple[str, int, int]:
    """Return a chapter's text, and where rule `rid`'s Why spans."""
    text, start, end = section_of(root, rel, rid)
    at = text.find("\n**Why:**", start, end) + 1
    if not at:
        raise FixtureGoneError(rel, f"{rid}'s Why")
    return text, at, text.find("\n\n", at)


@defect
def _why(root: Path, rel: str, rid: str, why: str) -> Edited:
    """Replace rule `rid`'s Why with `why`, a paragraph of one line."""
    text, start, end = _why_at(root, rel, rid)
    return write(rel, f"{text[:start]}**Why:** {why}{text[end:]}")(root)


@defect
def _why_copied(root: Path, rel: str, source: str, rid: str) -> Edited:
    """Replace rule `rid`'s Why with rule `source`'s."""
    text, start, end = _why_at(root, rel, source)
    said = " ".join(text[start:end].split()).removeprefix("**Why:** ")
    return _why(rel, rid, said)(root)


@defect
def _contents_swapped(root: Path, rel: str, first: str, second: str) -> Edited:
    """Swap the contents lines of two rules listed in a row."""
    lines = (root / rel).read_text().splitlines(keepends=True)
    at = next((i for i, ln in enumerate(lines) if ln.startswith(f"  - {first} ")), None)
    if at is None or not lines[at + 1].startswith(f"  - {second} "):
        raise FixtureGoneError(rel, f"{first} then {second} in the contents")
    lines[at], lines[at + 1] = lines[at + 1], lines[at]
    return write(rel, "".join(lines))(root)


#: `PS-MIG-09`, uncited, renamed to an ID `async.md` holds. The map
#: moves with it, so only the duplicate is wrong.
_DUPLICATED: Final = each(
    edit(f"{PY}/references/migration.md", "PS-MIG-09 [M]", "PS-ASYNC-01 [M]", 2),
    edit(f"{PY}/SKILL.md", "`PS-MIG` (9)", "`PS-MIG` (8)"),
    edit(f"{PY}/SKILL.md", "`PS-ASYNC` (8)", "`PS-ASYNC` (9)"),
)

CONTROLS: Final = (
    Control(
        anatomy.BOLD_DEFINITIONS, append(TESTING, "\n**PS-TEST-01** is defined here.\n")
    ),
    Control(anatomy.DUPLICATE, _DUPLICATED),
    Control(
        anatomy.CONTENTS_MISSING,
        drop_line(TESTING, "  - PS-TEST-27 [M]"),
        also={
            anatomy.CONTENTS_ORDER: (
                "a contents list missing an entry differs from the headings, "
                "which is how its order is compared"
            )
        },
    ),
    Control(
        anatomy.CONTENTS_TIER, edit(TESTING, "  - PS-TEST-27 [M]", "  - PS-TEST-27 [S]")
    ),
    Control(
        anatomy.CONTENTS_TITLE,
        edit(
            TESTING, "in a test run on several threads", "in a test run on many threads"
        ),
    ),
    Control(
        anatomy.NO_RELAXED,
        edit(
            _OUTPUT,
            "*Relaxed form:* `replace` at a display boundary",
            "Outside a library, `replace` at a display boundary",
        ),
    ),
    Control(
        anatomy.RELAXED_LABEL,
        edit(
            _OUTPUT,
            "*Relaxed form:* `replace` at a display boundary",
            "**Relaxed form:** `replace` at a display boundary",
        ),
        also={
            anatomy.STRAY: (
                "a label the rule shape has no element for is a block no element "
                "holds, so the normal form reads it as stray as well"
            )
        },
    ),
    # An `[M!]` rule's relaxed form, moved after its Why: one on any
    # other rule is `relaxed_tier`'s.
    Control(
        anatomy.RELAXED_ORDER,
        each(
            edit(_OUTPUT, f"{_DISPLAY}\n\n", ""),
            edit(
                _OUTPUT,
                "process without one is the finding.\n",
                f"process without one is the finding.\n\n{_DISPLAY}\n",
            ),
        ),
    ),
    Control(
        anatomy.RESTATES_RULE,
        _why(
            TESTING,
            "PS-TEST-27",
            "pytest itself is not thread-safe: those fixtures are not safe to use "
            "from several threads, and the maintainers have said they do not "
            "intend to make pytest so.",
        ),
    ),
    Control(
        anatomy.CONTENTS_ORDER, _contents_swapped(TESTING, "PS-TEST-26", "PS-TEST-27")
    ),
    Control(
        anatomy.SHARED_TITLE,
        edit(
            DATA,
            "ZS-DATA-26 [M] Return the lowest-dimensionality type "
            "that can carry the answer",
            "ZS-DATA-26 [M] Reference long-lived elements by handle, not by pointer",
            2,
        ),
    ),
    # A rule with no Why.
    Control(
        anatomy.UNSTATED,
        edit(
            f"{PY}/references/naming.md",
            "**Why:** casing carries information",
            "Casing carries information",
        ),
    ),
    Control(
        anatomy.ABBREVIATED,
        edit(
            f"{PY}/references/naming.md",
            "`self` and `cls` always, never renamed.",
            "`self` and `cls` always, never renamed (PS-NAME-02, -03).",
        ),
    ),
    Control(anatomy.DANGLING, append(TESTING, "\nSee PS-TEST-99.\n")),
    Control(anatomy.MISSING_FILE, append(TESTING, "\nSee `references/nowhere.md`.\n")),
    Control(
        anatomy.WRONG_CHAPTER,
        append(TESTING, "\nSee `references/api.md` PS-TEST-01.\n"),
        also={
            anatomy.PATH_CITATION: (
                "a standard cites no rule behind a chapter's path, so the wrong "
                "path is a path as well"
            )
        },
    ),
    # A family listed twice: each agrees, and the sum does not.
    Control(
        anatomy.MAP_TOTAL,
        edit(
            f"{PY}/SKILL.md",
            "Load the chapter you need;",
            "`PS-MIG` (9) is the history. Load the chapter you need;",
        ),
    ),
    # Two families off by one each way, so the total still agrees.
    Control(anatomy.MAP_FAMILY, _off_by_one(f"{PY}/SKILL.md", "NAME", "TYPE")),
    Control(
        anatomy.NEAR_DUPLICATE_TEXT,
        _why_copied(TESTING, "PS-TEST-26", "PS-TEST-27"),
    ),
    Control(
        anatomy.BELOW_TARGET,
        edit(
            f"{PY}/references/naming.md",
            "`self` and `cls` always, never renamed.",
            "`self` and `cls` always, never renamed (stable since 3.9).",
        ),
    ),
    # Words, not a line break: a Why is measured as filled, so a break
    # inside it adds no line.
    Control(
        anatomy.WHY_LENGTH,
        edit(
            f"{PY}/references/api.md",
            "**Why:** without it the public surface is",
            "**Why:** one sentence more, long enough that no filling of this "
            "paragraph keeps it to three lines. Without it the public surface is",
        ),
    ),
    # The chapter's last rule, cited nowhere but its heading and its
    # contents line, so moving its number leaves no dangling citation
    # behind.
    Control(
        anatomy.NUMBERING,
        edit(f"{PY}/references/migration.md", "PS-MIG-09 [M]", "PS-MIG-17 [M]", 2),
    ),
    on_demo(
        anatomy.RESTATED_TITLE,
        edit(
            DEMO_ERRORS,
            "A caller decides what a failure means",
            "Return an error for a failure the caller can handle: a caller decides "
            "what a failure means",
        ),
    ),
    # The Check before the Why, which `fmt` would put back.
    on_demo(
        anatomy.ELEMENT_ORDER,
        edit(
            DEMO_ERRORS,
            f"{_HOST_WHY}\n\n{EXIT_CHECK}\n",
            f"{EXIT_CHECK}\n\n{_HOST_WHY}\n",
        ),
    ),
    on_demo(
        anatomy.STRAY,
        edit(
            DEMO_ERRORS,
            "open(path) -> File\n```\n",
            "open(path) -> File\n```\n\nThe second example is the defect.\n",
        ),
    ),
    # A second BAD, where a GOOD was.
    on_demo(
        anatomy.POLARITY,
        edit(DEMO_ERRORS, "// verified — GOOD\n", "// verified — BAD\n"),
    ),
    on_demo(
        anatomy.RELAXED_TIER,
        edit(
            DEMO_ERRORS,
            "**Why:** a library that stops its host",
            "*Relaxed form:* a program may stop.\n\n"
            "**Why:** a library that stops its host",
        ),
    ),
    on_demo(
        anatomy.QUOTED_CITATION,
        edit(DEMO_ERRORS, "as DS-ERR-01 says", "as `DS-ERR-01` says"),
    ),
    on_demo(
        anatomy.PATH_CITATION,
        edit(
            DEMO_ERRORS, "as DS-ERR-01 says", "as `references/errors.md` DS-ERR-01 says"
        ),
    ),
    # A pattern no one runs.
    on_demo(
        anatomy.PROSE_GREP,
        edit(
            DEMO_ERRORS,
            "**Check:** read each function that can fail;",
            "**Check:** grep for `exit` in each function that can fail;",
        ),
    ),
    on_demo(
        anatomy.LOCAL_SCOPE,
        edit(
            DEMO_ERRORS,
            "so the function that meets one reports it.",
            "so the function that meets one reports it. `[M!]` applies to libraries.",
        ),
    ),
    # Heading and contents line alike, so only the mood is wrong.
    on_demo(
        anatomy.ADVICE_TITLE,
        edit(
            DEMO_ERRORS,
            "[M] Never stop the program from a library",
            "[M] Prefer not to stop the program from a library",
            2,
        ),
    ),
)
