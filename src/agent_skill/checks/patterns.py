"""A Check's text, turned into the patterns it names.

A module of its own because three checks want it and only one of them is
about self-application: `crossref` runs one standard's patterns over
another's examples, and `dialect` inspects pattern syntax without
running anything.
"""

import re
from dataclasses import dataclass
from typing import Literal
lazy from typing import Final

from agent_skill.doc import CODE_SPAN, text_of
from agent_skill.doc.chapter import CHECK
from agent_skill.ids import STANDARD
lazy from agent_skill.doc.chapter import Rule
lazy from agent_skill.lang import language

#: A backticked span is worth running only if it looks like code, not
#: prose.
CODEISH: Final = re.compile(r"[\[\](){}<>:\\|*+?^$]|_")
#: Patterns this broad match everything and teach nothing.
TOO_BROAD: Final = frozenset(
    {"pub ", "fn ", r"\.clone\(\)", "unsafe", "mut ", "&mut ", "impl "}
)
#: The quoted token in `rg -n 'pat' -g '*.zig'` that is the file, not
#: the pattern: a glob, a directory, or a project's own configuration
#: file. Read as a pattern, it would fail every example that mentions
#: the name.
FILE_ARG: Final = re.compile(
    r"\*\.(zig|rs|py|md|toml|zon|c|h)$"
    r"|^src/|^references/"
    r"|^(build\.zig|pyproject\.toml|pytest\.toml|ruff\.toml|ty\.toml)$"
)

#: What a Check that ships no command says before the code to look for.
#: "grep for" and "search for" are not among them: `anatomy` asks for
#: the command they stand in for.
LOOKS: Final = re.compile(r"\bscan\b|\blook for\b", re.IGNORECASE)

COMMAND: Final = re.compile(r"`(rg\s[^`]*)`")
#: `| rg -v '…'` to the end of its command: a second search that drops
#: lines from the first one's output.
NEGATED: Final = re.compile(r"\|\s*(rg\s+-v\b[^`]*)")
QUOTED: Final = re.compile(r"'([^']*)'|\"([^\"]*)\"")
#: A prose span shorter than this is not run as a pattern.
SHORTEST: Final = 4


@dataclass(frozen=True, slots=True)
class Pattern:
    """One runnable pattern a Check names, and how to run it."""

    text: str
    #: `-E`, a regex, or `-F`, literal text
    mode: Literal["-E", "-F"]
    #: whether the Check ships it as a command or names it in prose
    kind: Literal["command", "prose"]

    def over_comments(self, lang: str) -> bool:
        """Return whether this Check means the comment, not the code.

        `search.find` and `Corpus.lines_for` both ask, and have to
        agree: an exemption reads line `n` of the lines the second
        returns, as the first numbered it.

        The comment token is the language's own: `# noqa` is over a
        comment in Python, where `//` is not.
        """
        return language(lang).comment in self.text


def check_text(rule: Rule) -> str:
    """Return what a rule's **Check:** says, its label left out.

    Every block of the Check as printed, up to the next label, example
    or heading, so a command is read whole: the printer never splits a
    code span. "" for a rule with no Check.
    """
    return text_of(rule.check).removeprefix(CHECK)


def dialect_of(command: str) -> Literal["-E", "-F"]:
    """Return how `rg` reads the pattern: as a regex, or literally.

    Both spellings of the fixed-string flag count: `rg --fixed-strings
    'a|b'` read as a regex would turn the literal pipe its author asked
    for into an alternation.
    """
    flags = "".join(re.findall(r"(?<!\S)-([a-zA-Z]+)(?!\S)", command))
    if "F" in flags or "--fixed-strings" in command:
        return "-F"
    return "-E"


def patterns_of(check_text: str) -> list[Pattern]:
    """Return every runnable pattern a Check names.

    A pattern quoted inside an `rg` command is what the Check tells the
    reader to run, in the dialect that command selects. A backticked
    span in prose is literal text the reader is told to look for, so it
    is a fixed string — compiled as a regex, `|x| f(x)` is an
    alternation with an empty branch, which matches every line.
    """
    out: list[Pattern] = []
    for command in COMMAND.findall(check_text):
        mode = dialect_of(command)
        for quoted in QUOTED.findall(command):
            text = quoted[0] or quoted[1]
            if not text or text.startswith("-") or FILE_ARG.search(text):
                continue
            out.append(Pattern(text, mode, "command"))
    if not out and LOOKS.search(CODE_SPAN.sub(" ", check_text)):
        for span in re.findall(r"`([^`\n]+)`", check_text):
            if len(span) < SHORTEST or not CODEISH.search(span):
                continue
            if not re.match(rf"^(references/|{STANDARD}-)", span):
                out.append(Pattern(span, "-F", "prose"))
    return [p for p in out if p.text not in TOO_BROAD]


def filtered_of(check_text: str) -> tuple[list[Pattern], list[Pattern]]:
    """Return the patterns a Check searches for, and those it drops.

    `rg -n 'pub use' src/ | rg -v '^src/lib.rs'` searches for the first
    and drops what the second matches — here by which file a hit is in.
    Read whole, the second reads as one more pattern to find.
    """
    filters = [
        p
        for command in NEGATED.findall(check_text)
        for p in patterns_of(f"`{command}`")
    ]
    return patterns_of(NEGATED.sub("", check_text)), filters
