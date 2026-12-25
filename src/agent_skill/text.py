"""Reading source text as a compiler would, not as a regex would.

Comments and strings are told apart from code, and a regex match is
narrowed to the text it found.
"""

from itertools import zip_longest
lazy import re
lazy from collections.abc import Iterator, Mapping, Sequence
lazy from typing import Any

#: A table as `tomllib` reads it. `Any`, since the file decides what a
#: key holds: a reader asks for the one path it knows.
type Toml = Mapping[str, Any]


def group(m: re.Match[str] | None, key: int | str = 1) -> str:
    """Return what group `key` of `m` matched, or "" if nothing.

    "" both without a match and for a group that took no part in it. The
    stubs type every group as possibly absent, even one the pattern
    cannot leave out; narrowing here says what each caller meant.
    """
    found = m.group(key) if m is not None else None
    return found if isinstance(found, str) else ""


def _code_at(text: str, quotes: str) -> Iterator[int]:
    """Yield each index of `text` that is code, outside every string.

    The one scanner of strings: the quote that opens or closes one is
    inside it, and so is a character a backslash escapes there.
    """
    i, opener = 0, ""
    while i < len(text):
        c = text[i]
        if opener:
            if c == "\\":
                i += 2
                continue
            if c == opener:
                opener = ""
        elif c in quotes:
            opener = c
        else:
            yield i
        i += 1


def strip_comment(line: str, comment: str, quotes: str) -> str:
    """Return what precedes the first `comment` token outside a string.

    `const url = "https://example.com";` keeps its value. Splitting on
    the token does not, and a Check searching for a path would miss it.

    The token and the quotes are parameters, with no default, because
    they are not a property of source text in general: a language
    declares them (`lang.Language`). `q = total // count` loses its
    divisor under Rust's and keeps it under Python's.
    """
    for i in _code_at(line, quotes):
        if line.startswith(comment, i):
            return line[:i]
    return line


def unquoted(code: str, quotes: str) -> str:
    """Return `code` with every string taken out, quotes and all."""
    return "".join(code[i] for i in _code_at(code, quotes))


def code_only(body: str, comment: str, quotes: str) -> str:
    """Return `body`, every comment removed, its line count kept."""
    return "\n".join(strip_comment(line, comment, quotes) for line in body.split("\n"))


def difference(
    stated: Sequence[str], wanted: Sequence[str]
) -> tuple[int, str, str] | None:
    """Return the first line that differs: its offset, and each quoted.

    None when the two are the same lines.
    """
    for i, (a, b) in enumerate(zip_longest(stated, wanted)):
        if a != b:
            return i, _quoted(a), _quoted(b)
    return None


def _quoted(line: str | None) -> str:
    """Quote the start of `line`, its tabs and CRs made visible."""
    if line is None:
        return "the end"
    return f"`{line[:60].replace('\t', '\\t').replace('\r', '\\r')}`"
