"""The plugin the skills ship as, against its manifests.

The skills reach a reader as the `style-standards` plugin, installed
from this repository's marketplace. JSON files describe it, and
nothing read them: a skill added beside the others, a version stated
twice, or a manifest naming a path that moved would ship as written. So
the manifests are held to the layout and the skills, and Claude Code's
own validator runs over both.

Antigravity installs the same directory as a plugin of its own, from
the manifest in `.antigravity-plugin/`, and reads the same `skills/`.
Its validator, `agy`, has no build this repository's CI can install,
so that manifest is held here instead: to the closed schema Antigravity
publishes, and to the Claude Code manifest on every field the two
share, so a release cannot move one version and not the other.
"""

import json
from pathlib import Path
lazy from collections.abc import Iterator

from agent_skill.checks import check
from agent_skill.doc import Doc
from agent_skill.ids import Location
from agent_skill.layout import PLUGIN, SKILLS
from agent_skill.model import SKILL_MD
from agent_skill.proc import have, run
from agent_skill.report import Level, declare, fail, note, unrun
lazy from agent_skill.model import Tree
lazy from agent_skill.report import Finding

#: Where Claude Code reads each manifest, relative to what it describes.
MANIFEST = Path(".claude-plugin") / "plugin.json"
MARKETPLACE = Path(".claude-plugin") / "marketplace.json"

#: Where Antigravity reads the plugin's manifest. Beside a
#: `.claude-plugin/`, this folder is the place its docs give, and it
#: wins over a `plugin.json` at the plugin's root.
ANTIGRAVITY = Path(".antigravity-plugin") / "plugin.json"

#: Each manifest, where a finding about it lies.
AT_MANIFEST = Location(file=(PLUGIN / MANIFEST).as_posix())
AT_MARKETPLACE = Location(file=MARKETPLACE.as_posix())
AT_ANTIGRAVITY = Location(file=(PLUGIN / ANTIGRAVITY).as_posix())

#: The schema Antigravity publishes for its manifest, which `$schema`
#: names, and every field it allows: it is closed, and `agy plugin
#: validate` warns on any other and ignores it.
ANTIGRAVITY_SCHEMA = "https://antigravity.google/schemas/v1/plugin.json"
ANTIGRAVITY_FIELDS = frozenset(
    {
        "$schema",
        "name",
        "displayName",
        "description",
        "version",
        "disabled",
        "logo",
        "suggestedPrompts",
        "skills",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
)

#: How many starter prompts the schema allows.
MAX_PROMPTS = 3

#: How many bytes of a `SKILL.md` body Antigravity inlines whole: past
#: them a preloaded skill loses its end, and `agy plugin validate`
#: warns. A skill read on demand is read whole, up to 800 lines.
INLINED = 24_000

#: What a logo may be, and how small a square one may be, in pixels.
LOGO_SUFFIXES = frozenset({".svg", ".png", ".jpg", ".jpeg", ".webp"})
MIN_LOGO = 128

#: A PNG's signature, its header chunk's type, which comes first, and
#: how many bytes reach the end of the height that chunk states.
PNG = b"\x89PNG\r\n\x1a\n"
IHDR = b"IHDR"
PNG_HEAD = 24

#: The fields both manifests state, which must agree: one plugin, one
#: version, one label.
SHARED = (
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
)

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
ANTIGRAVITY_SHAPE = declare("plugin", "antigravity_schema", Level.FAIL)
ANTIGRAVITY_DRIFT = declare("plugin", "antigravity_drift", Level.FAIL)
ANTIGRAVITY_LOGO = declare("plugin", "antigravity_logo", Level.FAIL)
ANTIGRAVITY_BODY = declare("plugin", "antigravity_body", Level.NOTE)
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
    antigravity, unread_antigravity = _load(root / PLUGIN / ANTIGRAVITY)
    # Every path that read nothing is reported. Only a missing file used
    # to be: one that was there and did not parse, or parsed to a list,
    # returned with no finding at all, and the check passed having held
    # nothing to the layout.
    for where, problem in (
        (AT_MANIFEST, unread),
        (AT_MARKETPLACE, unread_market),
        (AT_ANTIGRAVITY, unread_antigravity),
    ):
        if problem:
            yield fail(problem, where, UNREAD)
    if manifest is None or market is None or antigravity is None:
        return
    yield from _manifest(manifest, root)
    yield from _marketplace(market)
    yield from _antigravity(antigravity, manifest, root / PLUGIN)
    for skill in tree:
        # The body as printed, which `layout` holds the file to.
        size = len(str(Doc(None, skill.doc.blocks)).encode())
        if size > INLINED:
            yield note(
                f"the body of `{SKILL_MD}` is {size:,} bytes, over the "
                f"{INLINED:,} Antigravity inlines whole: a preloaded copy loses "
                "its end, a read on demand takes all of it",
                skill.at(SKILL_MD),
                ANTIGRAVITY_BODY,
            )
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


def _antigravity(
    antigravity: dict[str, object], manifest: dict[str, object], home: Path
) -> Iterator[Finding]:
    """Check Antigravity's manifest: schema, shared fields, logo."""
    where = AT_ANTIGRAVITY
    if antigravity.get("$schema") != ANTIGRAVITY_SCHEMA:
        yield fail(
            f"names the schema {antigravity.get('$schema')!r}, not "
            f"{ANTIGRAVITY_SCHEMA!r}",
            where,
            ANTIGRAVITY_SHAPE,
        )
    for field in sorted(antigravity.keys() - ANTIGRAVITY_FIELDS):
        yield fail(
            f"states `{field}`, which Antigravity's schema does not allow, so "
            "`agy plugin validate` warns on it and the plugin ignores it",
            where,
            ANTIGRAVITY_SHAPE,
        )
    prompts = antigravity.get("suggestedPrompts", [])
    if (
        not isinstance(prompts, list)
        or len(prompts) > MAX_PROMPTS
        or not all(isinstance(p, str) and p.strip() for p in prompts)
    ):
        yield fail(
            f"states `suggestedPrompts` as {prompts!r}, not at most {MAX_PROMPTS} "
            "prompts with text in each",
            where,
            ANTIGRAVITY_SHAPE,
        )
    for field in SHARED:
        if antigravity.get(field) != manifest.get(field):
            yield fail(
                f"states `{field}` as {antigravity.get(field)!r}, and the Claude "
                f"Code manifest as {manifest.get(field)!r}",
                where,
                ANTIGRAVITY_DRIFT,
            )
    # Held to the icon only once the icon itself passes: a bad icon is
    # `manifest_icon`'s finding, and the logo is not wrong to differ.
    icon = manifest.get("icon")
    held = icon if isinstance(icon, str) and not _icon(icon, home) else None
    if problem := _logo(antigravity.get("logo"), held, home):
        yield fail(problem, where, ANTIGRAVITY_LOGO)


def _logo(logo: object, icon: str | None, home: Path) -> str:
    """Return why Antigravity's `logo` is not our icon, or nothing.

    The logo is the picture the Claude Code manifest names as its
    `icon`, which is passed only when it names one: a file at the
    plugin's root, read by both. Antigravity's own examples name it from
    that root without a leading `./`, which names the same file.
    """
    if not isinstance(logo, str) or not logo:
        return "names no `logo`, so Antigravity shows a generic icon"
    rel = Path(logo)
    if problem := _misplaced(rel, home) or _unfit(rel, home):
        return f"names the logo {logo!r}, {problem}"
    if icon is not None and Path(icon) != rel:
        return (
            f"names the logo {logo!r}, and the Claude Code manifest the icon "
            f"{icon!r}: one plugin, two pictures"
        )
    return ""


def _misplaced(rel: Path, home: Path) -> str:
    """Return why the logo's path reaches no picture of the plugin's."""
    if rel.is_absolute() or ".." in rel.parts:
        return "which climbs out of the plugin"
    if rel.parts[:1] in (ANTIGRAVITY.parent.parts, MANIFEST.parent.parts):
        return f"in `{rel.parts[0]}/`, where only a manifest goes"
    if not (home / rel).is_file():
        return "which is no file in the plugin"
    return ""


def _unfit(rel: Path, home: Path) -> str:
    """Return why the picture is not one Antigravity shows as a logo."""
    if rel.suffix.lower() not in LOGO_SUFFIXES:
        return f"which is none of {', '.join(sorted(LOGO_SUFFIXES))}"
    if rel.suffix.lower() != ".png" or (size := _png_size(home / rel)) is None:
        return ""
    width, height = size
    if width != height or width < MIN_LOGO:
        return (
            f"{width}x{height}: Antigravity asks for a square of at least "
            f"{MIN_LOGO} pixels"
        )
    return ""


def _png_size(path: Path) -> tuple[int, int] | None:
    """Return a PNG's width and height from its header, or None.

    None when the file does not begin as a PNG does: no size can be
    read from it, so none is claimed.
    """
    with path.open("rb") as f:
        head = f.read(PNG_HEAD)
    if len(head) < PNG_HEAD or head[:8] != PNG or head[12:16] != IHDR:
        return None
    return int.from_bytes(head[16:20]), int.from_bytes(head[20:24])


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
