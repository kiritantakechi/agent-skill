"""rust-style: its own `[M]` rules, applied to its own examples."""

import re
lazy from collections.abc import Iterable, Iterator
lazy from typing import Final

from agent_skill.ids import RuleId, Version
from agent_skill.lang.rust import ATTRIBUTE_LINTS, EDITION, RustCrate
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
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.examples import Block

#: Why an example is excused from `missing_docs`.
DOCUMENTS: Final = "a block documents the items its rule is about, not every item"

#: The crate the examples are compiled as, under the lint table the
#: standard ships (`assets/Cargo.toml`) less the entries an example
#: cannot satisfy (`unverifiable`).
CRATE: Final = RustCrate(
    name="rust-style-verify",
    dependencies=('thiserror = "2"', 'log = "0.4"'),
    unsafe_calls={
        "env::remove_var": 'std::env::remove_var("KEY")',
        "env::set_var": 'std::env::set_var("KEY", "value")',
    },
    clippy={
        "avoid-breaking-exported-api": False,
        "allow-unwrap-in-tests": True,
        "allow-expect-in-tests": True,
        "upper-case-acronyms-aggressive": True,
    },
    unverifiable=ATTRIBUTE_LINTS | {"rust.missing_docs", "rust.unsafe_code"},
    excused={
        "missing_docs": DOCUMENTS,
        "unsafe_code": "the `unsafe` chapter's examples are the code it is about",
    },
    lints={
        "rust": {
            "missing_debug_implementations": '"deny"',
            "unreachable_pub": '"warn"',
            "unused_qualifications": '"warn"',
            "elided_lifetimes_in_paths": '"warn"',
            "explicit_outlives_requirements": '"warn"',
        },
        "clippy": {
            "pedantic": '{ level = "warn", priority = -1 }',
            "unwrap_used": '"deny"',
            "expect_used": '"deny"',
            "panic": '"deny"',
            "todo": '"deny"',
            "unimplemented": '"deny"',
            "indexing_slicing": '"deny"',
            "dbg_macro": '"deny"',
            "undocumented_unsafe_blocks": '"deny"',
            "multiple_unsafe_ops_per_block": '"deny"',
            "mem_forget": '"deny"',
            "exit": '"deny"',
            "deprecated_attributes_without_note": '"warn"',
            "redundant_test_prefix": '"warn"',
            "mod_module_files": '"warn"',
            "wildcard_enum_match_arm": '"warn"',
            "redundant_pub_crate": '"allow"',
        },
        "rustdoc": {
            "broken_intra_doc_links": '"deny"',
        },
    },
)

#: The item a line belongs to is declared `#[repr(C)]`: one of the
#: thirteen lines above it says so, before the `}` that closes the item
#: above. Per line, not per block, so a block that mixes a
#: layout-sensitive type with an ordinary one still reports the ordinary
#: one.
REPR_C: Final = Near(r"repr\(C\)", above=13, stop=r"^\s*\}", own=False)
#: A setter's first lines assign a field of `self`, or build `Self` from
#: it; the method after it is not read.
ASSIGNS_SELF: Final = Near(r"self\.\w+\s*=[^=]|\.\.self\b", below=7, within=True)

# The branches of `conventions` this standard's own rules fire through.
BOOL_PARAMETER: Final = Branch("conventions", "rs_bool_parameter", Level.FAIL)
QUESTION_NAME: Final = Branch("conventions", "rs_question", Level.NOTE)
PUBLIC_FIELD: Final = Branch("conventions", "rs_public_field", Level.FAIL)
TUPLE_FIELD: Final = Branch("conventions", "rs_tuple_field", Level.FAIL)
SETTER: Final = Branch("conventions", "rs_setter", Level.FAIL)
META_DOC: Final = Branch("conventions", "rs_meta_doc", Level.FAIL)
UNUSED_DEFAULT: Final = Branch("conventions", "rs_unused_default", Level.NOTE)
PUBLIC_MODULE: Final = Branch("conventions", "rs_public_module", Level.FAIL)
NAMESPACE: Final = Branch("conventions", "rs_namespace", Level.FAIL)
FREE_ITEM: Final = Branch("conventions", "rs_free_item", Level.FAIL)

#: An attribute that publishes a function by symbol or as a macro rather
#: than by path, which RS-API-11 leaves free: on one of the three lines
#: above, before the `}` that closes the item above.
BY_SYMBOL: Final = Near(
    r"#\[(?:proc_macro\w*|unsafe\((?:no_mangle|export_name)\b)",
    above=3,
    stop=r"^\s*\}",
    own=False,
)

CONVENTIONS: Final = (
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
        needs=(ASSIGNS_SELF,),
    ),
    # RS-API-11 — the surface is types and traits: a function, static or
    # constant at the top of an example is a free item on it. One under
    # `__private` is indented, and so is never read.
    LineRule(
        FREE_ITEM,
        r'^pub (?:(?:const |async |unsafe |extern "C" )*fn|static'
        r"|const(?! fn\b)) (\w+)",
        "`{1}` is a free item on the surface; make it an associated one (RS-API-11)",
        unless_own=RuleId.parse("RS-API-11"),
        unless=Unless(near=(BY_SYMBOL,)),
    ),
    LineRule(
        META_DOC,
        rf"(?i)^\s*///.*{ABOUT_THE_EXAMPLE}",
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
            yield Finding(
                f"`{name}` derives Default that nothing in the block uses",
                b.where,
                UNUSED_DEFAULT,
            )


#: A module an example declares public, the attributes written before it
#: on its line, and what follows its name: `;` for one in a file of its
#: own, `{` for one written in place.
PUB_MOD: Final = re.compile(
    r"^([ \t]*)((?:#\[[^\]\n]*\][ \t]*)*)pub mod (?:r#)?(\w+)\s*([;{])", re.MULTILINE
)

#: A `pub use` item, and the tree of paths it names.
PUB_USE: Final = re.compile(r"\bpub use ([^;]*);")

#: A type or trait an example defines in place, by name.
PUB_TYPE: Final = re.compile(
    r"^pub (?:struct|enum|union|trait|type) (\w+)", re.MULTILINE
)

#: A `pub use` of a path with no `::` in it: a whole crate, as a module.
PUB_CRATE: Final = re.compile(r"^pub use (?:::)?(\w+)(?: as (\w+))?;", re.MULTILINE)

#: What a namespace module may hold besides its `pub use` items.
NOT_AN_ITEM: Final = re.compile(r"#!?\[[^\]]*\]|\s+")

#: What can hold a brace or a bracket without being code: a comment, a
#: string, a character.
INERT: Final = re.compile(
    r"//[^\n]*|/\*.*?\*/|r(#*)\".*?\"\1|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])'",
    re.DOTALL,
)


#: What each kind of public module is told.
SECOND_PATH: Final = (
    "gives its items a second path; keep it private, re-export from the root"
)
UNHIDDEN: Final = "puts macro support on the surface without `#[doc(hidden)]`"
GLOB: Final = "re-exports a glob, which publishes whatever the module grows"
LONELY: Final = "re-exports `{}`, which the root can publish itself"
WHOLE_CRATE: Final = "publishes a whole crate as a module, a second path to its items"


def public_modules(b: Block) -> Iterator[Finding]:
    """Flag a `pub mod` that is a second path to its items (RS-API-04).

    Two may stand at the top of a block. `#[doc(hidden)] pub mod
    __private` is macro support (RS-API-06). A module written in place
    whose body is `pub use` items and nothing else is the namespace two
    clashing names need, so each name it brings in must also name a
    different item that the root or another such module brings in, and a
    glob never does. Read across the block, with comments, strings and
    characters blanked first: what a module holds is a fact about every
    line up to its closing brace, and a brace in a comment is none of
    it.
    """
    code = _blanked(b.code)
    namespaces: dict[re.Match[str], dict[str, str]] = {}
    for m in PUB_MOD.finditer(code):
        indent, attributes, name, opens = m.groups()
        if indent:
            yield _public_module(b, code, m, SECOND_PATH)
        elif name == "__private":
            if "doc(hidden)" not in attributes + _attributes_above(code, m.start()):
                yield _public_module(b, code, m, UNHIDDEN)
        elif opens == "{" and not _not_a_use(body := _braced(code, m.end())):
            namespaces[m] = _exports(PUB_USE.findall(body))
        else:
            yield _public_module(b, code, m, SECOND_PATH)
    # A name the root defines clashes as surely as one it re-exports.
    root = _exports(u.group(1) for u in PUB_USE.finditer(code) if _top(code, u.start()))
    root |= {
        t.group(1): t.group(1) for t in PUB_TYPE.finditer(code) if _top(code, t.start())
    }
    for m, names in namespaces.items():
        others = [root, *(n for o, n in namespaces.items() if o is not m)]
        if "*" in names:
            yield _public_module(b, code, m, GLOB, NAMESPACE)
        elif lonely := [
            name
            for name, path in names.items()
            if not any(other.get(name, path) != path for other in others)
        ]:
            yield _public_module(b, code, m, LONELY.format(lonely[0]), NAMESPACE)


def public_crates(b: Block) -> Iterator[Finding]:
    """Flag a `pub use` of a whole crate at the root (RS-API-04).

    A path with no `::` names a crate, and re-exported whole it is a
    module of this one, with every item of it a second path.
    """
    code = _blanked(b.code)
    for m in PUB_CRATE.finditer(code):
        if _top(code, m.start()):
            yield Finding(
                f"`{m.group().rstrip(';')}` {WHOLE_CRATE} (RS-API-04)",
                b.where_at(code.count("\n", 0, m.start())),
                PUBLIC_MODULE,
            )


def _blanked(code: str) -> str:
    """Return `code`, each comment, string and character as spaces."""
    return INERT.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), code)


def _top(code: str, start: int) -> bool:
    """Return whether `start` is outside every brace: at the root."""
    return code.count("{", 0, start) == code.count("}", 0, start)


def _public_module(
    b: Block,
    code: str,
    m: re.Match[str],
    problem: str,
    branch: Branch = PUBLIC_MODULE,
) -> Finding:
    """Return the finding for the `pub mod` that `m` matched."""
    return Finding(
        f"`pub mod {m.group(3)}` {problem} (RS-API-04)",
        b.where_at(code.count("\n", 0, m.start())),
        branch,
    )


def _not_a_use(body: str) -> str:
    """Return what a module's body holds besides `pub use` items."""
    return NOT_AN_ITEM.sub("", PUB_USE.sub("", body))


def _attributes_above(code: str, start: int) -> str:
    """Return the attribute lines directly above the line at `start`."""
    above = code[:start].split("\n")[:-1]
    kept: list[str] = []
    while above and above[-1].strip().startswith("#["):
        kept.append(above.pop())
    return "".join(kept)


def _exports(trees: Iterable[str]) -> dict[str, str]:
    """Return each name some `pub use` tree brings in, and its path.

    `*` stands for a glob. A path drops `crate::` and `self::`, so two
    spellings of one item read as the same path.
    """
    names: dict[str, str] = {}
    for tree in trees:
        names |= _leaves(re.sub(r"\s+", " ", tree).strip())
    return names


def _leaves(tree: str, prefix: str = "") -> dict[str, str]:
    """Return what a `use` tree brings in under `prefix`, with paths."""
    head, brace, rest = tree.partition("{")
    if not brace:
        path, _, alias = tree.partition(" as ")
        path = re.sub(r"^(crate|self)::", "", prefix + path.replace(" ", ""))
        return {alias.strip() or path.rsplit("::", 1)[-1]: path}
    names: dict[str, str] = {}
    for part in _parts(rest[: rest.rfind("}")]):
        names |= _leaves(part, prefix + head.replace(" ", ""))
    return names


def _parts(group: str) -> Iterator[str]:
    """Yield the parts of a `{…}` group, a nested group whole."""
    depth, start = 0, 0
    for i, c in enumerate(group + ","):
        depth += {"{": 1, "}": -1}.get(c, 0)
        if c == "," and depth == 0:
            if part := group[start:i].strip():
                yield part
            start = i + 1


def _braced(code: str, start: int) -> str:
    """Return the text from `start` up to the brace that closes it."""
    depth = 1
    for i in range(start, len(code)):
        depth += {"{": 1, "}": -1}.get(code[i], 0)
        if depth == 0:
            return code[start:i]
    return code[start:]


PROFILE: Final = Profile(
    name="rust-style",
    prefix="RS",
    languages=("rust",),
    marked_languages=("toml",),
    tools=("rustc", "clippy", "rustdoc"),
    language="Rust",
    verified_as="compiles as written against Rust {toolchain}, edition 2024",
    strict_scope="library and high-reliability",
    toolchain=CRATE,
    edition=Version.parse(EDITION),
    fires=keyed(
        {
            # A whole crate on the surface, and a module of the crate.
            "RS-API-04": ("pub use grep_regex as regex;", "pub mod config;"),
            "RS-API-05": ("pub use crate::matcher::*;",),
            # A free function, static and constant on the surface, an
            # `extern "C"` function no symbol attribute exports, and a
            # function or constant re-exported alone and in the group
            # rustfmt merges imports into.
            "RS-API-11": (
                "pub fn parse_config(text: &str) -> Result<Config, Error> {",
                "pub static REQUESTS: AtomicU64 = AtomicU64::new(0);",
                "pub const DEFAULT_PORT: u16 = 8080;",
                'pub extern "C" fn checksum(data: *const u8, len: usize) -> u32 {',
                "pub use config::parse_config;",
                "pub use config::DEFAULT_PORT;",
                "pub use config::{Config, parse_config};",
            ),
            # A builder's `set_` setter, and a by-value one not spelled
            # `with_*`.
            "RS-API-42": (
                "pub fn set_limit(&mut self, limit: usize) -> &mut Self {",
                "pub fn depth(self, depth: usize) -> Self { Self { depth, ..self } }",
            ),
            "RS-BUILD-13": ('serde = { version = "1", optional = true }',),
            "RS-BUILD-20": ('serde = "=1.0.200"',),
            "RS-BUILD-22": ("#![deny(missing_docs)]",),
            "RS-BUILD-23": ('pedantic = "allow"',),
            "RS-BUILD-25": (
                'RUSTFLAGS="-Dwarnings" cargo build',
                'RUSTDOCFLAGS="-D warnings" cargo doc',
            ),
            "RS-BUILD-46": (
                "- uses: actions/checkout@v7",
                "- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            ),
            "RS-CONC-24": (
                "let guard = state.lock().unwrap();",
                "if let Ok(mut guard) = cache.lock() {",
            ),
            "RS-CONC-27": (
                "static mut COUNTER: u32 = 0;",
                "static CACHE: Mutex<Option<Config>> = Mutex::new(None);",
            ),
            "RS-DATA-07": ("pub fn items(&self) -> &Vec<Item> {",),
            "RS-DOC-19": ("    // let unused = compute_total(&items);",),
            "RS-DOC-25": ("    // TODO: handle the empty case",),
            "RS-DOC-27": ("/// See [the guide](https://docs.rs/serde/latest/serde/).",),
            "RS-ERR-08": ("let n = s.parse::<u32>().map_err(|_| Error::Parse)?;",),
            "RS-ERR-26": ('panic = "abort"',),
            "RS-ERR-34": ("    type Err = Infallible;", "pub enum Never {}"),
            "RS-FUNC-08": (
                'let name = line.strip_prefix("> ").unwrap_or(line);',
                'path.strip_suffix(".tmp").unwrap_or(path)',
            ),
            "RS-FUNC-24": ("    pub const fn attempts() -> u32 {",),
            # A dependency the standard library replaced, one per
            # pattern.
            "RS-MIG-03": ('lazy_static = "1.5"', 'fd-lock = "4"'),
            "RS-MIG-04": (
                "counter.fetch_update(Ordering::SeqCst, Ordering::SeqCst, step)",
                "let zeros = std::vec::from_elem(0_u8, len);",
                "let ceiling = std::i32::MAX;",
            ),
            # A platform test as an attribute, as a `cfg!` and nested,
            # and the `cfg_select!` that holds one arm per platform.
            "RS-MOD-07": (
                "#[cfg(unix)]",
                'if cfg!(target_os = "macos") {',
                '#[cfg(all(feature = "simd", not(windows)))]',
                "cfg_select! {",
            ),
            # A grab-bag module, declared inline and from a file.
            "RS-NAME-04": ("pub mod utils;", "mod helpers {"),
            "RS-NAME-06": ("use-simd = []",),
            "RS-NAME-15": ("pub fn get_name(&self) -> &str {",),
            "RS-NAME-20": ("pub fn new_with_capacity(capacity: usize) -> Self {",),
            "RS-NAME-28": ("pub trait ParserTrait {",),
            "RS-NAME-32": ("fn first<'life>(items: &'life [u8]) -> &'life u8 {",),
            "RS-NAME-34": (
                (
                    'let message = format!("the connection to {host} was closed by '
                    'the peer before the handshake finished");'
                ),
            ),
            "RS-OUT-02": ('    print!("{name}: ");',),
            "RS-OUT-03": ("        std::process::exit(2);",),
            "RS-OUT-07": ("    env_logger::init();",),
            "RS-OWN-29": ("let shared: Arc<String> = Arc::new(name);",),
            "RS-OWN-35": ('scopeguard = "1.2"', 'defer = { version = "0.2" }'),
            "RS-PERF-19": ("reader.read(&mut [0u8; 1])?;",),
            "RS-TEST-18": ('let path = Path::new("/tmp/out.txt");',),
            "RS-TRAIT-25": (
                "default fn describe(&self) -> String {",
                "#![feature(specialization)]",
            ),
        }
    ),
    unproven=rules(
        "RS-API-18",
        "RS-OWN-33",
    ),
    not_decisive=keyed(
        {
            "RS-API-42": NotDecisive(
                "fn set_",
                "the spans find every `set_` method and every by-value one that "
                "changes a field, `with_*` too; whether the type is a builder, or the "
                "name is `with_*`, decides",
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
            # RS-API-11: "each hit outside `__private` and without a
            # `#[proc_macro*]` or `#[unsafe(no_mangle)]` attribute"
            "RS-API-11": Unless(near=(BY_SYMBOL,)),
            # RS-API-18: "Every hit that is not on a `#[repr(C)]` type
            # is a defect"
            "RS-API-18": Unless(near=(REPR_C,)),
            # RS-FUNC-24: "each hit that returns anything but `Self`"
            "RS-FUNC-24": Unless(near=(Near(r"->\s*Self\s*(\{|where\b|$)"),)),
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
    evals=Evals(
        review=listed("RS-OUT-02", "RS-OUT-03"),
        migrate=("#[no_mangle]", "gen"),
    ),
    conventions=CONVENTIONS,
    structural=(unused_defaults, public_modules, public_crates),
)
