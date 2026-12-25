"""Running text as words, and words as filled lines.

Inline markup is read only as far as filling needs: a code span or a
link is one word, never split.
"""

import re
lazy from collections.abc import Sequence
lazy from typing import Final

#: The column limit: every paragraph is filled to it, and the `layout`
#: check reports any other line that passes it.
WIDTH: Final = 100

#: A word that would begin a block if it began a line: a list marker,
#: a heading's hashes, a rule or a setext underline, a quote, a pipe,
#: an HTML tag, a fence, an alert. Filling never starts a line with one
#: or leaves one alone on its first line, so a filled paragraph reads
#: back as the paragraph it was, here and in any CommonMark renderer.
_LEADS: Final = re.compile(
    r"[-+*=]+|_{3,}|\d{1,9}[.)]|#{1,6}|[>|<].*|(?:```|~~~).*|\[![A-Z]+\]"
)

#: An inline code span in running text, which is content rather than
#: prose: `"1.2"` as a requirement, `from_secs_f32(0.5)` as a literal. A
#: run of backticks closes only on a run of the same length, as in
#: CommonMark, so a ``x`y`` span holds a backtick.
CODE_SPAN: Final = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")


def words(text: str) -> tuple[str, ...]:
    """Return the words of running text, split at whitespace.

    A code span and a link are each one word with the spaces inside them
    kept, and a line break inside one becomes a space.
    """
    out: list[str] = []
    word: list[str] = []
    i = 0
    while i < len(text):
        end = _inline_end(text, i)
        if end > i:
            word.append(re.sub(r"[ \t]*\n[ \t]*", " ", text[i:end]))
            i = end
        elif text[i].isspace():
            if word:
                out.append("".join(word))
                word = []
            i += 1
        else:
            word.append(text[i])
            i += 1
    if word:
        out.append("".join(word))
    return tuple(out)


def wrap(words: Sequence[str], width: int = WIDTH) -> list[str]:
    """Fill `words` greedily into lines of at most `width` columns.

    A word that would begin a block if it began a line is kept with the
    word before it, or, first in the paragraph, with the word after it.
    A word wider than `width` gets a line of its own, and passes it.
    """
    units: list[str] = []
    for word in words:
        lone_lead = len(units) == 1 and _LEADS.fullmatch(units[0]) is not None
        if units and (_LEADS.fullmatch(word) is not None or lone_lead):
            units[-1] = f"{units[-1]} {word}"
        else:
            units.append(word)
    out: list[str] = []
    for unit in units:
        if out and len(out[-1]) + 1 + len(unit) <= width:
            out[-1] = f"{out[-1]} {unit}"
        else:
            out.append(unit)
    return out


def opening_span(text: str) -> str | None:
    """Return the code of the span `text` opens with, or None.

    As CommonMark reads a code span: a run of backticks, closed by the
    next run of exactly as many, its line breaks read as spaces and one
    space taken from each end when both have one and the code is not
    only spaces. None, too, for a span that holds nothing but spaces.
    """
    if not text.startswith("`"):
        return None
    run = _run(text, 0)
    close = _closing(text, run, run)
    if close < 0:
        return None
    code = text[run:close].replace("\n", " ")
    if len(code) > 1 and code[0] == code[-1] == " " and code.strip(" "):
        code = code[1:-1]
    return code if code.strip(" ") else None


def _inline_end(text: str, i: int) -> int:
    """Return where the code span, link or escape starting at `i` ends.

    `i` itself when none starts there.
    """
    if text[i] == "\\" and i + 1 < len(text) and not text[i + 1].isspace():
        return i + 2
    if text[i] == "`":
        run = _run(text, i)
        close = _closing(text, i + run, run)
        return close + run if close >= 0 else i + run
    if text.startswith(("[", "!["), i):
        return _link_end(text, i)
    return i


def _run(text: str, i: int) -> int:
    """Return the length of the run of backticks starting at `i`."""
    j = i
    while j < len(text) and text[j] == "`":
        j += 1
    return j - i


def _closing(text: str, i: int, run: int) -> int:
    """Find where the next run of exactly `run` backticks is, or -1."""
    while (i := text.find("`", i)) >= 0:
        found = _run(text, i)
        if found == run:
            return i
        i += found
    return -1


def _link_end(text: str, i: int) -> int:
    """Return where `[text](target)` or `![text](target)` at `i` ends.

    `i` when no link starts there.
    """
    close = _matching(text, i + text.startswith("!", i), "[", "]")
    if close < 0 or not text.startswith("(", close + 1):
        return i
    end = _matching(text, close + 1, "(", ")")
    return end + 1 if end >= 0 else i


def _matching(text: str, i: int, opener: str, closer: str) -> int:
    """Return the `closer` that balances the `opener` at `i`, or -1.

    Code spans and escapes inside are stepped over, and a blank line
    ends the search, as it ends a paragraph.
    """
    depth, j = 0, i
    while j < len(text):
        c = text[j]
        if c in "`\\":
            j = max(_inline_end(text, j), j + 1)
            continue
        if text.startswith("\n\n", j):
            return -1
        depth += (c == opener) - (c == closer)
        if depth == 0:
            return j
        j += 1
    return -1
