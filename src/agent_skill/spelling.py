"""American spelling, and the British forms it replaces.

The standards, the abstract standard, the shared templates and the
harness spell English one way, the American one: the spelling of the
APIs every example calls, and of the compilers, linters and docs a rule
quotes. A word is written once, so a reader comparing two standards
never meets the same concept spelled two ways.

The table holds British forms only. A word it does not list is never
reported, so the check cannot be wrong about a word it does not know,
only silent. Four words keep the form American dictionaries list first:
`cancellation`, `dialogue`, `aesthetic` and `archaeology`. `analyses` is
the plural of `analysis` on both sides of the Atlantic, so only the
other forms of the verb are listed.

What is read is the text a person reads as English: prose outside code
spans and link targets, and in code the comments, plus Python's
docstrings. Code itself is an API's spelling, not ours, and is left as
the API spells it.
"""

import re
from dataclasses import dataclass, field
from itertools import product
lazy from collections.abc import Iterable, Iterator, Mapping, Sequence
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.doc import CODE_SPAN
lazy from agent_skill.toolchains import TOOLCHAINS

#: Words that are spelled `-our` in British English and `-or` here.
_OUR: Final = (
    "ardour",
    "armour",
    "behaviour",
    "candour",
    "clamour",
    "colour",
    "endeavour",
    "favour",
    "flavour",
    "harbour",
    "honour",
    "humour",
    "labour",
    "neighbour",
    "odour",
    "parlour",
    "rigour",
    "rumour",
    "saviour",
    "savour",
    "splendour",
    "tumour",
    "valour",
    "vapour",
    "vigour",
)
_OUR_ENDINGS: Final = (
    "",
    "s",
    "ed",
    "ing",
    "ings",
    "al",
    "ally",
    "able",
    "ably",
    "ful",
    "less",
    "ite",
    "ites",
    "ist",
    "ists",
    "ism",
    "hood",
    "hoods",
    "ly",
    "er",
    "ers",
)

#: Stems that take `-ise` in British English and `-ize` here.
_ISE: Final = (
    "accessor",
    "actual",
    "agon",
    "amort",
    "apolog",
    "atom",
    "author",
    "brutal",
    "canonical",
    "capital",
    "categor",
    "central",
    "character",
    "civil",
    "colon",
    "commercial",
    "conceptual",
    "container",
    "contextual",
    "critic",
    "crystall",
    "custom",
    "decentral",
    "deserial",
    "desynchron",
    "digit",
    "dramat",
    "econom",
    "emphas",
    "energ",
    "equal",
    "external",
    "factor",
    "familiar",
    "final",
    "formal",
    "fossil",
    "general",
    "global",
    "harmon",
    "hospital",
    "human",
    "hypothes",
    "ideal",
    "immun",
    "individual",
    "industrial",
    "initial",
    "internal",
    "international",
    "item",
    "jeopard",
    "legal",
    "legitim",
    "liberal",
    "linear",
    "local",
    "magnet",
    "material",
    "maxim",
    "mechan",
    "memo",
    "memor",
    "metabol",
    "miniatur",
    "minim",
    "mobil",
    "modern",
    "modular",
    "monet",
    "monopol",
    "moral",
    "motor",
    "national",
    "natural",
    "neutral",
    "normal",
    "operational",
    "optim",
    "organ",
    "oxid",
    "parallel",
    "parameter",
    "parametr",
    "parenthes",
    "patron",
    "penal",
    "personal",
    "polar",
    "popular",
    "pressur",
    "priorit",
    "public",
    "quant",
    "radical",
    "random",
    "rational",
    "real",
    "recogn",
    "regular",
    "sanit",
    "satir",
    "scrutin",
    "secular",
    "sensit",
    "serial",
    "social",
    "special",
    "stabil",
    "standard",
    "steril",
    "subsid",
    "summar",
    "symbol",
    "sympath",
    "synchron",
    "synthes",
    "systemat",
    "templat",
    "theor",
    "token",
    "total",
    "trivial",
    "util",
    "vandal",
    "vector",
    "verbal",
    "victim",
    "virtual",
    "visual",
    "vocal",
)
_ISE_ENDINGS: Final = frozendict(
    {
        "ise": "ize",
        "ised": "ized",
        "ises": "izes",
        "ising": "izing",
        "isation": "ization",
        "isations": "izations",
        "isational": "izational",
        "iser": "izer",
        "isers": "izers",
        "isable": "izable",
    }
)

#: Stems that take `-yse` in British English and `-yze` here. `-yses`
#: is left out: it is also the plural of a noun in `-ysis`.
_YSE: Final = ("anal", "catal", "dial", "electrol", "hydrol", "paral")
_YSE_ENDINGS: Final = frozendict(
    {
        "yse": "yze",
        "ysed": "yzed",
        "ysing": "yzing",
        "yser": "yzer",
        "ysers": "yzers",
    }
)

#: Verbs that double a final `l` before a suffix in British English
#: only. `cancellation` keeps both: American dictionaries list it first.
_DOUBLE_L: Final = (
    "bevel",
    "cancel",
    "channel",
    "chisel",
    "counsel",
    "dial",
    "enamel",
    "equal",
    "fuel",
    "funnel",
    "grovel",
    "initial",
    "jewel",
    "label",
    "level",
    "libel",
    "marshal",
    "marvel",
    "model",
    "panel",
    "pedal",
    "pencil",
    "quarrel",
    "rival",
    "shovel",
    "signal",
    "snorkel",
    "spiral",
    "swivel",
    "total",
    "towel",
    "travel",
    "tunnel",
    "unravel",
    "yodel",
)
_DOUBLE_L_ENDINGS: Final = ("ed", "ing", "ings", "er", "ers")

#: Words that end in `-re` in British English and `-er` here.
_RE: Final = (
    "calibre",
    "centimetre",
    "centre",
    "epicentre",
    "fibre",
    "kilometre",
    "litre",
    "lustre",
    "meagre",
    "metre",
    "millimetre",
    "nanometre",
    "sabre",
    "sombre",
    "spectre",
    "theatre",
)
_RE_ENDINGS: Final = frozendict({"": "", "s": "s", "d": "ed", "ing": "ing"})

#: Everything else, inflections included, British form first.
_WORDS: Final = frozendict(
    {
        "acknowledgement": "acknowledgment",
        "acknowledgements": "acknowledgments",
        "ageing": "aging",
        "aluminium": "aluminum",
        "amongst": "among",
        "analogue": "analog",
        "analogues": "analogs",
        "artefact": "artifact",
        "artefacts": "artifacts",
        "benefitted": "benefited",
        "benefitting": "benefiting",
        "catalogue": "catalog",
        "catalogued": "cataloged",
        "catalogues": "catalogs",
        "cataloguing": "cataloging",
        "cheque": "check",
        "cheques": "checks",
        "counsellor": "counselor",
        "counsellors": "counselors",
        "defence": "defense",
        "defenceless": "defenseless",
        "defences": "defenses",
        "distil": "distill",
        "distils": "distills",
        "dreamt": "dreamed",
        "enrol": "enroll",
        "enrolment": "enrollment",
        "enrolments": "enrollments",
        "enrols": "enrolls",
        "focussed": "focused",
        "focusses": "focuses",
        "focussing": "focusing",
        "fulfil": "fulfill",
        "fulfilment": "fulfillment",
        "fulfils": "fulfills",
        "grey": "gray",
        "greyed": "grayed",
        "greys": "grays",
        "instalment": "installment",
        "instalments": "installments",
        "instil": "instill",
        "instils": "instills",
        "jewellery": "jewelry",
        "judgement": "judgment",
        "judgements": "judgments",
        "learnt": "learned",
        "licence": "license",
        "licenced": "licensed",
        "licences": "licenses",
        "licencing": "licensing",
        "manoeuvre": "maneuver",
        "manoeuvred": "maneuvered",
        "manoeuvres": "maneuvers",
        "manoeuvring": "maneuvering",
        "marvellous": "marvelous",
        "maths": "math",
        "misspelt": "misspelled",
        "mould": "mold",
        "moulded": "molded",
        "moulds": "molds",
        "offence": "offense",
        "offences": "offenses",
        "orientated": "oriented",
        "plough": "plow",
        "practise": "practice",
        "practised": "practiced",
        "practises": "practices",
        "practising": "practicing",
        "pretence": "pretense",
        "programme": "program",
        "programmes": "programs",
        "sceptic": "skeptic",
        "sceptical": "skeptical",
        "scepticism": "skepticism",
        "skilful": "skillful",
        "speciality": "specialty",
        "specialities": "specialties",
        "spelt": "spelled",
        "tyre": "tire",
        "tyres": "tires",
        "whilst": "while",
        "wilful": "willful",
        "woollen": "woolen",
    }
)

#: Prefixes a listed word keeps: `unoptimised`, `recentre`, `re-centre`.
_PREFIXES: Final = ("un", "re", "de", "non", "pre", "over", "under", "mis", "co", "sub")


def _table() -> dict[str, str]:
    """Return every British form this module knows, and its American."""
    table = dict(_WORDS)
    for word, ending in product(_OUR, _OUR_ENDINGS):
        table[word + ending] = word.replace("our", "or") + ending
    for stem, (british, american) in product(_ISE, _ISE_ENDINGS.items()):
        table[stem + british] = stem + american
    for stem, (british, american) in product(_YSE, _YSE_ENDINGS.items()):
        table[stem + british] = stem + american
    for verb, ending in product(_DOUBLE_L, _DOUBLE_L_ENDINGS):
        table[verb + "l" + ending] = verb + ending
    for word, (british, american) in product(_RE, _RE_ENDINGS.items()):
        table[word + british] = word[:-2] + "er" + american
    return table


#: Every British form, lowercase, and the American form it becomes.
BRITISH: Final[Mapping[str, str]] = _table()

#: A word as this module reads one: letters only, so `snake_case` and a
#: hyphenated compound are read part by part.
_WORD: Final = re.compile(r"[A-Za-z]+")


def american(word: str) -> str | None:
    """Return `word` spelled the American way, or None if it already is.

    The case of `word` is kept: `Colour` becomes `Color` and `COLOUR`
    `COLOR`. A word in mixed case is an identifier and is not read.
    """
    lower = word.lower()
    if word not in (lower, lower.capitalize(), word.upper()):
        return None
    found = BRITISH.get(lower)
    if found is None:
        found = next(
            (
                prefix + BRITISH[lower.removeprefix(prefix)]
                for prefix in _PREFIXES
                if lower.startswith(prefix) and lower.removeprefix(prefix) in BRITISH
            ),
            None,
        )
    if found is None:
        return None
    if len(word) > 1 and word.isupper():
        return found.upper()
    return found.capitalize() if word[0].isupper() else found


def british(text: str) -> Iterator[tuple[int, str, str]]:
    """Yield each British word in `text`: offset, word and its fix."""
    for match in _WORD.finditer(text):
        fixed = american(match.group(0))
        if fixed is not None:
            yield match.start(), match.group(0), fixed


def americanize(text: str) -> str:
    """Return `text` with each British word spelled the American way."""
    return _WORD.sub(lambda m: american(m.group(0)) or m.group(0), text)


# ------------------------------------------------------------------
# what a person reads as English


#: Where a link points, and a bare address: neither is prose.
_TARGET: Final = re.compile(r"\]\([^)]*\)|<https?://[^>]*>|https?://\S+")

#: A fence's opening or closing line, and the language it names.
_FENCE: Final = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+-]*)")

#: What opens a comment in each language an asset or a fence is written
#: in that no toolchain declares; a toolchain's own is its `Language`'s.
#: A language named by neither is not read: `text` is a tool's output,
#: quoted as the tool printed it.
_COMMENT: Final = frozendict(
    {
        "bash": "#",
        "c": "//",
        "gitignore": "#",
        "sh": "#",
        "toml": "#",
        "yaml": "#",
        "yml": "#",
        "zon": "//",
    }
)

#: What an extension says a file is written in, beside the suffix each
#: toolchain's `Language` declares.
_SUFFIX: Final = frozendict(
    {
        ".md": "markdown",
        ".toml": "toml",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".zon": "zon",
    }
)


def written_in(path: Path) -> str | None:
    """Return the language `path`'s extension says it is written in."""
    declared = {tc.language.suffix: tc.language.fence for tc in TOOLCHAINS}
    return {**_SUFFIX, **declared}.get(path.suffix)


def _reader(fence: str) -> _Comments | None:
    """Return a reader of `fence`'s comments, or None if it has none."""
    if fence in _COMMENT:
        marker = _COMMENT[fence]
        return _Comments(marker, "\"'" if marker == "#" else '"', docstrings=False)
    found = next((tc.language for tc in TOOLCHAINS if tc.language.fence == fence), None)
    if found is None:
        return None
    return _Comments(found.comment, found.quotes, docstrings=found.docstrings)


def prose(line: str) -> str:
    """Return `line` as English: its code spans and targets blanked.

    Blanked rather than dropped, so an offset in the result is an offset
    in the line.
    """

    def blank(match: re.Match[str]) -> str:
        return " " * len(match.group(0))

    return _TARGET.sub(blank, CODE_SPAN.sub(blank, line))


def code(lines: Iterable[str], language: str) -> Iterator[str]:
    """Yield each line of `language` as its English: its comments.

    Docstrings count too where the language has them, and in any
    language a comment marker inside a string literal does not open a
    comment. Everything else on a line is blanked, so an offset is still
    the line's.
    """
    reader = _reader(language)
    for line in lines:
        yield " " * len(line) if reader is None else prose(reader.read(line))


# Not frozen: `read` carries an open docstring to the next line.
@dataclass(slots=True)
class _Comments:
    """A reader of one file's comments, line by line."""

    marker: str  #: what opens a comment
    quotes: str  #: each quote that opens a string
    docstrings: bool = field(kw_only=True)  #: whether the language has them
    closing: str | None = field(default=None, init=False)  #: of an open docstring

    def read(self, line: str) -> str:
        """Return `line` blanked but for its comment and docstring."""
        kept = [" "] * len(line)
        i = 0
        while i < len(line):
            if self.closing is not None:
                end = line.find(self.closing, i)
                stop = len(line) if end == -1 else end
                kept[i:stop] = line[i:stop]
                i, self.closing = (stop, self.closing) if end == -1 else (end + 3, None)
            elif self.docstrings and line.startswith(('"""', "'''"), i):
                self.closing, i = line[i : i + 3], i + 3
            elif line[i] in self.quotes:
                i = _past_string(line, i)
            elif line.startswith(self.marker, i):
                kept[i:] = line[i:]
                break
            else:
                i += 1
        return "".join(kept)


def _past_string(line: str, start: int) -> int:
    """Return the offset just past the string opened at `start`."""
    i = start + 1
    while i < len(line) and line[i] != line[start]:
        i += 2 if line[i] == "\\" else 1
    return i + 1


def _markdown(lines: Sequence[str]) -> Iterator[str]:
    """Yield each of `lines` of markdown as the English it holds."""
    i = 0
    while i < len(lines):
        opened = _FENCE.match(lines[i])
        if opened is None:
            yield prose(lines[i])
            i += 1
            continue
        fence = opened.group(1)
        language = opened.group(2).lower()
        end = next(
            (j for j in range(i + 1, len(lines)) if _closes(lines[j], fence)),
            len(lines),
        )
        body = lines[i + 1 : end]
        yield " " * len(lines[i])
        if language in ("markdown", "md"):
            yield from _markdown(body)
        else:
            yield from code(body, language)
        if end < len(lines):
            yield " " * len(lines[end])
        i = end + 1


def _closes(line: str, fence: str) -> bool:
    """Return whether `line` closes a fence opened with `fence`."""
    bare = line.strip()
    return bare.startswith(fence) and not bare.strip(fence[0])


def english(text: str, language: str) -> Iterator[str]:
    """Yield each line of a file in `language` as the English it holds.

    Prose is read without its code spans and link targets, and a fenced
    example as its own language's comments.
    """
    lines = text.split("\n")
    if language == "markdown":
        return _markdown(lines)
    return code(lines, language)
