"""python-style: its own `[M]` rules, applied to examples and prose."""

lazy from typing import Final

from agent_skill.lang.python import PythonSnippet
from agent_skill.profiles.record import (
    ABOUT_THE_EXAMPLE,
    Evals,
    LineRule,
    Near,
    NotDecisive,
    Profile,
    Unless,
    keyed,
    listed,
    rules,
)
from agent_skill.report import Branch, Level

#: How the examples are run, typed and linted. A fenced snippet has no
#: project around it, so the allowlist holds the rules about a project's
#: shape; `ty_rules` is each rule `assets/ty.toml` enables that is off
#: by default, named one at a time for the reason the asset gives.
SNIPPET: Final = PythonSnippet(
    allowlist={
        "D100": "a snippet is not a module, so it has no module docstring",
        "D103": (
            "a snippet's function shows one rule, and the chapter around it "
            "is its documentation"
        ),
        "INP001": (
            "a snippet is a file of its own, in no package, with no "
            "`__init__.py` beside it"
        ),
        "N999": (
            "a snippet's file is named by the harness, so its module name "
            "says nothing a reader chose"
        ),
        "S101": (
            "a snippet's tests assert as pytest's do, in a file no test path exempts"
        ),
        "PLR2004": (
            "a snippet's literals are its example's values, and naming each "
            "would bury the line the rule is about"
        ),
    },
    ty_rules={
        "blanket-ignore-comment": "error",
        "dynamic-function-decorator-return": "error",
        "missing-override-decorator": "error",
        "missing-type-argument": "error",
        "unsound-assignment": "error",
        "unsound-return": "error",
        "unsound-yield": "error",
        "unsupported-dynamic-base": "error",
        "disjoint-cast": "error",
        "mismatched-sentinel-name": "error",
        "mismatched-enum-name": "error",
        "mismatched-namedtuple-name": "error",
        "non-exhaustive-match": "error",
        "invalid-legacy-positional-parameter": "warn",
        "division-by-zero": "warn",
        "possibly-missing-attribute": "warn",
        "possibly-missing-import": "warn",
        "possibly-unresolved-reference": "warn",
        "redundant-condition-strict": "warn",
        "truthiness-test-of-none-union": "warn",
    },
)

# The branches of `conventions` and of `prose` this standard's own rules
# fire through.
FUTURE: Final = Branch("conventions", "ps_future", Level.FAIL)
AUGMENTED: Final = Branch("conventions", "ps_augmented", Level.FAIL)
META_DOC: Final = Branch("conventions", "ps_meta_doc", Level.FAIL)
FUTURE_PROSE: Final = Branch("prose", "ps_future", Level.FAIL)

CONVENTIONS: Final = (
    # PS-TYPE — PEP 563 is Superseded, and on 3.14 and later the future
    # import does harm: a library reading annotations gets text it must
    # `eval`.
    LineRule(
        FUTURE,
        r"^\s*from\s+__future__\s+import\s+.*\bannotations\b",
        "`from __future__ import annotations` degrades `annotationlib` "
        "VALUE and FORWARDREF to bare strings; PEP 563 is Superseded",
    ),
    # PS-CONC — a read-modify-write on shared state is not atomic; the
    # GIL only makes it unlikely to interleave, and the free-threaded
    # build has none.
    LineRule(
        AUGMENTED,
        r"^\s*(?:self|cls)\.\w+\s*(?:[+\-*/|&^]|//|\*\*|>>|<<)=",
        "augmented assignment on instance state is a read-modify-write; under "
        "free threading it loses updates (PS-CONC)",
    ),
    LineRule(
        META_DOC,
        rf'(?i)^\s*""".*{ABOUT_THE_EXAMPLE}',
        "docstring discusses the example rather than the API",
        comments=True,
    ),
)

PROSE: Final = (
    # The standard must not recommend a spelling it forbids. A table row
    # is its own list of dead APIs, and a line calling the spelling
    # stale, superseded or forbidden is the rule doing its job; what is
    # left is prose that names it without condemning it.
    LineRule(
        FUTURE_PROSE,
        r"__future__",
        "prose names `__future__` outside a **Check:** without saying it is forbidden",
        unless=Unless(
            near=(
                Near(r"^\s*\|"),
                Near(
                    r"(?i)\b(stale|superseded|forbidden|deprecat|never|no longer|"
                    r"degrade|wrong|dead|remove)"
                ),
            )
        ),
    ),
)


PROFILE: Final = Profile(
    name="python-style",
    prefix="PS",
    languages=("python",),
    marked_languages=("toml",),
    tools=("python", "ty", "ruff"),
    language="Python",
    verified_as="runs as written on free-threaded CPython {pin}",
    strict_scope="library and high-reliability",
    # A removed name raises where it is reached, not when the module is
    # compiled; a removed C API name fails the extension's build.
    reality=("Runs, and behaves differently", "No longer runs or builds"),
    toolchain=SNIPPET,
    # The harness is Python, linted and type-checked under these assets,
    # and its CI is this standard's workflow plus what the harness runs.
    harness=True,
    fires=keyed(
        {
            "PS-API-06": ("from acmewidget._internal import helper",),
            "PS-ASYNC-01": ("loop = asyncio.get_event_loop()",),
            "PS-BUILD-20": (
                "- uses: actions/checkout@v7",
                "- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            ),
            "PS-CONC-23": ("loop = asyncio.new_event_loop()",),
            "PS-CONC-24": ("task = asyncio.create_task(worker())",),
            "PS-MIG-06": ("if json.__version__ < (2, 0):",),
            "PS-OUT-15": ("        sys.exit(2)",),
            "PS-OUT-17": ('RED = "\\x1b[31m"',),
            "PS-TYPE-17": ("    @functools.singledispatchmethod",),
        }
    ),
    unproven=rules(
        "PS-ASYNC-02",
        "PS-ASYNC-04",
        "PS-ASYNC-05",
        "PS-ASYNC-06",
        "PS-ASYNC-08",
        "PS-BUILD-03",
        "PS-BUILD-04",
        "PS-BUILD-09",
        "PS-BUILD-13",
        "PS-BUILD-23",
        "PS-CONC-02",
        "PS-CONC-03",
        "PS-CONC-05",
        "PS-CONC-07",
        "PS-CONC-08",
        "PS-CONC-10",
        "PS-CONC-13",
        "PS-CONC-14",
        "PS-CONC-17",
        "PS-CONC-18",
        "PS-CONC-19",
        "PS-CONC-20",
        "PS-CONC-25",
        "PS-DATA-01",
        "PS-DATA-02",
        "PS-DATA-03",
        "PS-DATA-08",
        "PS-DATA-11",
        "PS-DATA-12",
        "PS-DATA-16",
        "PS-DOC-04",
        "PS-DOC-08",
        "PS-DOC-12",
        "PS-ERR-14",
        "PS-MIG-05",
        "PS-MOD-06",
        "PS-MOD-08",
        "PS-MOD-09",
        "PS-NAME-02",
        "PS-NAME-03",
        "PS-OUT-02",
        "PS-OUT-03",
        "PS-OUT-06",
        "PS-OUT-09",
        "PS-OUT-11",
        "PS-OUT-13",
        "PS-OUT-14",
        "PS-OUT-22",
        "PS-PERF-02",
        "PS-PERF-06",
        "PS-PERF-07",
        "PS-TEST-01",
        "PS-TEST-08",
        "PS-TEST-18",
        "PS-TEST-19",
        "PS-TEST-21",
        "PS-TEST-22",
        "PS-TYPE-04",
        "PS-TYPE-05",
        "PS-TYPE-10",
        "PS-TYPE-11",
        "PS-TYPE-13",
        "PS-TYPE-20",
    ),
    not_decisive=keyed(
        {
            "PS-CONC-02": NotDecisive(
                "read each hit",
                "the pattern finds every compound assignment; whether the target is "
                "reachable from a second thread decides, and a lock or a local "
                "accumulator makes it compliant",
            ),
            "PS-CONC-03": NotDecisive(
                "unless a lock spans both",
                "the pattern finds the test; whether a lock spans the test and the "
                "write decides",
            ),
            "PS-CONC-10": NotDecisive(
                "inside anything threaded",
                "the pattern finds every pop; whether another thread can reach the "
                "container decides, and a stack local to one call is not one it can",
            ),
            "PS-CONC-13": NotDecisive(
                "read what the target closes over",
                "the pattern finds every thread start; what the target closes over "
                "decides, and starting a thread is not itself a defect",
            ),
            "PS-CONC-17": NotDecisive(
                "any hit whose preceding lines are inside",
                "the pattern finds every ContextVar; the scope it is created in "
                "decides, which a line-oriented pattern cannot see",
            ),
            "PS-CONC-18": NotDecisive(
                "whose value was set outside it",
                "the pattern finds every context read; passing the context explicitly "
                "is the compliant form and matches the same pattern",
            ),
            "PS-CONC-20": NotDecisive(
                "applied to a `def` containing `yield`",
                "the pattern finds every `@contextmanager`; what it decorates decides, "
                "and the `with` form the rule recommends matches too",
            ),
            "PS-CONC-24": NotDecisive(
                "every hit not called on a `TaskGroup`",
                "the pattern finds every task start; being inside a `TaskGroup` is "
                "what makes it compliant, and the pattern cannot see the block",
            ),
            "PS-DATA-01": NotDecisive(
                "needs a reason on the line above it",
                "the pattern finds every dataclass; the `frozen=True` argument "
                "decides, and a frozen one matches the same pattern",
            ),
            "PS-DATA-02": NotDecisive(
                "read for `slots=`",
                "the pattern finds every dataclass; the `slots=` argument decides",
            ),
            "PS-DATA-08": NotDecisive(
                "inside class bodies",
                "the pattern finds every call on the right of an assignment; being "
                "inside a class body is what makes it a default, which the pattern "
                "cannot see",
            ),
            # Polarity: this Check asserts the shape is *present*, so
            # its hits are evidence of compliance and reading them as
            # defects inverts the rule.
            "PS-DATA-11": NotDecisive(
                "should be roughly as common as",
                "a presence assertion: the finding is an absence, which no hit can "
                "show",
            ),
            "PS-DATA-12": NotDecisive(
                "every hit is a place a `frozendict` would fail",
                "the rule's own example demonstrates the failing test deliberately, "
                "and a hit in application code is a candidate until the value's "
                "type is known",
            ),
            "PS-DOC-04": NotDecisive(
                "a parenthesized type is the",
                "the pattern finds any indented name followed by a parenthesis, which "
                "matches ordinary prose as readily as a docstring type",
            ),
            "PS-ERR-14": NotDecisive(
                "each hit that only releases a resource",
                "the pattern finds every `finally`; the one inside a `@contextmanager` "
                "is how a context manager is implemented, not a call site that "
                "should have used one",
            ),
            "PS-MOD-08": NotDecisive(
                "read each hit for what",
                "the pattern finds every indented import; what encloses it decides, "
                "and an `if TYPE_CHECKING:` block is indented too",
            ),
            "PS-OUT-13": NotDecisive(
                "is each write part of the result",
                "the pattern finds every write to standard output; whether the text "
                "is the result rather than a diagnostic decides",
            ),
            "PS-OUT-14": NotDecisive(
                "inside any thread target",
                "the pattern finds every `print`; the calling thread decides, and a "
                "module-level print is not a hit",
            ),
            "PS-OUT-15": NotDecisive(
                "outside the entry point",
                "the pattern finds every exit call; whether the file is the entry "
                "point decides, and `main` ends the process by design",
            ),
            "PS-OUT-17": NotDecisive(
                "outside the one function that decides color",
                "the pattern finds every escape sequence; whether it sits behind the "
                "one function that decides color is what the rule asks",
            ),
            "PS-TEST-21": NotDecisive(
                "sleep\\(' tests/",
                "scoped to the test suite: `await asyncio.sleep(...)` in ordinary "
                "code is correct, and the pattern cannot see which tree it is in",
            ),
        }
    ),
    domain={
        "async": "asyncio",
    },
    evals=Evals(
        review=listed("PS-OUT-15", "PS-ERR-21"),
        migrate=("__cached__", "types.CodeType.co_lnotab"),
    ),
    conventions=CONVENTIONS,
    prose=PROSE,
)
