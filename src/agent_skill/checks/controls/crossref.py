"""The controls of `crossref`."""

lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import crossref
from agent_skill.checks.controls.demo import (
    DELTA_ERRORS,
    DELTA_MD,
    built_delta,
    on_delta,
    on_demo,
)
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import (
    BV,
    RS,
    FixtureGoneError,
    append,
    each,
    edit,
    retype,
)
from agent_skill.layout import README, SKILL_MD
from agent_skill.profiles import bevy_style, rust_style
lazy from agent_skill.checks.controls.record import Edited

#: A line citing what is no rule, which `crossref.apparatus` must report
#: at the line it ends the README on.
APPARATUS_CITED: Final = "\nThe last assertion is ZS-ASSERT-93.\n"

_MD: Final = f"{BV}/{SKILL_MD}"

#: The head of bevy-style's departures table.
_DEPARTURES: Final = (
    f"| {rust_style.PROFILE.name} rule | Relation | {bevy_style.PROFILE.name} rule "
    "| Tier | Reason |\n"
)

#: The demo delta's departure row: its rule here, and the two tiers.
_DEPARTS: Final = "| DL-ERR-01 | [M!] → [M] |"

#: A line of a bevy-style example, and the same line followed by the
#: defect RS-OWN-33 forbids.
_TEST_BODY: Final = (
    "        let mut app = App::new();\n        app.add_plugins(HealthPlugin);"
)
_GUARD_HELD: Final = (
    f"{_TEST_BODY}\n        let _ = app.world().resource::<AppTypeRegistry>().read();"
)


def _unaccounted_anchor_rule(root: Path) -> Edited:
    """Inject an anchor's defect into the delta's examples, unsaid.

    `crossref` reaches its verdict by four branches over the same input,
    and an edit to `SKILL.md` trips the citation branch too: such a
    control reports two failures and passes on the citation one alone,
    so an unreachable anchor sweep would go unseen. The examples are
    edited instead.

    The rule is chosen for a property that could stop holding, so the
    property is asserted rather than assumed. RS-OWN-33 works because
    bevy-style never names it; the day it does, the injection is
    accounted for, and this control would pass while proving nothing.
    """
    if "RS-OWN-33" in (root / _MD).read_text():
        raise FixtureGoneError(_MD, "no mention of RS-OWN-33")
    return edit(f"{BV}/references/testing.md", _TEST_BODY, _GUARD_HELD)(root)


def _no_departures(root: Path) -> Edited:
    """Turn the delta's departures table into a paragraph of its rows.

    The anchor is the profile's, not the table's: deleting the table
    must leave the sweep of the anchor's patterns something to run. The
    rows stay as prose so the rules they name stay named: deleted
    outright, the anchor's patterns for those rules run and hit as well.
    """
    text = (root / _MD).read_text()
    if _DEPARTURES not in text:
        raise FixtureGoneError(_MD, _DEPARTURES)
    lines = text.partition(_DEPARTURES)[2].split("\n")
    end = next(i for i, line in enumerate(lines) if not line.startswith("|"))
    said = " ".join(c.strip() for row in lines[1:end] for c in row.split("|"))
    table = _DEPARTURES + "\n".join(lines[:end]) + "\n"
    return edit(_MD, table, f"{said}\n")(root)


CONTROLS: Final = (
    # The copy's README cites a rule past zig-style's last assertion;
    # its finding is at the README's last line, as a test holds it.
    Control(crossref.APPARATUS_CITATION, append(README.as_posix(), APPARATUS_CITED)),
    Control(
        crossref.DELTA_NO_TABLE,
        _no_departures,
        also={
            crossref.DEPARTS: (
                "each departing rule opens `Departs from <ID>.`, and the table and "
                "the openings are one set of pairs, so with no table each opening "
                "is a pair no row states"
            )
        },
    ),
    # Added beside the rules the delta names rather than in place of
    # one: renaming the override row's `RS-API-18` would also stop the
    # delta naming that rule, so the anchor sweep would run its pattern,
    # hit, and fire with the citation branch gone.
    Control(
        crossref.FOREIGN_CITATION,
        edit(
            _MD,
            "And RS-NAME-02 holds as it stands:",
            "And RS-NAME-02 holds as it stands, as RS-API-99 does:",
        ),
    ),
    # The departure row's rule here, renumbered past the last rule.
    on_demo(
        crossref.OVERRIDE_TARGET,
        each(
            built_delta,
            edit(DELTA_MD, _DEPARTS, _DEPARTS.replace("DL-ERR-01", "DL-ERR-99")),
        ),
        also={
            crossref.DEPARTS: (
                "the row and the rule's opening are one pair, so a row naming a rule "
                "that is not here is a pair no rule opens, and the rule's opening one "
                "no row states"
            )
        },
    ),
    Control(crossref.ANCHOR_EMPTY_CORPUS, retype(BV, bevy_style.PROFILE.languages[0])),
    Control(
        crossref.ANCHOR_NO_ANSWER,
        edit(
            f"{RS}/references/ownership.md",
            "borrow_mut|enter|read|write)\\('`",
            "borrow_mut|enter|read|write)('`",
        ),
    ),
    Control(crossref.ANCHOR_HIT, _unaccounted_anchor_rule),
    on_delta(
        crossref.RELATION,
        edit(DELTA_MD, "| DS-ERR-01 | tightens |", "| DS-ERR-01 | replaces |"),
    ),
    # The row says the tier did not move, and the rule moved it.
    on_delta(crossref.DEPARTURE_TIER, edit(DELTA_MD, "[M!] → [M]", "[M!] → [M!]")),
    # A departure that says not why: the law the abstract standard's
    # realizations are held to as well.
    on_delta(
        crossref.DEPARTURE_REASON,
        edit(
            DELTA_MD,
            "| [M!] → [M] | every delta program is a library, so no caller is ever "
            "absent |",
            "| [M!] → [M] | |",
        ),
    ),
    # The rule no longer says what it departs from.
    on_delta(
        crossref.DEPARTS,
        edit(DELTA_ERRORS, "Departs from DS-ERR-01. A caller", "A caller"),
    ),
    # `[M!]` scoped in words of the delta's own.
    on_delta(
        crossref.REDEFINES,
        edit(
            DELTA_MD,
            '**Code is "library"** — if it is published.',
            '**Code is "library"** — if it is published or long-running.',
        ),
    ),
)
