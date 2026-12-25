"""The plugin the skills ship as, against its manifests.

The skills reach a reader as the `style-standards` plugin: one directory
that two hosts install. Claude Code reads its manifest from
`.claude-plugin/`, Antigravity from `.antigravity-plugin/`, and both
read the same `skills/` and the same icon. Unread, those JSON files
would ship as written: a skill added beside the others, a version stated
twice, or a manifest naming a path that moved. So each is held to the
layout and the skills.

Claude Code's validator runs over its manifest and the marketplace.
Antigravity's, `agy`, has no build this repository's CI can install, so
its manifest is held here instead: to the closed schema Antigravity
publishes, and to Claude Code's on every field the two share, so a
release cannot move one version and not the other.
"""

import json
from collections.abc import Mapping
from pathlib import Path
lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill.changelog import notes
from agent_skill.checks.record import check
from agent_skill.doc import Doc
from agent_skill.ids import Location
from agent_skill.layout import CHANGELOG, PLUGIN, SKILL_MD, SKILLS
from agent_skill.proc import have, run
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.model import Tree

#: Where each host reads the plugin's manifest, from the plugin's root.
#: Beside a `.claude-plugin/`, Antigravity's docs give its own folder,
#: which wins over a `plugin.json` at the root.
CLAUDE_MANIFEST: Final = Path(".claude-plugin") / "plugin.json"
ANTIGRAVITY_MANIFEST: Final = Path(".antigravity-plugin") / "plugin.json"

#: Where Claude Code reads the marketplace, from the repository's root.
MARKETPLACE: Final = Path(".claude-plugin") / "marketplace.json"

#: Each manifest, where a finding about it lies.
AT_CLAUDE: Final = Location(file=(PLUGIN / CLAUDE_MANIFEST).as_posix())
AT_ANTIGRAVITY: Final = Location(file=(PLUGIN / ANTIGRAVITY_MANIFEST).as_posix())
AT_MARKETPLACE: Final = Location(file=MARKETPLACE.as_posix())

#: The schema Antigravity publishes for its manifest, which `$schema`
#: names, and every field it allows: it is closed, and `agy plugin
#: validate` warns on any other and ignores it.
ANTIGRAVITY_SCHEMA_URL: Final = "https://antigravity.google/schemas/v1/plugin.json"
ANTIGRAVITY_FIELDS: Final = frozenset(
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
MAX_PROMPTS: Final = 3

#: How many bytes of a `SKILL.md` body Antigravity inlines whole: past
#: them a preloaded skill loses its end, and `agy plugin validate`
#: warns. A read on demand takes 800 lines or 46,080 bytes at a time.
INLINED: Final = 24_000

#: What a logo may be, and how small a square one may be, in pixels.
LOGO_SUFFIXES: Final = frozenset({".svg", ".png", ".jpg", ".jpeg", ".webp"})
MIN_LOGO: Final = 128

#: A PNG's signature, its header chunk's type, which comes first, and
#: how many bytes reach the end of the height that chunk states.
PNG: Final = b"\x89PNG\r\n\x1a\n"
IHDR: Final = b"IHDR"
PNG_HEAD: Final = 24

#: The fields both manifests state, which must agree: one plugin, one
#: version, one label.
SHARED: Final = (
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
UNREAD: Final = Branch("plugin", "unread", Level.FAIL)
SKILLS_DIFFER: Final = Branch("plugin", "skills", Level.FAIL)
CLAUDE_NAME: Final = Branch("plugin", "claude_name", Level.FAIL)
CLAUDE_VERSION: Final = Branch("plugin", "claude_version", Level.FAIL)
CHANGELOG_ENTRY: Final = Branch("plugin", "changelog_entry", Level.FAIL)
CLAUDE_LICENSE: Final = Branch("plugin", "claude_license", Level.FAIL)
CLAUDE_DISPLAY_NAME: Final = Branch("plugin", "claude_display_name", Level.FAIL)
CLAUDE_ICON: Final = Branch("plugin", "claude_icon", Level.FAIL)
CLAUDE_VALIDATE: Final = Branch("plugin", "claude_validate", Level.FAIL)
CLAUDE_ABSENT: Final = Branch("plugin", "claude_absent", Level.UNRUN)
ANTIGRAVITY_SCHEMA: Final = Branch("plugin", "antigravity_schema", Level.FAIL)
ANTIGRAVITY_DRIFT: Final = Branch("plugin", "antigravity_drift", Level.FAIL)
ANTIGRAVITY_LOGO: Final = Branch("plugin", "antigravity_logo", Level.FAIL)
ANTIGRAVITY_BODY: Final = Branch("plugin", "antigravity_body", Level.NOTE)
MARKET_ENTRY: Final = Branch("plugin", "market_entry", Level.FAIL)
MARKET_SOURCE: Final = Branch("plugin", "market_source", Level.FAIL)
MARKET_VERSION: Final = Branch("plugin", "market_version", Level.FAIL)


@check(
    "plugin",
    "the plugin and marketplace manifests, against the skills",
    needs=("claude",),
)
def plugin(tree: Tree) -> Iterator[Finding]:
    """Check the manifests agree with the layout, and the validator."""
    if (root := tree.repository) is None:
        return
    claude, unread_claude = _load(root / PLUGIN / CLAUDE_MANIFEST)
    antigravity, unread_antigravity = _load(root / PLUGIN / ANTIGRAVITY_MANIFEST)
    market, unread_market = _load(root / MARKETPLACE)
    # Every path that read nothing is reported, a file that is there and
    # does not parse, or parses to a list, as much as a missing one:
    # returned in silence, it would pass the check with nothing held to
    # the layout.
    for where, problem in (
        (AT_CLAUDE, unread_claude),
        (AT_ANTIGRAVITY, unread_antigravity),
        (AT_MARKETPLACE, unread_market),
    ):
        if problem:
            yield Finding(problem, where, UNREAD)
    if claude is None or antigravity is None or market is None:
        return
    yield from _claude(claude, root)
    yield from _antigravity(antigravity, claude, root / PLUGIN)
    yield from _inlined(tree)
    yield from _marketplace(market)
    shipped = {p.parent.name for p in (root / SKILLS).glob("*/SKILL.md")}
    if shipped != {s.name for s in tree}:
        yield Finding(
            f"the plugin ships {sorted(shipped)}, and the checks read "
            f"{sorted(s.name for s in tree)}",
            Location(file=SKILLS.as_posix()),
            SKILLS_DIFFER,
        )
    yield from _claude_validate(root)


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
    if not isinstance(loaded, Mapping):
        return None, "is JSON, but not an object"
    return {str(key): value for key, value in loaded.items()}, ""


def _changelog(root: Path) -> str:
    """Return the changelog's text, "" when there is none."""
    path = root / CHANGELOG
    return path.read_text() if path.is_file() else ""


def _claude(claude: Mapping[str, object], root: Path) -> Iterator[Finding]:
    """Check Claude Code's manifest: its fields, license and icon."""
    where = AT_CLAUDE
    if claude.get("name") != PLUGIN.name:
        yield Finding(
            f"names the plugin {claude.get('name')!r}, not {PLUGIN.name!r}",
            where,
            CLAUDE_NAME,
        )
    version = claude.get("version")
    if not isinstance(version, str) or not version:
        yield Finding(
            "states no `version`, so an update cannot reach anyone",
            where,
            CLAUDE_VERSION,
        )
    elif notes(_changelog(root), version) is None:
        yield Finding(
            f"has nothing under `## {version}`, the version the plugin is at, so "
            "its release would say nothing of what changed",
            Location(file=CHANGELOG.as_posix()),
            CHANGELOG_ENTRY,
        )
    if not claude.get("license") or not (root / "LICENSE").is_file():
        yield Finding(
            "needs both a `license` and a LICENSE file at the root",
            where,
            CLAUDE_LICENSE,
        )
    # `name` is the id, kebab-case and permanent; what a listing shows a
    # reader is `displayName`, and without one it shows the id.
    if not claude.get("displayName"):
        yield Finding(
            "states no `displayName`, so every listing shows the id instead",
            where,
            CLAUDE_DISPLAY_NAME,
        )
    if problem := _icon(claude.get("icon"), root / PLUGIN):
        yield Finding(problem, where, CLAUDE_ICON)


def _icon(icon: object, home: Path) -> str:
    """Return why Claude Code's `icon` reaches no listing, or nothing.

    A listing reads the icon from `icon` alone: a picture beside the
    manifest that it does not name is shipped and shown nowhere.
    `.claude-plugin/` holds the manifest and nothing else, so the
    picture lies in the plugin, named by a `./` path from its root.
    """
    if not isinstance(icon, str) or not icon:
        return "names no `icon`, so no listing shows one"
    if not icon.startswith("./"):
        return f"names the icon {icon!r}, not a `./` path from the plugin's root"
    rel = Path(icon)
    if ".." in rel.parts:
        return f"names the icon {icon!r}, which climbs out of the plugin"
    if rel.parts[:1] == CLAUDE_MANIFEST.parent.parts:
        return (
            f"names the icon {icon!r}, in `{CLAUDE_MANIFEST.parent.as_posix()}/`, "
            "where only the manifest goes"
        )
    if not (home / rel).is_file():
        return f"names the icon {icon!r}, which is no file in the plugin"
    return ""


def _antigravity(
    antigravity: Mapping[str, object], claude: Mapping[str, object], home: Path
) -> Iterator[Finding]:
    """Check Antigravity's manifest: schema, shared fields, logo."""
    where = AT_ANTIGRAVITY
    yield from _schema(antigravity)
    for field in SHARED:
        if antigravity.get(field) != claude.get(field):
            yield Finding(
                f"states `{field}` as {antigravity.get(field)!r}, and the Claude "
                f"Code manifest as {claude.get(field)!r}",
                where,
                ANTIGRAVITY_DRIFT,
            )
    # Held to the icon only once the icon itself passes: a bad icon is
    # `claude_icon`'s finding, and the logo is not wrong to differ.
    icon = claude.get("icon")
    held = icon if isinstance(icon, str) and not _icon(icon, home) else None
    if problem := _logo(antigravity.get("logo"), held, home):
        yield Finding(problem, where, ANTIGRAVITY_LOGO)


def _schema(antigravity: Mapping[str, object]) -> Iterator[Finding]:
    """Check Antigravity's manifest against the schema it names."""
    where = AT_ANTIGRAVITY
    if antigravity.get("$schema") != ANTIGRAVITY_SCHEMA_URL:
        yield Finding(
            f"names the schema {antigravity.get('$schema')!r}, not "
            f"{ANTIGRAVITY_SCHEMA_URL!r}",
            where,
            ANTIGRAVITY_SCHEMA,
        )
    for field in sorted(antigravity.keys() - ANTIGRAVITY_FIELDS):
        yield Finding(
            f"states `{field}`, which Antigravity's schema does not allow, so "
            "`agy plugin validate` warns on it and the plugin ignores it",
            where,
            ANTIGRAVITY_SCHEMA,
        )
    prompts = antigravity.get("suggestedPrompts", [])
    if (
        not isinstance(prompts, list)
        or len(prompts) > MAX_PROMPTS
        or not all(isinstance(p, str) and p.strip() for p in prompts)
    ):
        yield Finding(
            f"states `suggestedPrompts` as {prompts!r}, not at most {MAX_PROMPTS} "
            "prompts with text in each",
            where,
            ANTIGRAVITY_SCHEMA,
        )


def _logo(logo: object, icon: str | None, home: Path) -> str:
    """Return why Antigravity's `logo` is not our icon, or nothing.

    The logo is the picture the Claude Code manifest names as its
    `icon`, one file at the plugin's root read by both; `icon` is that
    name once `claude_icon` passes it, and None before. Antigravity's
    own examples name the file without a leading `./`, which names the
    same one.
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
    if rel.parts[:1] in (
        CLAUDE_MANIFEST.parent.parts,
        ANTIGRAVITY_MANIFEST.parent.parts,
    ):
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

    None when the file does not begin as a PNG does: no size can be read
    from it, so none is claimed.
    """
    with path.open("rb") as f:
        head = f.read(PNG_HEAD)
    if len(head) < PNG_HEAD or head[:8] != PNG or head[12:16] != IHDR:
        return None
    return int.from_bytes(head[16:20]), int.from_bytes(head[20:24])


def _inlined(tree: Tree) -> Iterator[Finding]:
    """Note each `SKILL.md` whose body Antigravity would cut inlined."""
    for skill in tree:
        # The body as printed, which `layout` holds the file to.
        size = len(str(Doc(None, skill.doc.blocks)).encode())
        if size > INLINED:
            yield Finding(
                f"the body of `{SKILL_MD}` is {size:,} bytes, over the "
                f"{INLINED:,} Antigravity inlines whole: a preloaded copy loses "
                "its end, a read on demand takes all of it",
                skill.at(SKILL_MD),
                ANTIGRAVITY_BODY,
            )


def _marketplace(market: Mapping[str, object]) -> Iterator[Finding]:
    """Check for one entry of this plugin, by directory, one version."""
    where = AT_MARKETPLACE
    entries = market.get("plugins")
    found = (
        [e for e in entries if isinstance(e, Mapping) and e.get("name") == PLUGIN.name]
        if isinstance(entries, list)
        else []
    )
    if not found:
        yield Finding(f"lists no `{PLUGIN.name}` plugin", where, MARKET_ENTRY)
        return
    if found[0].get("source") != f"./{PLUGIN.as_posix()}":
        yield Finding(
            f"sources `{PLUGIN.name}` from {found[0].get('source')!r}",
            where,
            MARKET_SOURCE,
        )
    if "version" in found[0]:
        yield Finding(
            "states a `version` for the plugin, which its manifest states; two "
            "can disagree, and Claude Code reads the manifest's",
            where,
            MARKET_VERSION,
        )


def _claude_validate(root: Path) -> Iterator[Finding]:
    """Run Claude Code's validator on the marketplace and the plugin."""
    if not have("claude"):
        yield Finding(
            "`claude` is not available, so no manifest was validated",
            Location(),
            CLAUDE_ABSENT,
        )
        return
    targets = ((root, False, AT_MARKETPLACE), (root / PLUGIN, True, AT_CLAUDE))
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
            yield Finding(
                f"`claude plugin validate` refuses it: {tail}", where, CLAUDE_VALIDATE
            )
