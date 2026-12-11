"""The Claude Code plugin the skills ship as, against its manifests.

The skills reach a reader as the `style-standards` plugin, installed
from this repository's marketplace. Two JSON files describe it, and
nothing read them: a skill added beside the others, a version stated
twice, or a manifest naming a path that moved would ship as written. So
the manifests are held to the layout and the skills, and Claude Code's
own validator runs over both.
"""

import json
from pathlib import Path
lazy from collections.abc import Iterator

from agent_skill.checks import check
from agent_skill.ids import Location
from agent_skill.layout import PLUGIN, SKILLS
from agent_skill.proc import have, run
from agent_skill.report import Level, declare, fail, unrun
lazy from agent_skill.model import Tree
lazy from agent_skill.report import Finding

#: Where Claude Code reads each manifest, relative to what it describes.
MANIFEST = Path(".claude-plugin") / "plugin.json"
MARKETPLACE = Path(".claude-plugin") / "marketplace.json"

#: Each manifest, where a finding about it lies.
AT_MANIFEST = Location(file=(PLUGIN / MANIFEST).as_posix())
AT_MARKETPLACE = Location(file=MARKETPLACE.as_posix())

# The branches a finding of this check comes from.
UNREAD = declare("plugin", "unread", Level.FAIL)
SKILLS_DIFFER = declare("plugin", "skills", Level.FAIL)
MANIFEST_NAME = declare("plugin", "manifest_name", Level.FAIL)
MANIFEST_VERSION = declare("plugin", "manifest_version", Level.FAIL)
MANIFEST_LICENSE = declare("plugin", "manifest_license", Level.FAIL)
MANIFEST_DISPLAY_NAME = declare("plugin", "manifest_display_name", Level.FAIL)
MANIFEST_ICON = declare("plugin", "manifest_icon", Level.FAIL)
MARKET_ENTRY = declare("plugin", "market_entry", Level.FAIL)
MARKET_SOURCE = declare("plugin", "market_source", Level.FAIL)
MARKET_VERSION = declare("plugin", "market_version", Level.FAIL)
CLAUDE_ABSENT = declare("plugin", "claude_absent", Level.UNRUN)
VALIDATE = declare("plugin", "validate", Level.FAIL)


@check(
    "plugin",
    "the plugin and marketplace manifests, against the skills",
    needs=("claude",),
)
def plugin(tree: Tree) -> Iterator[Finding]:
    """Check the manifests agree with the layout, and the validator."""
    if (root := tree.repository) is None:
        return
    manifest, unread = _load(root / PLUGIN / MANIFEST)
    market, unread_market = _load(root / MARKETPLACE)
    # Every path that read nothing is reported. Only a missing file used
    # to be: one that was there and did not parse, or parsed to a list,
    # returned with no finding at all, and the check passed having held
    # nothing to the layout.
    for where, problem in ((AT_MANIFEST, unread), (AT_MARKETPLACE, unread_market)):
        if problem:
            yield fail(problem, where, UNREAD)
    if manifest is None or market is None:
        return
    yield from _manifest(manifest, root)
    yield from _marketplace(market)
    shipped = {p.parent.name for p in (root / SKILLS).glob("*/SKILL.md")}
    if shipped != {s.name for s in tree}:
        yield fail(
            f"the plugin ships {sorted(shipped)}, and the checks read "
            f"{sorted(s.name for s in tree)}",
            Location(file=SKILLS.as_posix()),
            SKILLS_DIFFER,
        )
    yield from _validate(root)


def _load(path: Path) -> tuple[dict[str, object] | None, str]:
    """Return the manifest as an object, or None and why it is not."""
    try:
        text = path.read_text()
    except OSError:
        return None, "is missing"
    try:
        loaded = json.loads(text)
    except ValueError as e:
        return None, f"is not JSON: {e}"
    if not isinstance(loaded, dict):
        return None, "is JSON, but not an object"
    return {str(key): value for key, value in loaded.items()}, ""


def _manifest(manifest: dict[str, object], root: Path) -> Iterator[Finding]:
    """Check the plugin: name, version, license, label and icon."""
    where = AT_MANIFEST
    if manifest.get("name") != PLUGIN.name:
        yield fail(
            f"names the plugin {manifest.get('name')!r}, not {PLUGIN.name!r}",
            where,
            MANIFEST_NAME,
        )
    if not manifest.get("version"):
        yield fail(
            "states no `version`, so an update cannot reach anyone",
            where,
            MANIFEST_VERSION,
        )
    if not manifest.get("license") or not (root / "LICENSE").is_file():
        yield fail(
            "needs both a `license` and a LICENSE file at the root",
            where,
            MANIFEST_LICENSE,
        )
    # `name` is the id, kebab-case and permanent; what a listing shows a
    # reader is `displayName`, and without one it shows the id.
    if not manifest.get("displayName"):
        yield fail(
            "states no `displayName`, so every listing shows the id instead",
            where,
            MANIFEST_DISPLAY_NAME,
        )
    if problem := _icon(manifest.get("icon"), root / PLUGIN):
        yield fail(problem, where, MANIFEST_ICON)


def _icon(icon: object, home: Path) -> str:
    """Return why the manifest's `icon` reaches no listing, or nothing.

    A listing reads the icon from `icon` alone: a picture beside the
    manifest that it does not name is shipped and shown nowhere, which
    is how this plugin's first icon went. `.claude-plugin/` holds the
    manifest and nothing else, so the picture lies in the plugin, named
    by a `./` path from its root.
    """
    if not isinstance(icon, str) or not icon:
        return "names no `icon`, so no listing shows one"
    if not icon.startswith("./"):
        return f"names the icon {icon!r}, not a `./` path from the plugin's root"
    rel = Path(icon)
    if ".." in rel.parts:
        return f"names the icon {icon!r}, which climbs out of the plugin"
    if rel.parts[:1] == MANIFEST.parent.parts:
        return (
            f"names the icon {icon!r}, in `{MANIFEST.parent.as_posix()}/`, "
            "where only the manifest goes"
        )
    if not (home / rel).is_file():
        return f"names the icon {icon!r}, which is no file in the plugin"
    return ""


def _marketplace(market: dict[str, object]) -> Iterator[Finding]:
    """Check for one entry of this plugin, by directory, one version."""
    where = AT_MARKETPLACE
    entries = market.get("plugins")
    found = (
        [e for e in entries if isinstance(e, dict) and e.get("name") == PLUGIN.name]
        if isinstance(entries, list)
        else []
    )
    if not found:
        yield fail(f"lists no `{PLUGIN.name}` plugin", where, MARKET_ENTRY)
        return
    if found[0].get("source") != f"./{PLUGIN.as_posix()}":
        yield fail(
            f"sources `{PLUGIN.name}` from {found[0].get('source')!r}",
            where,
            MARKET_SOURCE,
        )
    if "version" in found[0]:
        yield fail(
            "states a `version` for the plugin, which its manifest states; two "
            "can disagree, and Claude Code reads the manifest's",
            where,
            MARKET_VERSION,
        )


def _validate(root: Path) -> Iterator[Finding]:
    """Run Claude Code's validator on the marketplace and the plugin."""
    if not have("claude"):
        yield unrun(
            "`claude` is not available, so no manifest was validated",
            Location(),
            CLAUDE_ABSENT,
        )
        return
    targets = ((root, False, AT_MARKETPLACE), (root / PLUGIN, True, AT_MANIFEST))
    for target, strict, where in targets:
        ran = run(
            [
                "claude",
                "plugin",
                "validate",
                str(target),
                *(["--strict"] if strict else []),
            ],
            timeout=120,
        )
        if not ran.ok:
            tail = " ".join((ran.out + ran.err).split()[-40:])
            yield fail(f"`claude plugin validate` refuses it: {tail}", where, VALIDATE)
