"""The harness meets the standard it ships for its own language.

python-style's assets are the configuration in force here: ruff extends
the shipped `ruff.toml` and ty runs under the shipped `ty.toml`. These
tests run both tools over the harness, show that each would fail on a
finding, and hold the repository's configuration to the shipped one.
What the shipped configuration leaves to review is held here where the
source can answer it: PS-DOC-01 by the verbs the docstrings open with,
and PS-MOD-09, PS-API-03, PS-TYPE-15 and PS-ERR-01 by the shape of the
package.
"""

import ast
import re
import tomllib
from graphlib import CycleError, TopologicalSorter
from typing import Any
lazy from collections.abc import Iterator, Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.ids import Location
from agent_skill.lang.python import INTERPRETER
from agent_skill.layout import CHECKOUT, SKILLS
from agent_skill.proc import run
from agent_skill.toolchains.python import cooldown

ASSETS: Final = CHECKOUT / SKILLS / "python-style" / "assets"
TY: Final = ("ty", "check", "--config-file", str(ASSETS / "ty.toml"))
TREES: Final = ("src", "tests")

#: The harness's relaxations of the shipped configuration, each with its
#: reason. Adding one is an edit here, beside its reason, not one made
#: in passing.
RELAXED: Final = frozendict(
    {
        # The report a run prints is the program's output; T201 is about
        # diagnostics written with `print`.
        "src/agent_skill/cli.py": ["T201"],
    }
)

#: A module with one finding for each tool.
PROBE: Final = """def double(x):
    return x * 2


count: int = "three"
"""

#: Every verb a function's docstring opens with (PS-DOC-01). A summary
#: completes "call this to ___", so it is a command. A verb new to the
#: harness is added here, where whoever adds it reads it as one.
IMPERATIVE: Final = frozenset(
    {
        "Add",
        "Analyze",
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
ATTRIBUTES: Final = frozenset({"property", "cached_property"})

#: A function opening each way PS-DOC-01 refuses, then one of each kind
#: it leaves alone: a command, a property, and a test.
MOODS: Final = """def returns():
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
    return tomllib.loads((CHECKOUT / "pyproject.toml").read_text())


def strays(source: str) -> Iterator[tuple[int, str]]:
    """Yield each summary in `source` PS-DOC-01 refuses, by its line.

    A test's docstring is exempt as a test's name is (PS-TEST-06), and a
    property's as D401 exempts it; a function with none is D103's.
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


def sources(*trees: str) -> dict[str, str]:
    """Return each module under `trees`, by its dotted name."""
    return {
        ".".join(path.relative_to(CHECKOUT / tree).with_suffix("").parts).removesuffix(
            ".__init__"
        ): path.read_text()
        for tree in trees
        for path in sorted((CHECKOUT / tree).rglob("*.py"))
    }


def cycle(modules: Mapping[str, str]) -> list[str]:
    """Return a loop in what `modules` import from each other, if any.

    A lazy import counts: it moves the moment a cycle bites, and the two
    modules still cannot be read, tested or moved apart.
    """

    def imported(source: str) -> Iterator[str]:
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                yield from (alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                for alias in node.names:
                    inner = f"{node.module}.{alias.name}"
                    yield inner if inner in modules else node.module

    graph = {m: modules.keys() & set(imported(s)) for m, s in modules.items()}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as e:
        return list(e.args[1])
    return []


def beyond_contents(source: str) -> list[str]:
    """Return each statement a package root may not hold (PS-API-03)."""
    doc, *body = ast.parse(source).body
    return [
        ast.unparse(node)
        for node in ([] if _is_docstring(doc) else [doc]) + body
        if not isinstance(node, ast.Import | ast.ImportFrom)
        and not (
            isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "__all__"
        )
    ]


def _is_docstring(node: ast.stmt) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def rebindable(source: str) -> list[str]:
    """Return each module constant not marked `Final` (PS-TYPE-15).

    `__all__` and `pytestmark` are read by those names, and a `sentinel`
    is its own type.
    """
    out = []
    for node in ast.parse(source).body:
        match node:
            case ast.Assign(targets=[ast.Name(id=name)], value=value):
                called = ast.unparse(value).partition("(")[0]
                if name not in {"__all__", "pytestmark"} and called != "sentinel":
                    out.append(name)
            case ast.AnnAssign(target=target, annotation=annotation):
                if not ast.unparse(annotation).startswith("Final"):
                    out.append(ast.unparse(target))
            case _:
                pass
    return out


def test_ruff_finds_nothing_in_the_harness() -> None:
    lint = run(["ruff", "check", *TREES], cwd=CHECKOUT)
    assert lint.ok, lint.out
    layout = run(["ruff", "format", "--check", *TREES], cwd=CHECKOUT)
    assert layout.ok, layout.out


def test_ty_finds_nothing_in_the_harness() -> None:
    result = run([*TY, *TREES], cwd=CHECKOUT)
    assert result.ok, result.out


def test_both_tools_fail_on_a_finding(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text(PROBE)
    config = str(CHECKOUT / "pyproject.toml")

    lint = run(["ruff", "check", "--config", config, str(probe)], cwd=CHECKOUT)
    types = run([*TY, str(probe)], cwd=CHECKOUT)

    assert not lint.ok
    assert "ANN001" in lint.out
    assert not types.ok
    assert "invalid-assignment" in types.out


def test_every_function_docstring_opens_with_a_command() -> None:
    stray = [
        f"{path.relative_to(CHECKOUT)}:{line}: {summary}"
        for tree in TREES
        for path in sorted((CHECKOUT / tree).rglob("*.py"))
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


def test_no_module_imports_what_imports_it() -> None:
    assert cycle(sources("src")) == []


def test_the_cycle_check_fails_on_a_lazy_cycle() -> None:
    a, b = "from pkg.b import f\n", "lazy from pkg import a\n"
    assert set(cycle({"pkg": "", "pkg.a": a, "pkg.b": b})) == {"pkg.a", "pkg.b"}


def test_every_package_root_is_a_table_of_contents() -> None:
    held = {
        str(path.relative_to(CHECKOUT)): beyond_contents(path.read_text())
        for path in sorted((CHECKOUT / "src").rglob("__init__.py"))
    }
    assert not any(held.values()), held


def test_every_module_constant_is_final() -> None:
    held = {m: rebindable(source) for m, source in sources(*TREES).items()}
    assert not any(held.values()), {m: names for m, names in held.items() if names}


def test_the_shape_checks_fail_on_a_finding() -> None:
    module = '"""A module."""\n\nfrom a import b\n\nLIMIT = 3\n__all__ = ["b"]\n'
    assert beyond_contents(module) == ["LIMIT = 3"]
    assert rebindable(module) == ["LIMIT"]


def test_one_exception_is_the_base_of_every_other() -> None:
    """Every other error the harness defines derives from that one."""
    bases = {
        node.name: {ast.unparse(base) for base in node.bases}
        for source in sources("src").values()
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ClassDef) and node.name.endswith("Error")
    }
    assert [name for name, above in bases.items() if not above & bases.keys()] == [
        "HarnessError"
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
    assert (CHECKOUT / ".python-version").read_text().strip() == str(INTERPRETER)


def test_the_harness_keeps_the_cooldown_it_ships() -> None:
    """PS-BUILD-11 holds of this project as of the template it ships."""
    found = list(cooldown(pyproject(), Location(file="pyproject.toml")))
    assert not found, [f.message for f in found]
