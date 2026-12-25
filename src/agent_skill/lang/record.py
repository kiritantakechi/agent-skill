"""How the harness reads a language: its comments, strings and tests.

And the one grammar a mutant is drawn from, in each language's own
vocabulary (`deletable`).
"""

from dataclasses import dataclass
lazy from collections.abc import Callable, Iterator
lazy from typing import Final

from agent_skill.text import code_only, strip_comment, unquoted


def no_tests(body: str) -> set[int]:  # noqa: ARG001 — the language marks no test
    """Return no line: the harness reads no test in this language."""
    return set()


@dataclass(frozen=True, slots=True)
class Language:
    """How the harness reads a fence's language: comments, files, tests.

    Declared beside the toolchain that compiles it, because each is a
    fact about the language. Python's comment is `#`, and `//` is floor
    division there; in Rust `'` opens a lifetime rather than a string; a
    Python test is a `def test_*` by indentation and a Zig test a `test`
    block by its braces. A language no toolchain declares is read with
    the defaults.

    The last four fields are the vocabulary of the one grammar a mutant
    is drawn from (`deletable`).
    """

    fence: str
    #: what opens a line comment
    comment: str = "//"
    #: what delimits a string
    quotes: str = '"'
    #: whether a string that opens a body is prose, as Python's
    #: docstrings are
    docstrings: bool = False
    #: what a file of it is named
    suffix: str = ".txt"
    #: body-line indices inside a test, for a rule scoped to test code
    tests: Callable[[str], set[int]] = no_tests
    #: Body-line indices that each hold one whole statement, for a
    #: language whose statements do not end in a terminator; None for
    #: one whose lines are read for `;` (`terminated`).
    statements: Callable[[str], set[int]] | None = None
    #: What opens a statement no mutant deletes: a declaration or a
    #: binding, whose deletion only stops the build; an assertion, which
    #: earns its place on the path the tests do not reach; a brace.
    kept: tuple[str, ...] = ()
    #: What ends a statement whose deletion is an equivalent mutant: no
    #: well-defined run can tell it from the original, so no test can
    #: kill it, and it is no mutant at all.
    equivalent: tuple[str, ...] = ()

    def uncommented(self, line: str) -> str:
        """Return `line` without its comment, as this language says."""
        return strip_comment(line, self.comment, self.quotes)

    def code(self, body: str) -> str:
        """Return `body`, every comment removed, its line count kept."""
        return code_only(body, self.comment, self.quotes)

    def whole(self, body: str) -> set[int]:
        """Return the body-line indices holding a whole statement."""
        if self.statements is not None:
            return self.statements(body)
        return terminated(self, body)


#: Each bracket that closes, and the one it closes.
_CLOSES: Final = frozendict({")": "(", "]": "[", "}": "{"})


def terminated(language: Language, body: str) -> set[int]:
    """Return lines ending in `;` whose code leaves no bracket open.

    A whole statement, in a language that ends one with `;`. A line that
    closes what an earlier one opened (`));`) is the tail of a
    statement, and deleting it can only stop the build.
    """
    whole: set[int] = set()
    for i, line in enumerate(body.split("\n")):
        code = language.uncommented(line).strip()
        if code.endswith(";") and _balanced(unquoted(code, language.quotes)):
            whole.add(i)
    return whole


def _balanced(code: str) -> bool:
    """Return whether each bracket `code` opens closes, in order."""
    stack: list[str] = []
    for c in code:
        if c in "([{":
            stack.append(c)
        elif c in _CLOSES and (not stack or stack.pop() != _CLOSES[c]):
            return False
    return not stack


def deletable(language: Language, body: str) -> Iterator[tuple[int, str]]:
    """Yield each line of `body` a mutant deletes, and its statement.

    One grammar for every language, in that language's vocabulary: a
    line holding one whole statement, outside the block's tests, that no
    word the language keeps opens and none it calls equivalent ends.
    """
    lines = body.split("\n")
    for i in sorted(language.whole(body) - language.tests(body)):
        code = language.uncommented(lines[i]).strip()
        if (
            code
            and not code.startswith(language.kept)
            and not code.endswith(language.equivalent)
        ):
            yield i, code
