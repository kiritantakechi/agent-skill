"""The harness meets the standard it ships for its own language.

python-style's assets are the configuration in force here: ruff extends
the shipped `ruff.toml` and ty runs under the shipped `ty.toml`. These
tests run both tools over the harness, show that each would fail on a
finding, and hold the repository's configuration to the shipped one.
PS-DOC-01's imperative mood, which the shipped configuration leaves to
review, is held here by the verbs the harness's docstrings open with.
"""

import ast
import re
import tomllib
from pathlib import Path
from typing import Any
lazy from collections.abc import Iterator

from agent_skill.ids import Location
from agent_skill.lang.python import INTERPRETER, cooldown
from agent_skill.layout import SKILLS
from agent_skill.proc import run

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / SKILLS / "python-style" / "assets"
TY = ("ty", "check", "--config-file", str(ASSETS / "ty.toml"))
TREES = ("src", "tests")

#: The harness's relaxations of the shipped configuration, each with its
#: reason. Adding one is an edit here, beside its reason, not one made
#: in passing.
RELAXED = {
    # The report a run prints is the program's output; T201 is about
    # diagnostics written with `print`.
    "src/agent_skill/cli.py": ["T201"],
}

#: A module with one finding for each tool.
PROBE = """def double(x):
    return x * 2


count: int = "three"
"""

#: Every verb a function's docstring opens with (PS-DOC-01). A summary
#: completes "call this to ___", so it is a command. A verb new to the
#: harness is added here, where whoever adds it reads it as one.
IMPERATIVE = frozenset(
    {
        "Add",
        "Analyse",
        "Apply",
        "Build",
        "Carry",
        "Check",
        "Clear",
        "Collapse",
        "Compile",
        "Complain",
        "Copy",
        "Count",
        "Delete",
        "Describe",
        "Drop",
        "Fence",
        "Fill",
        "Find",
        "Flag",
        "Fold",
        "Format",
        "Guess",
        "Hold",
        "Import",
        "Inject",
        "Iterate",
        "Join",
        "Judge",
        "Keep",
        "Kill",
        "Lay",
        "Leave",
        "Lift",
        "Link",
        "List",
        "Locate",
        "Make",
        "Miscount",
        "Move",
        "Name",
        "Note",
        "Pair",
        "Point",
        "Print",
        "Project",
        "Prune",
        "Put",
        "Quote",
        "Read",
        "Record",
        "Refuse",
        "Register",
        "Remove",
        "Rename",
        "Render",
        "Replace",
        "Report",
        "Require",
        "Return",
        "Rewrite",
        "Run",
        "Say",
        "Show",
        "Single-quote",
        "Spell",
        "Split",
        "Start",
        "Stop",
        "Swap",
        "Take",
        "Turn",
        "Undo",
        "Unlabel",
        "Write",
        "Yield",
        "Zip",
    }
)

#: Decorators whose function names an attribute: its docstring says what
#: the attribute is, as pydocstyle's D401 leaves it to.
ATTRIBUTES = frozenset({"property", "cached_property"})

#: A function opening each way PS-DOC-01 refuses, then one of each kind
#: it leaves alone: a command, a property, and a test.
MOODS = """def returns():
    'Returns the answer.'


def noun():
    'The answer.'


def code():
    '`answer` as text.'


def question():
    'Is this the answer?'


def command():
    'Return the answer.'


class Answer:
    @property
    def value(self):
        'The answer itself.'


def test_answer():
    'The answer is right.'
"""


def pyproject() -> dict[str, Any]:
    return tomllib.loads((ROOT / "pyproject.toml").read_text())


def strays(source: str) -> Iterator[tuple[int, str]]:
    """Yield each summary in `source` PS-DOC-01 refuses, by its line.

    A test's docstring is exempt as a test's name is (PS-TEST-06), and
    a property's as D401 exempts it; a function with none is D103's.
    """
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        doc = ast.get_docstring(node)
        decorators = {ast.unparse(d).rpartition(".")[2] for d in node.decorator_list}
        if doc is None or node.name.startswith("test_") or decorators & ATTRIBUTES:
            continue
        verb = re.match(r"[A-Z][a-z]*(?:-[a-z]+)*\b", doc)
        if verb is None or verb.group() not in IMPERATIVE:
            yield node.lineno, doc.partition("\n")[0]


def test_ruff_finds_nothing_in_the_harness() -> None:
    lint = run(["ruff", "check", *TREES], cwd=ROOT)
    assert lint.ok, lint.out
    layout = run(["ruff", "format", "--check", *TREES], cwd=ROOT)
    assert layout.ok, layout.out


def test_ty_finds_nothing_in_the_harness() -> None:
    result = run([*TY, *TREES], cwd=ROOT)
    assert result.ok, result.out


def test_both_tools_fail_on_a_finding(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text(PROBE)
    config = str(ROOT / "pyproject.toml")

    lint = run(["ruff", "check", "--config", config, str(probe)], cwd=ROOT)
    types = run([*TY, str(probe)], cwd=ROOT)

    assert not lint.ok
    assert "ANN001" in lint.out
    assert not types.ok
    assert "invalid-assignment" in types.out


def test_every_function_docstring_opens_with_a_command() -> None:
    stray = [
        f"{path.relative_to(ROOT)}:{line}: {summary}"
        for tree in TREES
        for path in sorted((ROOT / tree).rglob("*.py"))
        for line, summary in strays(path.read_text())
    ]
    assert not stray, "\n".join(stray)


def test_the_mood_check_fails_on_a_finding() -> None:
    assert [summary for _, summary in sorted(strays(MOODS))] == [
        "Returns the answer.",
        "The answer.",
        "`answer` as text.",
        "Is this the answer?",
    ]


def test_the_ruff_configuration_is_the_shipped_one() -> None:
    ruff = pyproject()["tool"]["ruff"]
    shipped = tomllib.loads((ASSETS / "ruff.toml").read_text())
    ignores = ruff["lint"]["per-file-ignores"]

    assert ruff["extend"] == f"{SKILLS}/python-style/assets/ruff.toml"
    assert set(ruff) <= {"extend", "src", "lint"}
    assert set(ruff["lint"]) == {"per-file-ignores"}
    for glob, codes in shipped["lint"]["per-file-ignores"].items():
        assert ignores.pop(glob) == codes, f"`{glob}` is restated differently"
    assert ignores == RELAXED


def test_the_harness_runs_on_the_target_the_standard_names() -> None:
    project = pyproject()
    shipped = tomllib.loads((ASSETS / "pyproject.toml").read_text())
    target = tomllib.loads((ASSETS / "ty.toml").read_text())["environment"]

    assert project["project"]["requires-python"] == f">={target['python-version']}"
    assert project["build-system"] == shipped["build-system"]
    assert (ROOT / ".python-version").read_text().strip() == str(INTERPRETER)


def test_the_harness_keeps_the_cooldown_it_ships() -> None:
    """PS-BUILD-11 holds of this project as of the template it ships."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    found = list(cooldown(project, Location(file="pyproject.toml")))
    assert not found, [f.message for f in found]
