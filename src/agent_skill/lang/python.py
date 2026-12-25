"""Python as the harness reads it, and how a skill's examples run.

A block becomes a file of its own, since Python has no container to put
one in, which is also the stronger claim: this text runs as written.
"""

import ast
import re
from dataclasses import dataclass
lazy from collections.abc import Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.ids import Pin
from agent_skill.lang.record import Language


def inside_tests(body: str) -> set[int]:
    """Return body-line indices inside a `def test_*`, by indentation.

    Python has no block delimiter to count, so the end of a test is the
    next line at or below the `def`'s own indentation that is not blank.
    """
    inside: set[int] = set()
    lines = body.split("\n")
    depth: int | None = None
    for i, line in enumerate(lines):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if depth is not None:
            if stripped and indent <= depth:
                depth = None
            else:
                inside.add(i)
                continue
        if re.match(r"^\s*(?:async\s+)?def\s+test_", line):
            depth = indent
            inside.add(i)
    return inside


def statements(body: str) -> set[int]:
    """Return body-line indices of whole statements that do something.

    Python ends a statement at a line's end only outside brackets and
    strings, so its parser says which lines hold one: every statement
    that starts on the line ends there too. A line whose statements do
    nothing when run — `pass`, a docstring, a bare annotation — is left
    out, since no test could notice it gone. Nothing, when the body does
    not parse: running it reports why.
    """
    try:
        tree = ast.parse(body)
    except SyntaxError:
        return set()
    starting: dict[int, list[ast.stmt]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            starting.setdefault(node.lineno, []).append(node)
    return {
        line - 1
        for line, nodes in starting.items()
        if all(n.end_lineno == line for n in nodes) and not all(map(_inert, nodes))
    }


def _inert(node: ast.stmt) -> bool:
    """Return whether `node` does nothing when it runs."""
    match node:
        case ast.Pass() | ast.Expr(value=ast.Constant()):
            return True
        case ast.AnnAssign(value=None):
            return True
        case _:
            return False


#: A mutant deletes no declaration or import, which only stops the block
#: running, and no assertion.
LANGUAGE: Final = Language(
    "python",
    comment="#",
    quotes="\"'",
    docstrings=True,
    suffix=".py",
    tests=inside_tests,
    statements=statements,
    kept=(
        *("def ", "async def ", "class ", "import ", "from ", "@"),
        *("global ", "nonlocal ", "type ", "assert "),
    ),
)

#: The interpreter the examples are written for, resolved through `uv`
#: rather than through PATH: what PATH holds is as a rule a GIL build,
#: where the race a free-threading rule is about does not show.
INTERPRETER: Final = Pin.parse("cpython-3.15.3+freethreaded")


@dataclass(frozen=True, slots=True)
class PythonSnippet:
    """How one skill's python examples are run, typed and linted.

    `ty_rules` is declared here and compared with the shipped `ty.toml`:
    an asset that is also the configuration in force would stand on both
    sides of the comparison, and be checked against nothing. The Rust
    crate's lint table is declared for the same reason.

    `ruff` reads the shipped `ruff.toml` itself, less `allowlist`, since
    a narrower selection would let an example teach what the reader's
    build rejects. `select` and `ignore` serve a standard that ships
    none.
    """

    #: the build every example runs on
    interpreter: Pin = INTERPRETER
    select: tuple[str, ...] = (
        "E9",  # syntax and IO errors
        "F",  # pyflakes: undefined names, unused imports
        "B",  # bugbear: mutable defaults, loop-variable capture
        "UP",  # pyupgrade: the stale spellings this standard forbids
        "SIM",  # simplifiable constructs
        "RUF",  # ruff's own
        "I",  # import order
        "ASYNC",  # blocking calls in async code
        "PERF",  # avoidable overhead
    )
    ignore: tuple[str, ...] = (
        "B008",  # a call in a default is the point of some examples
        "RUF001",  # the prose uses en-dashes deliberately
    )
    #: What the examples are excused from of the shipped `ruff.toml`,
    #: each code with its reason.
    allowlist: Mapping[str, str] = frozendict()
    #: The `ty` rules the examples are checked under, each at its level.
    ty_rules: Mapping[str, str] = frozendict()

    @property
    def pin(self) -> Pin:
        """The interpreter the examples run on."""
        return self.interpreter

    def ruff_args(self, shipped: Path | None = None) -> list[str]:
        """Return the `ruff check` arguments that apply this selection.

        `shipped` is the configuration the standard ships, if it ships
        one.
        """
        if shipped is not None:
            return [
                "--no-cache",
                "--config",
                str(shipped),
                f"--ignore={','.join(self.allowlist)}",
                "--output-format=concise",
            ]
        return [
            "--no-cache",
            "--isolated",
            "--target-version=py315",
            f"--select={','.join(self.select)}",
            f"--ignore={','.join(self.ignore)}",
            "--output-format=concise",
        ]

    def ty_config(self) -> str:
        """Return the `ty.toml` the examples are type-checked under."""
        rules = "\n".join(f'{k} = "{v}"' for k, v in sorted(self.ty_rules.items()))
        return (
            '[environment]\npython-version = "3.15"\n\n'
            f"[rules]\n{rules}\n\n"
            "[analysis]\nstrict-equality-semantics = true\n"
            "strict-generic-narrowing = true\n\n"
            '[terminal]\nerror-on-warning = true\noutput-format = "concise"\n'
        )
