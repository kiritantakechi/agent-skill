"""The controls of `plugin`."""

lazy from pathlib import Path
lazy from typing import Final

from agent_skill.checks import plugin
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import LICENSE, drop_line, edit, remove
from agent_skill.layout import CHANGELOG, PLUGIN, SKILL_MD, SKILLS
lazy from agent_skill.checks.controls.record import Edited

_CLAUDE: Final = (PLUGIN / plugin.CLAUDE_MANIFEST).as_posix()
_ANTIGRAVITY: Final = (PLUGIN / plugin.ANTIGRAVITY_MANIFEST).as_posix()
_MARKETPLACE: Final = plugin.MARKETPLACE.as_posix()

#: Why the validator refuses what `plugin`'s own branches report: it
#: warns on it, and `--strict` fails on a warning.
_STRICT: Final = "`claude plugin validate --strict` warns on it, and fails on a warning"

#: Why a defect in a field both plugin manifests state reaches
#: `antigravity_drift` too: Antigravity's still states it as it was.
_SHARED: Final = (
    "Antigravity's manifest still states the field as it was, so the two differ"
)


def _dangling_skill_md(root: Path) -> Edited:
    """Make a skill directory whose `SKILL.md` is a link to nothing."""
    ghost = SKILLS / "ghost-style"
    (root / ghost).mkdir()
    (root / ghost / SKILL_MD).symlink_to("nowhere.md")
    return ((ghost / SKILL_MD).as_posix(),)


CONTROLS: Final = (
    # A manifest that is there and does not parse is unread, as a
    # missing one is: it fails, rather than passing with no finding.
    Control(
        plugin.UNREAD,
        edit(_CLAUDE, '"name": "style-standards",', '"name": "style-standards",,'),
    ),
    Control(
        plugin.SKILLS_DIFFER, _dangling_skill_md, also={plugin.CLAUDE_VALIDATE: _STRICT}
    ),
    Control(
        plugin.CLAUDE_NAME,
        edit(_CLAUDE, '"name": "style-standards"', '"name": "style-standard"'),
        also={plugin.ANTIGRAVITY_DRIFT: _SHARED},
    ),
    Control(
        plugin.CLAUDE_VERSION,
        drop_line(_CLAUDE, '  "version": '),
        also={plugin.CLAUDE_VALIDATE: _STRICT, plugin.ANTIGRAVITY_DRIFT: _SHARED},
    ),
    # A version bumped with nothing said of it: the newest heading goes,
    # and what stood under it is above every version.
    Control(plugin.CHANGELOG_ENTRY, drop_line(CHANGELOG.as_posix(), "## ")),
    Control(plugin.CLAUDE_LICENSE, remove(LICENSE)),
    Control(
        plugin.CLAUDE_DISPLAY_NAME,
        drop_line(_CLAUDE, '  "displayName": '),
        also={plugin.ANTIGRAVITY_DRIFT: _SHARED},
    ),
    # An icon that no `icon` field names.
    Control(plugin.CLAUDE_ICON, drop_line(_CLAUDE, '  "icon": ')),
    Control(
        plugin.CLAUDE_VALIDATE,
        edit(
            _CLAUDE,
            '"homepage": "https://github.com/kiritantakechi/agent-skill",',
            '"homepage": 7,',
        ),
        also={plugin.ANTIGRAVITY_DRIFT: _SHARED},
    ),
    # A field Claude Code's marketplace entry states, copied into
    # Antigravity's manifest, whose schema is closed.
    Control(
        plugin.ANTIGRAVITY_SCHEMA,
        edit(_ANTIGRAVITY, '  "logo": ', '  "category": "development",\n  "logo": '),
    ),
    # A release that moves the Claude Code manifest's version and not
    # Antigravity's: Antigravity installs then never see the update.
    Control(plugin.ANTIGRAVITY_DRIFT, drop_line(_ANTIGRAVITY, '  "version": ')),
    # The field Claude Code calls `icon`, and Antigravity `logo`.
    Control(plugin.ANTIGRAVITY_LOGO, drop_line(_ANTIGRAVITY, '  "logo": ')),
    Control(
        plugin.MARKET_ENTRY,
        edit(_MARKETPLACE, '"name": "style-standards"', '"name": "style-standard"'),
    ),
    Control(
        plugin.MARKET_SOURCE,
        edit(
            _MARKETPLACE,
            '"source": "./plugins/style-standards"',
            '"source": "./plugins/style-standards/"',
        ),
    ),
    Control(
        plugin.MARKET_VERSION,
        edit(
            _MARKETPLACE,
            '"name": "style-standards",',
            '"name": "style-standards",\n      "version": "1.0.0",',
        ),
    ),
)
