"""rust-style: its own `[M]` rules, applied to its own examples."""

import re
from dataclasses import replace
lazy from collections.abc import Iterator

from agent_skill.ids import RuleId, Version
from agent_skill.lang.rust import EDITION, RUST_STYLE
from agent_skill.profiles.record import (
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
from agent_skill.report import Level, declare, fail, note
lazy from agent_skill.model import Block
lazy from agent_skill.report import Finding

#: A doc comment inside an example explains the API, not the skill.
META = (
    r"\b(this example|this rule|the wrapper|as shipped|the block|"
    r"what makes .* testable|for the purposes of)\b"
)

#: The item a line belongs to is declared `#[repr(C)]`: one of the
#: thirteen lines above it says so, before the `}` that closes the item
#: above. Per line, not per block, so a block that mixes a
#: layout-sensitive type with an ordinary one still reports the
#: ordinary one.
REPR_C = Near(r"repr\(C\)", above=13, stop=r"^\s*\}", own=False)

# The branches of `conventions` this standard's own rules fire through.
BOOL_PARAMETER = declare("conventions", "rs_bool_parameter", Level.FAIL)
QUESTION_NAME = declare("conventions", "rs_question", Level.NOTE)
PUBLIC_FIELD = declare("conventions", "rs_public_field", Level.FAIL)
TUPLE_FIELD = declare("conventions", "rs_tuple_field", Level.FAIL)
SETTER = declare("conventions", "rs_setter", Level.FAIL)
META_DOC = declare("conventions", "rs_meta_doc", Level.FAIL)
UNUSED_DEFAULT = declare("conventions", "rs_unused_default", Level.NOTE)
PUBLIC_MODULE = declare("conventions", "rs_public_module", Level.FAIL)

CONVENTIONS = (
    # RS-API-21 — a public signature never takes a bare `bool`.
    LineRule(
        BOOL_PARAMETER,
        r"\bpub (?:async )?fn (\w+)\s*(?:<[^>]*>)?\((?=[^)]*:\s*bool\b)[^)]*\)",
        "`{1}` takes a bool parameter (RS-API-21)",
        unless_own=RuleId.parse("RS-API-21"),
    ),
    # RS-NAME-21 — a `bool`-returning method reads as a question.
    LineRule(
        QUESTION_NAME,
        r"\bpub (?:async )?fn "
        r"(?!is_|has_|can_|should_|may_|will_|wants_|allows_|accepts_|needs_|"
        r"contains|starts_with|ends_with|matches|intersects|all_|any_|"
        r"exceeds|fits|owns|holds|knows)"
        r"(\w+)\([^)]*\)\s*->\s*bool\b",
        "`{1}` returns bool but does not read as a question (RS-NAME-21)",
    ),
    # RS-API-18 — no public field, tuple fields included.
    LineRule(
        PUBLIC_FIELD,
        r"^\s+pub [a-z_]\w*:",
        "public struct field outside `#[repr(C)]` (RS-API-18)",
        comments=True,
        unless=Unless(near=(REPR_C,)),
    ),
    LineRule(TUPLE_FIELD, r"struct \w+\(\s*pub ", "public tuple field (RS-API-18)"),
    # House convention — a by-value setter is `with_*`: a method that
    # takes `self` by value, assigns a field in its first lines, and
    # returns `Self` without taking another `Self`.
    LineRule(
        SETTER,
        r"\bpub fn (?!with_|from_)(\w+)\((?:mut )?self"
        r"(?:,\s*(?![^)]*:\s*(?:&\s*)?Self\b)[^)]*)?\)\s*->\s*Self\b",
        "by-value setter `{1}` is not spelled `with_*`",
        needs=(Near(r"self\.\w+\s*=[^=]", below=7),),
    ),
    LineRule(
        META_DOC,
        rf"(?i)^\s*///.*{META}",
        "doc comment discusses the example rather than the API",
        comments=True,
    ),
)


def unused_defaults(b: Block) -> Iterator[Finding]:
    """Flag a derived `Default` nobody can reach: it is dead weight.

    Read across the whole example rather than a line: whether anything
    reaches the derive is a fact about every other line of it.
    """
    for m in re.finditer(
        r"#\[derive\([^)]*\bDefault\b[^)]*\)\]\s*\n"
        r"(?:\s*#\[[^\]]*\]\s*\n)*\s*pub enum (\w+)",
        b.body,
    ):
        name = m.group(1)
        if not (
            re.search(rf":\s*(Option<)?{name}\b", b.body)
            or f"{name}::default()" in b.body
            or "..Default::default()" in b.body
            or f"<{name}>" in b.body
        ):
            yield note(
                f"`{name}` derives Default that nothing in the block uses",
                b.where,
                UNUSED_DEFAULT,
            )


#: A module an example declares public, and what follows its name: `;`
#: for one in a file of its own, `{` for one written in place.
PUB_MOD = re.compile(r"^[ \t]*pub mod (\w+)\s*([;{])", re.MULTILINE)

#: What a namespace module may hold besides its `pub use` lines.
NOT_AN_ITEM = re.compile(r"//[^\n]*|#!?\[[^\]]*\]|\s+")


def public_modules(b: Block) -> Iterator[Finding]:
    """Flag a `pub mod` that is a second path to its items (RS-API-04).

    `__private` is macro support, and a module written in place whose
    body is `pub use` lines and nothing else is the namespace two
    clashing names need. Read across the block rather than a line: what
    a module holds is a fact about every line up to its closing brace.
    """
    code = b.code
    for m in PUB_MOD.finditer(code):
        name, opens = m.group(1), m.group(2)
        if name.startswith("__"):
            continue
        if opens == "{":
            body = _braced(code, m.end())
            rest = NOT_AN_ITEM.sub("", re.sub(r"\bpub use [^;]*;", "", body))
            if not rest:
                continue
        line = code.count("\n", 0, m.start())
        yield fail(
            f"`pub mod {name}` gives its items a second path; keep it private and "
            "re-export from the root (RS-API-04)",
            b.where_at(line),
            PUBLIC_MODULE,
        )


def _braced(code: str, start: int) -> str:
    """Return the text from `start` up to the brace that closes it."""
    depth = 1
    for i in range(start, len(code)):
        depth += {"{": 1, "}": -1}.get(code[i], 0)
        if depth == 0:
            return code[start:i]
    return code[start:]


PROFILE = Profile(
    name="rust-style",
    prefix="RS",
    languages=("rust",),
    marked_languages=("toml",),
    tools=("rustc", "clippy", "rustdoc"),
    language="Rust",
    verified_as="compiles as written against Rust {toolchain}, edition 2024",
    strict_scope="library and high-reliability",
    # Each `env` function edition 2024 made `unsafe`, as a call: the
    # migration table's `gone` row names it, and its probe compiles the
    # call outside `unsafe`.
    toolchain=replace(
        RUST_STYLE,
        unsafe_calls={
            "env::remove_var": 'std::env::remove_var("KEY")',
            "env::set_var": 'std::env::set_var("KEY", "value")',
        },
    ),
    edition=Version.parse(EDITION),
    # Each snippet is the defect its rule forbids, written the way it
    # turns up in real code. A fixture shaped to match proves the
    # fixture, not the pattern.
    fires=keyed(
        {
            # A dependency the standard library replaced, one per
            # pattern.
            "RS-MIG-03": ('lazy_static = "1.5"', 'fd-lock = "4"'),
            # A grab-bag module, declared inline and from a file.
            "RS-NAME-04": ("pub mod utils;", "mod helpers {"),
            "RS-DATA-07": ("pub fn items(&self) -> &Vec<Item> {",),
            "RS-OUT-02": ('    print!("{name}: ");',),
            "RS-OUT-03": ("        std::process::exit(2);",),
            "RS-OUT-07": ("    env_logger::init();",),
            "RS-API-42": ("pub fn set_limit(&mut self, limit: usize) -> &mut Self {",),
            "RS-BUILD-13": ('serde = { version = "1", optional = true }',),
            "RS-BUILD-46": (
                "- uses: actions/checkout@v7",
                "- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            ),
            "RS-BUILD-20": ('serde = "=1.0.200"',),
            "RS-BUILD-22": ("#![deny(missing_docs)]",),
            "RS-BUILD-23": ('pedantic = "allow"',),
            "RS-BUILD-25": (
                'RUSTFLAGS="-Dwarnings" cargo build',
                'RUSTDOCFLAGS="-D warnings" cargo doc',
            ),
            "RS-CONC-24": ("let guard = state.lock().unwrap();",),
            "RS-CONC-27": (
                "static mut COUNTER: u32 = 0;",
                "static CACHE: Mutex<Option<Config>> = Mutex::new(None);",
            ),
            "RS-DOC-25": ("    // TODO: handle the empty case",),
            "RS-ERR-08": ("let n = s.parse::<u32>().map_err(|_| Error::Parse)?;",),
            "RS-ERR-26": ('panic = "abort"',),
            "RS-API-05": ("pub use crate::matcher::*;",),
            "RS-NAME-06": ("use-simd = []",),
            "RS-NAME-15": ("pub fn get_name(&self) -> &str {",),
            "RS-NAME-20": ("pub fn new_with_capacity(capacity: usize) -> Self {",),
            "RS-NAME-28": ("pub trait ParserTrait {",),
            "RS-NAME-32": ("fn first<'life>(items: &'life [u8]) -> &'life u8 {",),
            "RS-NAME-34": (
                'let message = format!("the connection to {host} was closed by the '
                + 'peer before the handshake finished");',
            ),
            "RS-OWN-29": ("let shared: Arc<String> = Arc::new(name);",),
            "RS-PERF-19": ("reader.read(&mut [0u8; 1])?;",),
            "RS-TEST-18": ('let path = Path::new("/tmp/out.txt");',),
            "RS-TRAIT-25": (
                "default fn describe(&self) -> String {",
                "#![feature(specialization)]",
            ),
            "RS-MIG-04": (
                "counter.fetch_update(Ordering::SeqCst, Ordering::SeqCst, step)",
                "let ceiling = std::i32::MAX;",
            ),
            "RS-DOC-19": ("    // let unused = compute_total(&items);",),
            "RS-DOC-27": ("/// See [the guide](https://docs.rs/serde/latest/serde/).",),
            "RS-ERR-34": ("    type Err = Infallible;", "pub enum Never {}"),
            "RS-FUNC-08": (
                'let name = line.strip_prefix("> ").unwrap_or(line);',
                'path.strip_suffix(".tmp").unwrap_or(path)',
            ),
            "RS-OWN-35": ('scopeguard = "1.2"', 'defer = { version = "0.2" }'),
            # A free function and a module constant on the surface.
            "RS-API-11": (
                "pub fn parse_config(text: &str) -> Result<Config, Error> {",
                "pub const DEFAULT_PORT: u16 = 8080;",
            ),
            "RS-FUNC-24": ("    pub const fn default_port() -> u16 {",),
        }
    ),
    # Each of these ships an `rg` pattern that no fixture in `fires`
    # proves yet. Giving one a fixture means deleting it here, which
    # `sensitivity` insists on, so the list only shrinks.
    unproven=rules(
        "RS-API-18",
        "RS-MOD-07",
        "RS-API-04",
        "RS-OWN-33",
    ),
    # Measured, not judged: each of these was promoted to accuse and
    # hit the standard's own compliant examples. The reason names what
    # the span finds and what, outside the match, decides whether the
    # hit is a defect — never how many examples it hit the day someone
    # measured, which is a number `_render` already prints live two
    # fields away and nothing re-measures.
    not_decisive=keyed(
        {
            "RS-API-42": NotDecisive(
                "fn set_",
                "the span finds every `set_` method; whether the type is a builder "
                "decides, and an ordinary struct's setter is not this rule's subject",
            ),
            "RS-ERR-08": NotDecisive(
                "map_err(|_|",
                "the span finds every erased error; whether the erasure is a "
                "commented decision rather than an oversight decides",
            ),
            "RS-NAME-15": NotDecisive(
                "fn get_",
                "the span finds every `get_`; whether the method returns `Option` or "
                "`Result`, or is the `_unchecked`/`_mut` sibling of one that does, "
                "decides",
            ),
            "RS-OUT-03": NotDecisive(
                "each hit in library code",
                "the pattern finds every print and exit; whether the file is library "
                "code rather than `main`, a test or an example decides",
            ),
            "RS-PERF-08": NotDecisive(
                "Vec::new",
                "the span finds every `Vec::new`; whether it sits inside a loop body "
                "decides, which is a fact about what encloses it",
            ),
        }
    ),
    exempt=keyed(
        {
            # RS-API-18: "Every hit that is not on a `#[repr(C)]` type
            # is a defect"
            "RS-API-18": Unless(near=(REPR_C,)),
            # RS-FUNC-24: "each hit that returns anything but `Self`"
            "RS-FUNC-24": Unless(near=(Near(r"->\s*Self\b"),)),
        }
    ),
    domain={
        "ownership": "the borrow checker",
        "traits": "traits and their dispatch",
        "functional": "expressions and iterator adapters",
        "macros": "declarative and procedural macros",
        "unsafe": "unsafe code and the soundness it takes on",
        "cli": "a binary's command line: arguments, environment and signals",
    },
    # The eval suite's cases: two BAD examples to review, two spellings
    # the target rejects (one-abstract-standard, decision 8).
    evals=Evals(
        review=listed("RS-OUT-02", "RS-OUT-03"),
        migrate=("#[no_mangle]", "gen"),
    ),
    conventions=CONVENTIONS,
    structural=(unused_defaults, public_modules),
)
