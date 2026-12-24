# API: The Public Surface, Signatures, Invariants, and Evolution

Scope: everything a downstream crate can see and therefore everything you must keep working. The
shape of the public namespace and how visibility escalates, what parameters and returns should be,
when fields are private, the attribute contracts (`#[must_use]`, `#[non_exhaustive]`,
`#[track_caller]`), which std traits to implement and why, constructor and builder shape, and which
changes are breaking. Naming of these items is in the naming chapter; error *type* design is in the
errors chapter; trait design proper is in the traits chapter; how to make illegal states
unrepresentable is in the data chapter.

The organizing fact: within a major version you are not allowed to change any of this. Design as if
you never will be.

An item is *published* when code you do not control can name it — section 1's library, at the
granularity of one item. A rule here that says "published" applies to exactly those items, at every
tier, and to no others.

Two sources are merged here: the **Rust API Guidelines** (C-CASE, C-CONV, C-COMMON-TRAITS,
C-COLLECT, C-SERDE, C-GENERIC, C-CUSTOM-TYPE, C-STRUCT-PRIVATE, C-STABLE, C-MUST-USE and friends)
and the **empirical shape of `regex`, `ignore`, `grep-searcher`, and `std`**.

## Contents

- **Shape of the public surface**
  - RS-API-01 [M] Keep everything private until proven public
  - RS-API-02 [M] Widen an item only as far as the edge it crosses
  - RS-API-03 [M] Never make an item `pub` to satisfy a test
  - RS-API-04 [M] Keep every module private and re-export each public item once, from the root
  - RS-API-05 [M] Never glob re-export onto the surface
  - RS-API-06 [M] Namespace `#[doc(hidden)] pub` macro support items
  - RS-API-07 [M] Split an enum whose variants are partly internal into two types
  - RS-API-08 [S] Provide one obvious way to do each thing
  - RS-API-09 [M] Do not expose a dependency's types without adopting its semver
  - RS-API-10 [M] Do not leak a std implementation detail you may want to change
  - RS-API-11 [M] Export only types and traits; publish every function and constant as an associated item

- **Parameters and return types**
  - RS-API-12 [M] Be generic in what you accept, concrete in what you return
  - RS-API-13 [S] Take `impl Into<String>` when you store, `&str` when you read
  - RS-API-14 [S] Justify every out-parameter with buffer reuse
  - RS-API-15 [M] Never leave two adjacent parameters of one type that a caller could transpose
  - RS-API-16 [M] Separate computing from doing, and push the doing to the edges

- **Encapsulation and invariants**
  - RS-API-17 [M] Find the invariant before choosing the methods
  - RS-API-18 [M] Keep every field of a published struct private, including the ones with no invariant
  - RS-API-19 [M] Give the caller the question it is asking, not the field it would have read
  - RS-API-20 [M] Make every construction path a named one

- **Type safety**
  - RS-API-21 [M] Replace a `bool` parameter: split the function, or name the flag
  - RS-API-22 [S] Prefer an enum to an `Option` whose `None` has meaning
  - RS-API-23 [M] Do not build stringly-typed APIs
  - RS-API-24 [S] Use `NonZero*` where zero is invalid

- **Attributes and contracts**
  - RS-API-25 [M] Derive every common trait the type's meaning allows
  - RS-API-26 [M] Never derive a trait whose semantics are wrong for the type
  - RS-API-27 [M] Document what a derived `Ord` orders by, or do not derive it
  - RS-API-28 [S] Choose the `#[default]` variant deliberately
  - RS-API-29 [S] Do not implement `Default` where there is no meaningful default
  - RS-API-30 [S] Put `#[must_use]` on pure functions and pending obligations
  - RS-API-31 [S] Give `#[must_use]` a message when the reason is not obvious
  - RS-API-32 [S] Use `#[track_caller]` on functions that panic on caller error

- **Standard trait implementations**
  - RS-API-33 [S] Implement `FromStr` for any type with a canonical textual form
  - RS-API-34 [M] Implement `From` for infallible and `TryFrom` for fallible conversions
  - RS-API-35 [S] Implement `FromIterator`, `Extend`, and `IntoIterator` on collections
  - RS-API-36 [S] Implement `AsRef` and `Borrow` only when the type genuinely is the target
  - RS-API-37 [M] Do not abuse `Deref` for inheritance
  - RS-API-38 [S] Gate `serde` behind an off-by-default feature

- **Constructors, builders, conversions**
  - RS-API-39 [S] Let `new()` take only what the type cannot exist without
  - RS-API-40 [S] Reach for a builder past three optional parameters
  - RS-API-41 [S] Prefer the `&mut self -> &mut Self` builder shape
  - RS-API-42 [S] Name builder setters after the property, without `set_`
  - RS-API-43 [M] Validate in `build()`, not in the setters
  - RS-API-44 [M!] Convert through `From`, `TryFrom` and `FromStr`, not an inherent `from_*`
  - RS-API-45 [M] Mark an unchecked constructor `unsafe`, and name it `*_unchecked`

- **Future-proofing and evolution**
  - RS-API-46 [M] Decide `#[non_exhaustive]` for every published enum and struct
  - RS-API-47 [M] Classify every change as breaking or not before tagging a release
  - RS-API-48 [M] Deprecate before removing, and say what to use instead
  - RS-API-49 [S] Prefer additive evolution; batch the breaking changes

- **Symmetry of the public surface**
  - RS-API-50 [M] Give every operation its inverse, or document why there is none
  - RS-API-51 [M] Keep argument order identical across sibling functions
  - RS-API-52 [M] Give sibling error variants a uniform shape
  - RS-API-53 [M] Choose `Option` or `Result` uniformly for the same kind of absence
  - RS-API-54 [S] Give comparable sibling methods the same receiver

- Decided by tools

---

## Shape of the public surface

### RS-API-01 [M] Keep everything private until proven public

Start with the smallest surface that lets the intended use cases work.

**Why:** `pub` is a promise of support that you cannot withdraw within a major version; a
crate-private item promises nothing outside the crate and can be promoted the day someone needs it.
Growing a surface is a minor version, shrinking it a major one — so the asymmetry says start small.

**Check:** for each `pub` item, name the external use case. `cargo public-api` will list the full
surface if you are not sure what is reachable; anything on that list you cannot justify is a
liability you have not noticed yet.

```rust
// verified
// The public surface is one type and two methods; everything else stays private.
/// A search for one literal needle.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Searcher {
    needle: String,
}

impl Searcher {
    /// Returns a search for `needle`.
    #[must_use]
    pub fn new(needle: impl Into<String>) -> Self {
        Self {
            needle: needle.into(),
        }
    }

    /// Returns whether `haystack` contains the needle.
    #[must_use]
    pub fn matches(&self, haystack: &str) -> bool {
        haystack.contains(&self.needle)
    }
}
```

### RS-API-02 [M] Widen an item only as far as the edge it crosses

Visibility escalates one step at a time: private, `pub(super)`, `pub(crate)`, `pub` (RS-API-01). An
item a module shares with its parent, and through it with its siblings, is `pub(super)`. An item
named outside its parent's subtree, by modules whose nearest common ancestor is higher up, is
`pub(crate)`, since `pub(super)` cannot reach that far. The two spellings coincide for a module
directly under the crate root, where `super` *is* the root. `pub` is left to the items the root
re-exports (RS-API-04), and to a sealed trait's supertrait, which a public bound needs at `pub`
(RS-TRAIT-22), so it says "on the surface" and nothing else. clippy's `redundant_pub_crate` asks for
plain `pub` on a `pub(crate)` item of a private module, and on a `pub(super)` one directly under the
root, the reverse of what `unreachable_pub` asks, so the shipped table allows it by name.

**Why:** `pub(crate)` on a parent-child edge says any module may depend on the item, which is almost
never what the code means. Kept to the edges `pub(super)` cannot express, a `pub(crate)` in a diff
says this item is crate infrastructure, a claim worth reading rather than a default.

**Check:** for each `pub(crate)` item, list the modules that name it. If they all sit under one
parent, it is a `pub(super)`; it is `pub(crate)` only with two consumers that share no parent below
the crate root.

```rust
// verified
// `parse` reaches `syntax` and stops: `pub(crate)` here would offer it to the whole crate.
mod syntax {
    mod lexer {
        pub(super) fn parse(input: &str) -> usize {
            input.split_whitespace().count()
        }
    }

    pub(super) fn token_count(input: &str) -> usize {
        lexer::parse(input)
    }
}
```

```rust
// verified
// The consumers live under `front` and `back`, so `pub(super)` on `Interner` would reach neither.
mod symbol {
    pub(crate) mod intern {
        #[derive(Debug, Default)]
        pub(crate) struct Interner {
            names: Vec<String>,
        }

        impl Interner {
            pub(crate) fn intern(&mut self, name: &str) -> usize {
                self.names.push(name.to_owned());
                self.names.len() - 1
            }
        }
    }
}

mod front {
    mod render {
        use crate::symbol::intern::Interner;

        pub(super) fn label(interner: &mut Interner, name: &str) -> usize {
            interner.intern(name)
        }
    }
}

mod back {
    mod store {
        use crate::symbol::intern::Interner;

        pub(super) fn key(interner: &mut Interner, name: &str) -> usize {
            interner.intern(name)
        }
    }
}
```

### RS-API-03 [M] Never make an item `pub` to satisfy a test

**Why:** tests inside the crate can see private items already, so a test that cannot is an
integration test testing the wrong layer. Widening the API for a test makes the test's needs
permanent public contract.

**Check:** is a `pub` item's comment about tests, or a `pub(crate)` item used only from
`#[cfg(test)]`? Each was widened for a test.

```rust
// verified
/// The offsets at which the lines of a text start.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Index {
    starts: Vec<usize>,
}

impl Index {
    /// Returns the index of the lines of `text`.
    #[must_use]
    pub fn new(text: &str) -> Self {
        Self {
            starts: line_starts(text),
        }
    }

    /// Returns how many lines the text has.
    #[must_use]
    pub fn len(&self) -> usize {
        self.starts.len()
    }

    /// Returns whether the text has no lines.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.starts.is_empty()
    }
}

// Private, and tested all the same: the test module is a child, so it sees it without a `pub`.
fn line_starts(text: &str) -> Vec<usize> {
    let after_each_newline = text.match_indices('\n').map(|(at, _)| at + 1);
    std::iter::once(0).chain(after_each_newline).collect()
}

#[cfg(test)]
mod tests {
    use super::line_starts;

    #[test]
    fn a_line_starts_after_each_newline() {
        assert_eq!(line_starts("a\nbc\n"), [0, 2, 5]);
    }
}
```

### RS-API-04 [M] Keep every module private and re-export each public item once, from the root

`lib.rs` declares each module with a bare `mod` and publishes each item with `pub use`, naming it
once, so `grep::Searcher` is the only name a caller has for it. Below the root a module is
`pub(super)` or `pub(crate)` where it must be reached (RS-API-02), never `pub`. There is no prelude:
the flat root is already the list a prelude would repeat. A whole crate re-exported,
`pub use grep_regex as regex;` or `pub extern crate`, is a public module too. `lib.rs` may hold two
kinds of public module and no other: `#[doc(hidden)] pub mod __private` for macro support
(RS-API-06), and a module of nothing but `pub use` lines for items that would otherwise clash at the
root, two types or traits of one name, as `mpsc::Sender` and `broadcast::Sender` are. A derive macro
and its trait live in different namespaces and do not clash.

**Why:** a path is API, so a second path is a second promise, and readers meet two names for one
thing. With every module private, a file moves without breaking anyone, `unreachable_pub` reports a
`pub` the root forgot, and `missing_docs` asks for docs on exactly what the root names.

**Check:** `rg -n '^\s*pub mod [a-z]' src/` passes over `__private` — each hit is the finding unless
it opens, in `lib.rs`, a module of `pub use` lines whose every name clashes with another the root
publishes; `rg -n 'pub (use \w+( as \w+)?;|extern crate)' src/lib.rs` — each hit publishes a whole
crate as a module, the finding; and `rg -n 'pub use' -g '*.rs' src/ | rg -v '^src/lib\.rs'` — each
surviving hit must pass a private module's own items up toward the root, never name a second path.

```rust
// verified — GOOD
mod pattern {
    /// A compiled pattern.
    #[derive(Debug, Clone, PartialEq, Eq, Hash)]
    pub struct Pattern {
        literal: String,
    }

    impl Pattern {
        /// Returns the pattern that matches `literal`.
        #[must_use]
        pub fn new(literal: impl Into<String>) -> Self {
            Self {
                literal: literal.into(),
            }
        }
    }
}

mod channel {
    pub(super) mod mpsc {
        /// The sending half of a channel with one receiver.
        #[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
        pub struct Sender {
            id: u32,
        }
    }

    pub(super) mod broadcast {
        /// The sending half of a channel that every receiver hears.
        #[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
        pub struct Sender {
            id: u32,
        }
    }
}

pub use pattern::Pattern;

/// Channels with one receiver.
pub mod mpsc {
    pub use crate::channel::mpsc::Sender;
}

/// Channels that every receiver hears.
pub mod broadcast {
    pub use crate::channel::broadcast::Sender;
}
```

### RS-API-05 [M] Never glob re-export onto the surface

`pub use inner::*;`, in `lib.rs` or in a module of `pub use` lines that RS-API-04 allows. Name each
re-export instead.

**Why:** it makes the public surface implicit, so adding an internal item can accidentally publish
it — a semver commitment made by a typo. It also makes `cargo public-api` diffs unreadable.

**Check:** `rg -n 'pub use .*::\*' -g '*.rs'` finds a glob re-export; each hit in `lib.rs` is the
finding.

```rust
// verified
// The facade re-exports the surface; the internal split stays private.
mod matcher {
    #[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
    pub struct Matcher;
}

mod printer {
    #[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
    pub struct Printer;
}

pub use matcher::Matcher;
pub use printer::Printer;
```

### RS-API-06 [M] Namespace `#[doc(hidden)] pub` macro support items

`#[doc(hidden)] pub mod __private` in `lib.rs`, which an expansion reaches as `$crate::__private`.

**Why:** they are public for semver purposes even though rustdoc hides them, so a user *can* depend
on them and their removal *is* breaking. The namespace is what signals "not for you" and keeps them
out of autocomplete's way.

**Check:** is each `#[doc(hidden)]` `pub` item under `__private`?

### RS-API-07 [M] Split an enum whose variants are partly internal into two types

**Why:** you cannot make one variant private. If some variants are internal, that is two types — a
public one and a private one — not one enum with a convention. People discover this late, after the
enum is public.

**Check:** does any public enum have a variant documented as "internal, do not match"? That is a
design error, not a documentation problem.

### RS-API-08 [S] Provide one obvious way to do each thing

**Why:** two constructors that differ only in argument order, or a builder plus an equivalent
seven-argument `new`, force the caller to make a meaningless choice and double the surface you must
keep working. Every duplicate path is also a place the two can drift apart in behavior.

**Check:** for each pair of functions with overlapping purpose, could one be deleted without loss?
If the answer is "one is more convenient", make it the only one.

### RS-API-09 [M] Do not expose a dependency's types without adopting its semver

A dependency's type in a public signature makes its major version yours. An error variant carrying
`regex::Error` is the commonest case, because `#[from]` makes it one line. Wrap the type, or
re-export it explicitly and document the coupling so users can plan.

**Why:** if `regex::Regex` appears in your signature, a `regex` 2.0 is a breaking change for you
too, and a user already on the other major holds a `Regex` your signature does not accept.

**Check:** list the types in your public signatures and every `#[from]` in your error types. Which
come from dependencies? For each, is the coupling deliberate and documented, or should the value be
converted to your own representation?

### RS-API-10 [M] Do not leak a std implementation detail you may want to change

Returning `std::collections::hash_map::Keys<'_, K, V>` pins you to `HashMap` forever.

**Why:** the concrete iterator type names the container. Switching to `BTreeMap`, `IndexMap`, or a
sorted `Vec` then becomes a breaking change for a decision the caller never cared about.
`impl Iterator<Item = &K>` costs nothing and hides it.

**Check:** does a public signature — a return type, or an `IntoIterator` impl's `IntoIter` — name a
`std::collections::…` or `std::slice::…` iterator type? Each pins the container; return
`impl Iterator`, or a newtype where a trait needs a name.

```rust
// verified
// A returned iterator borrows, so nothing is allocated for the caller.
/// The keys of an index, in insertion order.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Index {
    keys: Vec<String>,
}

impl Index {
    /// Returns the keys, borrowed from the index.
    pub fn keys(&self) -> impl Iterator<Item = &str> {
        self.keys.iter().map(String::as_str)
    }
}
```

### RS-API-11 [M] Export only types and traits; publish every function and constant as an associated item

Besides macros and the two modules RS-API-04 allows, the root re-exports types and traits and
nothing else. A published function is a method or associated function of the type it concerns; when
it takes several, it goes on the one a sentence about the call starts with: `haystack.find(needle)`,
not `needle.find_in(haystack)`. A published constant is an associated `const` of the type it
describes, as `u32::MAX` is. A function or constant that no type you own concerns is a method of a
sealed `…Ext` trait where it reads as one of a single foreign value (RS-TRAIT-04); the rest go on a
type with no values, `pub struct Hamming(!);`, named for its domain so that the call reads
`Hamming::distance(a, b)`. That type derives `Debug`, which `missing_debug_implementations` demands,
and nothing else, since it has no value to copy or compare. A `static` has no associated form, so a
published one is a private `static` that an associated `const` borrows,
`pub const REQUESTS: &AtomicU64 = &REQUESTS;`, or that an associated function returns where reaching
it takes work, as a `LazyLock`'s does. Macros stay free: a `#[macro_export]` macro lands at the
root, and a proc-macro crate may export nothing but its `#[proc_macro*]` functions. So do
`#[unsafe(no_mangle)] extern "C"` functions, found by symbol rather than path, the foreign functions
and C-macro constants a `-sys` crate declares (RS-UNSAFE-29), and the items under `__private`
(RS-API-06). A private helper stays a free function: the rule governs the surface.

**Why:** a type is where a reader looks, after `Type::` and on its rustdoc page, so a function
beside it is hidden from whoever holds the value, and loose functions drift apart in naming and
argument order (RS-API-51). std deprecated `std::u32::MAX` for `u32::MAX` on this ground (RFC 2700).

**Check:** `rg -n '^pub ((const |async |unsafe |extern "C" )*fn|static|const [A-Z])' src/` — each
hit outside `__private` and without a `#[proc_macro*]` or `#[unsafe(no_mangle)]` attribute is a free
function, static or constant on the surface: the finding.
`rg -n -U '^pub use [^;]*(::|[{,]\s*)([a-z_]\w*|[A-Z]+_\w+)(\s+as\s+\w+)?\s*[,};]' src/lib.rs` —
each hit, alone or in a group, publishes something other than a type or trait: a function, a module,
or a constant. For each associated function of a type with no values, does a parameter or the return
have a type you own? Then it belongs to that type.

```rust
// verified — GOOD
/// A line of text, cut to the width a terminal shows.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Line {
    text: String,
}

impl Line {
    /// How many characters a line keeps.
    pub const WIDTH: usize = 80;

    #[must_use]
    pub fn new(text: &str) -> Self {
        Self {
            text: text.chars().take(Self::WIDTH).collect(),
        }
    }

    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.text
    }
}

/// Hamming distances between strings, which no type of this crate owns.
#[derive(Debug)]
pub struct Hamming(!);

impl Hamming {
    // Neither string reads as the receiver, and the distance is symmetric, so the two `&str`s
    // cannot be transposed into a wrong answer (RS-API-15).
    /// The number of places where `left` and `right` differ, or `None` when their lengths do.
    #[must_use]
    pub fn distance(left: &str, right: &str) -> Option<usize> {
        (left.chars().count() == right.chars().count()).then(|| {
            left.chars()
                .zip(right.chars())
                .filter(|(a, b)| a != b)
                .count()
        })
    }
}
```

## Parameters and return types

### RS-API-12 [M] Be generic in what you accept, concrete in what you return

Accept `impl AsRef<Path>`, `impl IntoIterator<Item = T>`, `impl Into<String>` where callers hold
several types (RS-TYPE-04 makes one type concrete); return a named type or `impl Trait`. A range
parameter is `impl RangeBounds<usize>`, which takes every range syntax; a range a type stores is
`core::range::Range`, which is `Copy`.

**Why:** genericity on the input side removes conversions from every call site; genericity on the
output side pushes inference work onto the caller and often forces a turbofish. The asymmetry is
deliberate — you know what you produce, they know what they have.

**Check:** does any public function return a bare type parameter `T` that appears nowhere in its
parameters? That is the caller choosing your return type, which they cannot do usefully.

```rust
// verified
/// Choosing among the completions offered for a prefix.
#[derive(Debug)]
pub struct Completion(!);

impl Completion {
    // Accept the widest useful input, return the most specific useful output.
    /// Returns the shortest of `candidates`, or `None` when there are none.
    #[must_use]
    pub fn shortest<'a>(candidates: impl IntoIterator<Item = &'a str>) -> Option<&'a str> {
        candidates.into_iter().min_by_key(|item| item.len())
    }
}
```

### RS-API-13 [S] Take `impl Into<String>` when you store, `&str` when you read

**Why:** `Into<String>` lets a caller holding a `String` move it in and one holding a literal
convert once, where `&str` plus an internal clone makes the owned caller allocate again. A function
that only reads needs no ownership, so `&str` serves both callers with no allocation.

**Check:** is any `String` parameter only borrowed, or any `&str` parameter `to_owned()` to be
stored? Either wants the other signature.

```rust
// verified
/// The names a run has seen.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Seen {
    names: Vec<String>,
}

impl Seen {
    // Stored, so `impl Into<String>`: a caller's `String` moves in, and a literal converts once.
    /// Records `name` as seen.
    pub fn record(&mut self, name: impl Into<String>) {
        self.names.push(name.into());
    }

    // Only read, so `&str`: no caller allocates to ask.
    /// Returns whether `name` has been seen.
    #[must_use]
    pub fn contains(&self, name: &str) -> bool {
        self.names.iter().any(|seen| seen == name)
    }
}
```

### RS-API-14 [S] Justify every out-parameter with buffer reuse

`&mut Vec<T>` to be filled is justified when reuse is the point, as in `Read::read_to_end`.

**Why:** out-parameters break composition — the result cannot be fed into an adapter, and the
function cannot be used in an expression. Reuse across a loop is a real reason (RS-PERF-08); "it was
easier to write" is not.

**Check:** is the buffer reused across calls by the intended caller? Say so in the docs and name the
parameter `buf` or `out`.

### RS-API-15 [M] Never leave two adjacent parameters of one type that a caller could transpose

`fn copy(src: u32, dst: u32)` compiles with its arguments the wrong way round. Give each parameter a
type of its own (RS-DATA-02), or build one value whose fields the caller sets by name through
setters (RS-API-40). Two kinds of pair are exempt: a symmetric operation, where a swap changes
nothing, as in `Hamming::distance(left, right)`; and an order the domain's own notation fixes, as
`major.minor` fixes `Version::new(major, minor)` and std's `Ipv4Addr::new(a, b, c, d)`.

**Why:** Rust has no named arguments, so the call cannot say which value is which. A transposed pair
of one type produces a plausible wrong answer that tests rarely catch.

**Check:** read every public signature for two consecutive parameters of one type, a pair of `&str`s
or of `usize`s included. Each pair that is neither symmetric nor in its domain's written order wants
two types or one built value.

```rust
// verified
/// Where the bytes come from, as an offset.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Source(u32);

/// Where the bytes go, as an offset.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Destination(u32);

impl Source {
    /// Returns the source at `offset`.
    #[must_use]
    pub fn new(offset: u32) -> Self {
        Self(offset)
    }

    // `destination.distance_to(source)` does not compile, so the order cannot be lost.
    /// How far `destination` lies past the source, or `None` when it lies before it.
    #[must_use]
    pub fn distance_to(self, destination: Destination) -> Option<u32> {
        destination.0.checked_sub(self.0)
    }
}

impl Destination {
    #[must_use]
    pub fn new(offset: u32) -> Self {
        Self(offset)
    }
}
```

### RS-API-16 [M] Separate computing from doing, and push the doing to the edges

Parse and read at the entry, compute over plain data in the middle, write and log at the exit. A
function that derives a value returns it, and its caller connects it to the sink.

**Why:** a function that both computes and writes cannot be tested without a sink, reused with
another, or parallelized. A middle layer with no I/O, clock, or environment tests in milliseconds,
which is what makes a `run` that returns `Result` testable (RS-MOD-11).

**Check:** does the function both compute and print, log, write, or send? Split it. How deep in the
call stack is the deepest I/O call? Everything below the entry layer should be pure.

## Encapsulation and invariants

### RS-API-17 [M] Find the invariant before choosing the methods

Any constraint the type maintains — a sorted `Vec`, a cached length that must match, a value
confined to a range, an index into a sibling field — is a contract the type owes, and it decides
which methods may exist.

**Why:** a published type's fields are private either way (RS-API-18), so privacy decides nothing;
the invariant decides what may exist. Unnamed, the next `&mut` method breaks it; named, it tells you
construction is fallible, the field has no setter, and which accessor would leak it (RS-DATA-07).

**Check:** for each type, state its invariant in one sentence. If you can state one and no method
mentions it, the type has a contract nobody is enforcing.

```rust
// verified
// The newtype carries the invariant, so callers never re-check it.
/// A whole percentage, from 0 to 100; percentages order by value.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Percent(u8);

/// The value is above 100, so it is not a percentage.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, thiserror::Error)]
#[error("{0} is above 100")]
pub struct PercentError(u8);

impl Percent {
    /// Returns the percentage as a number from 0 to 100.
    #[must_use]
    pub fn get(self) -> u8 {
        self.0
    }
}

impl TryFrom<u8> for Percent {
    type Error = PercentError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        if value <= 100 {
            Ok(Self(value))
        } else {
            Err(PercentError(value))
        }
    }
}
```

### RS-API-18 [M] Keep every field of a published struct private, including the ones with no invariant

A published type has no "pure data bag" exemption. A struct whose fields are independent today is
still a struct whose representation you have published. The single exception is a type whose layout
is already the contract — `#[repr(C)]` or `extern` types crossing an ABI boundary (RS-UNSAFE-14). A
constructor or builder replaces the struct literal, and a method replaces field access. A tuple
struct is no exception: `struct Port(u16)` with an accessor, never `struct Port(pub u16)`, whose
`.0` is a public field that also names nothing.

An unpublished struct — private or `pub(crate)`, or in a binary or an internal workspace crate — may
be plain data with public fields, built with a struct literal; a field there that carries an
invariant is a path to an invalid instance, and RS-DATA-06 closes it.

**Why:** a public field commits to a *representation*: `pub threads: usize` cannot later become
`NonZeroUsize` or a computed value without a major version, and invariants usually arrive later.
What public fields buy, methods give back; the representation they spend is gone for good.

**Check:** `rg -n 'pub [a-z_]*:' -g '*.rs' src/` over struct bodies, and
`rg -n 'struct [A-Za-z_]*\(pub ' -g '*.rs' src/` for tuple structs. Every hit that is not on a
`#[repr(C)]` type is a defect in a published type, whatever invariant it does or does not carry
today; elsewhere, a hit is a defect when the field carries an invariant.

```rust
// verified
use std::num::NonZeroUsize;

// Private fields even here: nothing about this pair is an invariant today.
/// How a run is configured.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Config {
    threads: NonZeroUsize,
    color: bool,
}

impl Config {
    /// Returns a configuration of `threads` workers, with colored output.
    #[must_use]
    pub fn new(threads: NonZeroUsize) -> Self {
        Self {
            threads,
            color: true,
        }
    }

    #[must_use]
    pub fn thread_count(&self) -> NonZeroUsize {
        self.threads
    }
}
```

### RS-API-19 [M] Give the caller the question it is asking, not the field it would have read

A method names the decision — `thread_count()`, `is_saturated()`, `remaining()` — rather than
mirroring storage one accessor per field.

**Why:** a row of `fn x(&self) -> T { self.x }` pins the representation as a public field would and
hands the caller arithmetic that belongs to the type. A named question can be answered differently
later, and its logic lives once, beside the data (RS-DATA-07).

**Check:** for each accessor, find the expression the caller writes around it. If callers all wrap
it in the same arithmetic or comparison, that expression is the method you owe them.

```rust
// verified
// The methods name the questions; no accessor mirrors storage.
/// An amount that may be spent, and how much of it has been.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Budget {
    spent: u64,
    limit: u64,
}

impl Budget {
    /// Returns a budget of `limit`, none of it spent.
    #[must_use]
    pub fn new(limit: u64) -> Self {
        Self { spent: 0, limit }
    }

    /// Returns how much may still be spent.
    #[must_use]
    pub fn remaining(&self) -> u64 {
        self.limit.saturating_sub(self.spent)
    }

    /// Returns whether nothing may be spent any more.
    #[must_use]
    pub fn is_exhausted(&self) -> bool {
        self.spent >= self.limit
    }
}
```

### RS-API-20 [M] Make every construction path a named one

A struct literal is not available once fields are private, so the type states how it is built:
`new`, a named alternative constructor (RS-NAME-20), a builder, or a `TryFrom`.

**Why:** a named entry point is where validation lives (RS-FUNC-35), where defaults are decided, and
where a later invariant is enforced without touching a call site. Every instance traces back to a
function you can grep, named for its starting state.

**Check:** can the type be built without calling one of its own functions? Inside the defining
module a literal is still legal — is one being used where a constructor should be?

```rust
// verified
use std::time::Duration;

// Each starting state has a name; no literal can build one.
/// How often, and how far apart, a failed request is tried again.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Retry {
    attempts: u32,
    backoff: Duration,
}

impl Retry {
    /// The first wait of an exponential policy, which doubles after each attempt.
    const FIRST_BACKOFF: Duration = Duration::from_millis(100);

    /// Returns a policy of one attempt and no retry.
    #[must_use]
    pub fn immediate() -> Self {
        Self {
            attempts: 1,
            backoff: Duration::ZERO,
        }
    }

    /// Returns a policy of `attempts` tries whose waits double from 100 ms.
    #[must_use]
    pub fn exponential(attempts: u32) -> Self {
        Self {
            attempts,
            backoff: Self::FIRST_BACKOFF,
        }
    }
}
```

## Type safety

### RS-API-21 [M] Replace a `bool` parameter: split the function, or name the flag

A flag that selects behavior means the function has become two sharing a body: split it, and let the
shared part be a private helper. A flag that is data is a two-variant enum. Three or more flags read
together are a builder (RS-API-40) or a policy closure, `impl Fn(&Entry) -> bool`.

**Why:** `search(path, true, false)` is unreadable at the call site and cannot be checked by anyone
reviewing the diff. A mode flag also makes the return type and error set the union of both modes, so
every caller handles cases its mode cannot produce.

**Check:** does a public signature take a `: bool`? If the body branches on it at the top level,
with little shared, it is two functions; otherwise it is a two-variant enum, or, with three or more
flags, a builder or a policy closure.

```rust
// verified
use std::io;

// Two-variant enums at the call site read as `Flush::Yes`, not a bare `true`.
/// Whether a write is flushed before it returns. Closed: a write is flushed or it is not.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Flush {
    Yes,
    No,
}

/// Whether a write reaches the disk before it returns. Closed: it is synced or it is buffered.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Durability {
    Sync,
    Buffered,
}

/// A destination for bytes.
pub trait Sink {
    /// Writes `data`, flushing and syncing it as asked.
    ///
    /// # Errors
    /// Propagates any write error from the underlying device.
    fn write(&mut self, data: &[u8], flush: Flush, durability: Durability) -> io::Result<()>;
}
```

```rust
// verified
/// The items a report lists.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Listing {
    items: Vec<String>,
}

// Two names instead of one mode flag: each caller gets a precise signature.
impl Listing {
    /// Returns the items, one per line.
    #[must_use]
    pub fn render_plain(&self) -> String {
        self.items.join("\n")
    }

    /// Returns the items, one per line, each after its number from 1.
    #[must_use]
    pub fn render_numbered(&self) -> String {
        self.items
            .iter()
            .enumerate()
            .map(|(index, item)| format!("{}: {item}", index + 1))
            .collect::<Vec<_>>()
            .join("\n")
    }
}
```

### RS-API-22 [S] Prefer an enum to an `Option` whose `None` has meaning

**Why:** `Option<Duration>` for a timeout hides whether `None` means "no timeout" or "use the
default" — and both readings are common, so users guess.
`enum Timeout { None, Default, After(Duration) }` states it and makes the third case possible.

**Check:** for each public `Option<T>`, is `None` genuinely just absence? If it carries a policy,
name it.

### RS-API-23 [M] Do not build stringly-typed APIs

Errors returned as `String`; a config keyed by arbitrary strings; a parameter whose string stands in
for a type. A parameter accepting `"json" | "text" | "csv"` is a finite set, which RS-DATA-01 makes
an enum.

**Why:** every mistake is deferred to runtime, nothing is discoverable from the signature, and no
refactoring tool can rename anything. A string error cannot be matched on, and a string key cannot
be found by the compiler when it is misspelled.

**Check:** for each `&str` or `String` in a public signature or an error type, is the string the
data itself, or a stand-in for a type the crate has not written?

### RS-API-24 [S] Use `NonZero*` where zero is invalid

`NonZeroUsize`, `NonZeroU32`.

**Why:** it removes a runtime check, documents the contract in the signature, and makes
`Option<NonZeroU32>` the same size as `u32` thanks to the niche. The conversion cost is one
`try_from` at the boundary, which you needed anyway.

**Check:** does a function begin by rejecting a zero argument? That parameter is a `NonZero`.

## Attributes and contracts

### RS-API-25 [M] Derive every common trait the type's meaning allows

Each of `Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default` that the type's meaning
allows: `Copy` only on a value that can never come to own a heap allocation or a handle, `Default`
only where a meaningful default exists (RS-API-29), and an order only where one is meaningful
(RS-API-26).

**Why:** C-COMMON-TRAITS. A missing derive is invisible until a user needs it, and the orphan rule
leaves them a newtype or a pull request. Adding a derive later is a minor version; removing `Copy`
is breaking, because every implicit copy becomes a move.

**Check:** for each public type, which of the nine are missing, and does the type's meaning rule
each one out? Could the type ever grow a `String`, a `Vec` or a handle? Then it is not `Copy` today.
A namespace type has no values, so it derives `Debug` alone (RS-API-11).

```rust
// verified
// The whole derive set: the meaning of a version rules none of the nine out.
/// A release's version, `major.minor`; versions order by major, then minor.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub struct Version {
    major: u16,
    minor: u16,
}

impl Version {
    /// Returns version `major.minor`.
    #[must_use]
    pub fn new(major: u16, minor: u16) -> Self {
        Self { major, minor }
    }

    /// Returns whether code built against `other` works with this version.
    #[must_use]
    pub fn is_compatible_with(self, other: Self) -> bool {
        self.major == other.major && self.minor >= other.minor
    }
}
```

### RS-API-26 [M] Never derive a trait whose semantics are wrong for the type

**Why:** deriving `PartialEq` on a struct with a cache field makes two logically equal values
compare unequal — and the bug surfaces in a `HashMap` lookup three modules away. The derive is
convenient precisely because it is thoughtless, which is the hazard.

**Check:** for each derived `PartialEq`/`Hash`/`Ord`, does every field participate in identity? Any
cache, timestamp, or arena handle is a no.

### RS-API-27 [M] Document what a derived `Ord` orders by, or do not derive it

Where the ordering means something, the rustdoc says what; where it is arbitrary, there is no `Ord`.

**Why:** `#[derive(Ord)]` fixes the ordering to the declaration order of the fields, permanently.
Reordering fields for layout or readability then silently changes the sort order of every user's
data.

**Check:** does the type's rustdoc say what the ordering means? If not, either write it or remove
the derive.

### RS-API-28 [S] Choose the `#[default]` variant deliberately

**Why:** `#[derive(Default)]` on an enum requires marking a variant, and the first one you happened
to write is rarely the neutral case. The default is what every `..Default::default()` and every
`Option::unwrap_or_default()` will produce.

**Check:** is the marked variant the one a user would expect from "unset"?

```rust
// verified
// "Unset" reads as automatic, so `Auto` is the default, not the first variant written.
/// When output is colored. Closed: always, never, or as the environment decides.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum ColorChoice {
    /// Color even when the output is not a terminal.
    Always,
    /// Color when the environment and the stream allow it.
    #[default]
    Auto,
    /// Never color.
    Never,
}

/// The flags a command line gave.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct Flags {
    color: Option<ColorChoice>,
}

impl Flags {
    /// Returns the color the command line asked for, or the default where it asked for none.
    #[must_use]
    pub fn color(self) -> ColorChoice {
        self.color.unwrap_or_default()
    }
}
```

### RS-API-29 [S] Do not implement `Default` where there is no meaningful default

**Why:** `Default` on a `Connection` or a `File` yields an unusable value, which then flows through
`unwrap_or_default()` and every containing `#[derive(Default)]` into places nobody intended. A
`Config` with sensible zero values implements it; a resource handle does not.

**Check:** is `Default::default()` a value you would be happy to see used?

```rust
// verified
// `Default` is the identity of `merge`, not an arbitrary configuration.
/// How many files a run matched and how many it skipped.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct Counters {
    matched: u64,
    skipped: u64,
}

impl Counters {
    /// Returns the counts of both runs together.
    #[must_use]
    pub fn merge(self, other: Self) -> Self {
        Self {
            matched: self.matched.saturating_add(other.matched),
            skipped: self.skipped.saturating_add(other.skipped),
        }
    }
}
```

### RS-API-30 [S] Put `#[must_use]` on pure functions and pending obligations

Pure computations whose return value is the point; guards, builders, futures, and iterator adapters.

**Why:** ignoring the result of `path.with_extension("rs")` is a silent no-op — the new path is
dropped and the original is used. The compiler can catch it for the cost of one attribute.

**Check:** clippy `must_use_candidate` flags a pure public function without the attribute. For each
guard, builder, and other function it cannot judge, would discarding the return value ever be
correct? If never, mark it.

```rust
// verified
use std::{fs, io, path::PathBuf};

// A pending obligation: dropped unused, the file is never written.
/// New contents for a file, written when [`commit`](Self::commit) is called.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
#[must_use = "the file is written only by `commit`"]
pub struct Pending {
    path: PathBuf,
    contents: String,
}

impl Pending {
    /// Returns the change of the file at `path` to `contents`, not yet written.
    pub fn new(path: impl Into<PathBuf>, contents: impl Into<String>) -> Self {
        Self {
            path: path.into(),
            contents: contents.into(),
        }
    }

    /// Writes the new contents.
    ///
    /// # Errors
    /// Propagates any error from writing the file.
    pub fn commit(self) -> io::Result<()> {
        fs::write(self.path, self.contents)
    }
}
```

### RS-API-31 [S] Give `#[must_use]` a message when the reason is not obvious

`#[must_use = "iterators are lazy and do nothing unless consumed"]`.

**Why:** the default warning says the value is unused, which the author can already see. The message
says *what will silently not happen*, which is the information they are missing.

**Check:** would a competent user understand the consequence from the default message alone?

### RS-API-32 [S] Use `#[track_caller]` on functions that panic on caller error

**Why:** without it the panic message points at your internals, so the user sees a location inside
your crate for a mistake in theirs. `Vec::remove` and `slice` indexing both use it, which is why
their panics are actionable.

**Check:** for each documented panic (RS-DOC-10), does the message name the caller's line?

## Standard trait implementations

### RS-API-33 [S] Implement `FromStr` for any type with a canonical textual form

**Why:** it makes `"1.2.3".parse::<Version>()` work and plugs into every argument parser and config
deserializer without them knowing your type. An inherent `parse` works only for callers who read
your docs (RS-API-44).

**Check:** does the type have a textual form used in config, CLI flags, or serialization?

### RS-API-34 [M] Implement `From` for infallible and `TryFrom` for fallible conversions

Never a `From` impl that panics.

**Why:** `From` is understood by the whole ecosystem to be total, and `?` relies on it. A panicking
`From` turns an innocuous `.into()` into an abort, in code that has no visible failure path.
Implement the direction that cannot fail and let the blanket impl give you `Into` free.

**Check:** does any `From` impl contain `unwrap`, `expect`, `panic!`, or an unchecked cast?

```rust
// verified
// `From` for infallible conversion; the reverse direction is `TryFrom`.
/// A duration in whole milliseconds; durations order by length.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Millis(u64);

impl From<Millis> for std::time::Duration {
    fn from(Millis(raw): Millis) -> Self {
        Self::from_millis(raw)
    }
}
```

### RS-API-35 [S] Implement `FromIterator`, `Extend`, and `IntoIterator` on collections

Including `IntoIterator` for `&Collection` and `&mut Collection` where meaningful.

**Why:** C-COLLECT. Without them, `.collect()` into your type does not work, `for x in &coll` does
not work, and `extend` does not work — so your collection is a second-class citizen in every
pipeline a user writes.

**Check:** can a user build your collection with `collect()` and iterate it with `for x in &coll`?

```rust
// verified
// `FromIterator` lets the type be built by `collect`, like every std container.
/// The tags on an item, in the order they were given.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Tags {
    inner: Vec<String>,
}

impl FromIterator<String> for Tags {
    fn from_iter<I: IntoIterator<Item = String>>(iter: I) -> Self {
        Self {
            inner: iter.into_iter().collect(),
        }
    }
}
```

### RS-API-36 [S] Implement `AsRef` and `Borrow` only when the type genuinely is the target

**Why:** `AsRef<T>` claims a cheap reference conversion; `Borrow<T>` also requires `Eq`, `Ord`, and
`Hash` to agree between the two forms, which is what makes `HashMap<String, _>::get(&str)` work. A
casual `Borrow` impl breaks that guarantee silently.

**Check:** for each `Borrow` impl, do the three traits agree between the two forms? If you are not
sure, implement `AsRef` only.

```rust
// verified
// `AsRef` gives a cheap borrowed view without committing to a representation.
/// A person's name.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Name(String);

impl AsRef<str> for Name {
    fn as_ref(&self) -> &str {
        &self.0
    }
}
```

### RS-API-37 [M] Do not abuse `Deref` for inheritance

**Why:** `Deref` is for smart pointers (`Box`, `Arc`, `MutexGuard`) and transparent newtypes. Using
it to inherit methods produces confusing autocompletion, method resolution that surprises everyone,
no way to override, and a type whose API changes when the inner type's does.

**Check:** does the `Deref` target have methods you would not want on the outer type? Then it is
inheritance, not a smart pointer.

### RS-API-38 [S] Gate `serde` behind an off-by-default feature

And derive with `#[serde(deny_unknown_fields)]` for config types.

**Why:** `serde` and `serde_derive` are a substantial compile-time cost for users who do not
serialize, and `deny_unknown_fields` turns a silently-ignored typo in a config file into an error
the user can act on (RS-BUILD-13).

**Check:** is `serde` in `[dependencies]` without `optional = true`? Does a misspelled config key
produce an error or a silent default?

## Constructors, builders, conversions

### RS-API-39 [S] Let `new()` take only what the type cannot exist without

**Why:** a `new` that takes every option is the builder written badly — positional, unnamable, and
breaking every time an option is added. If the essential argument count is zero, that is
`Default::default()`; provide `new()` as well, because users look for it.

**Check:** how many of `new`'s parameters have an obvious default? Those belong elsewhere.

```rust
// verified
use std::num::NonZeroU32;

// `new` takes the two things a ratio cannot exist without, and a zero denominator is no value of
// its type. No derived `PartialEq`: 1/2 and 2/4 are equal, and a derive would say not (RS-API-26).
/// A fraction of two whole numbers.
#[derive(Debug, Clone, Copy)]
pub struct Ratio {
    numerator: u32,
    denominator: NonZeroU32,
}

impl Ratio {
    /// Returns `numerator / denominator`.
    #[must_use]
    pub fn new(numerator: u32, denominator: NonZeroU32) -> Self {
        Self {
            numerator,
            denominator,
        }
    }

    /// Returns `numerator / 1`.
    #[must_use]
    pub fn whole(numerator: u32) -> Self {
        Self::new(numerator, NonZeroU32::MIN)
    }
}
```

### RS-API-40 [S] Reach for a builder past three optional parameters

Or when construction is fallible in several distinct ways, or when options will grow.

**Why:** below that threshold a type whose `new` takes what it cannot do without (RS-API-39) and a
few `#[must_use]` setters is lighter and more transparent. Above it, positional arguments become
unreadable and every addition is a breaking change.

**Check:** count the optional parameters. Three is the line; the direction of travel matters more
than the exact count.

```rust
// verified
use std::borrow::Cow;

// Two-variant enums, so no option is set with a bare `true` (RS-API-21).
/// Whether a search tells upper case from lower. Closed: case matters or it does not.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum Case {
    #[default]
    Sensitive,
    Insensitive,
}

/// How much of the input a search reads. More scopes may come in a minor version.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
#[non_exhaustive]
pub enum Scope {
    #[default]
    WholeInput,
    FirstLine,
}

// The options are set by name, never as four positional parameters of related type.
/// A search for one needle.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Search {
    needle: String,
    case: Case,
    scope: Scope,
    max_matches: Option<usize>,
}

impl Search {
    /// Returns a case-sensitive search of the whole input for `needle`, with no cap on matches.
    #[must_use]
    pub fn new(needle: impl Into<String>) -> Self {
        Self {
            needle: needle.into(),
            case: Case::default(),
            scope: Scope::default(),
            max_matches: None,
        }
    }

    /// Sets whether the search tells upper case from lower.
    #[must_use]
    pub fn with_case(mut self, case: Case) -> Self {
        self.case = case;
        self
    }

    /// Sets how much of the input the search reads.
    #[must_use]
    pub fn with_scope(mut self, scope: Scope) -> Self {
        self.scope = scope;
        self
    }

    /// Sets the most matches the search counts.
    #[must_use]
    pub fn with_max_matches(mut self, cap: usize) -> Self {
        self.max_matches = Some(cap);
        self
    }

    /// Returns how many times the needle occurs in `haystack`, up to the cap.
    #[must_use]
    pub fn count_in(&self, haystack: &str) -> usize {
        let hay = match self.scope {
            Scope::WholeInput => haystack,
            Scope::FirstLine => haystack.lines().next().unwrap_or_default(),
        };
        let (hay, needle) = match self.case {
            Case::Sensitive => (Cow::Borrowed(hay), Cow::Borrowed(self.needle.as_str())),
            Case::Insensitive => (
                Cow::Owned(hay.to_lowercase()),
                Cow::Owned(self.needle.to_lowercase()),
            ),
        };
        let found = hay.matches(needle.as_ref()).count();
        self.max_matches.map_or(found, |cap| found.min(cap))
    }
}
```

### RS-API-41 [S] Prefer the `&mut self -> &mut Self` builder shape

As used by `SearcherBuilder` and `RegexBuilder`, terminating in `fn build(&self) -> Result<T, E>`.

**Why:** it works with a builder stored in a struct, it can be configured in a loop, and it does not
require move gymnastics when a setter is called conditionally. The by-value `self -> Self` shape is
fine for small one-shot builders — mark it `#[must_use]` (RS-API-30).

**Check:** can a caller configure the builder inside an `if` without reassigning it?

### RS-API-42 [S] Name builder setters after the property, without `set_`

`.case(Case::Insensitive)`, `.max_depth(Some(3))`, `.threads(4)`. A by-value setter, `self -> Self`,
is `with_*` instead (`Search::with_case`, RS-API-40): the prefix says a changed copy comes back, as
in `Path::with_extension`. An ordinary type's `&mut self` setter is `set_*` (RS-NAME-16).

**Why:** the builder call chain reads as a description of the configuration, and `set_` on every
line is noise. It also matches the convention every major crate uses, so users guess correctly
(RS-NAME-16).

**Check:** `rg -n 'fn set_\w+\(&mut self' -g '*.rs'` lists the `set_` methods; each on a builder is
the finding.
`rg -n -U 'pub fn \w+\((mut )?self\b[^)]*\)\s*->\s*Self\s*\{[^}]*(self\.\w+\s*=[^=]|\.\.self\b)' -g '*.rs'`
lists the by-value methods that return `Self` with a field changed; each not named `with_*` is the
finding.

### RS-API-43 [M] Validate in `build()`, not in the setters

**Why:** setters that validate make the result depend on the order options were set — a pattern that
is invalid until a later setter fixes it becomes an error the caller cannot avoid. Validating once
in `build()` lets callers configure in any order and produces one coherent error.

**Check:** does any setter return `Result`, or panic? Move that check to `build()`.

### RS-API-44 [M!] Convert through `From`, `TryFrom` and `FromStr`, not an inherent `from_*`

A conversion from one source type is a trait impl, which gives callers `.into()`, `?` and generic
code for free. Where the impl would be ambiguous — several conversions from one source type, as with
`from_utf8`, `from_utf8_lossy` and `from_raw_parts` — or would leak a type parameter, it is an
inherent `from_*` named for the source, not the target.

*Relaxed form:* an inherent `from_*` alone, named for its source.

**Why:** `From` can be implemented once per source type, so only distinct conversions from one input
need names. An inherent `Config::from_path(p)` works only for a caller who knows to look; a
`TryFrom<&Path>` also works inside `collect::<Result<Vec<_>, _>>()`, behind `impl TryInto`, and `?`.

**Check:** for each inherent function whose one parameter is the source of a conversion — a
`from_*`, a `try_from_*`, or a `new` that returns `Result` — could it be a `From`/`TryFrom` impl
without ambiguity? If yes, make it one and keep the inherent version only as a thin forwarder.

### RS-API-45 [M] Mark an unchecked constructor `unsafe`, and name it `*_unchecked`

Document its precondition in a `# Safety` section. The suffix names the check that was skipped; the
keyword makes the caller prove it (RS-UNSAFE-04).

**Why:** a constructor that skips validation is the right tool for a caller who has validated and a
silent source of invalid values for one who has not. The name and the keyword make the difference
visible at the call site.

**Check:** does any safe constructor skip a check that the normal one performs, or any `*_unchecked`
function lack `unsafe`?

## Future-proofing and evolution

### RS-API-46 [M] Decide `#[non_exhaustive]` for every published enum and struct

Mark a published enum whose variant set may grow. A genuinely closed set —
`enum Endianness { Big, Little }` — stays exhaustive, because there the attribute only removes the
caller's exhaustiveness checking; say in the rustdoc that it is closed. A struct needs the attribute
only where its fields are public, and RS-API-18 allows public fields on little but a `#[repr(C)]`
type: a struct with private fields can already grow without a major version.

**Why:** it costs downstream users a wildcard arm and a constructor call, and it buys you the
ability to ship additions as minor versions for the life of the crate. Without it, every new variant
is a major release — which in practice means the variant gets smuggled into an existing one instead.

**Check:** for each published enum, and each published struct with public fields, could a new case
or field plausibly appear? Protocols, parsers and error types almost always can. If you cannot name
a plausible third variant, leave it exhaustive and write that decision in the rustdoc.

```rust
// verified
// `#[non_exhaustive]` keeps adding a variant a minor version bump.
/// How hard a search tries. More modes may come in a minor version.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
#[non_exhaustive]
pub enum Mode {
    /// Stop at the first match.
    Fast,
    /// Read the whole input.
    Thorough,
}

/// A byte order. Closed: there are two, and will never be a third, so this stays exhaustive.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Endianness {
    Big,
    Little,
}
```

### RS-API-47 [M] Classify every change as breaking or not before tagging a release

Breaking: adding a type parameter without a default, changing a concrete return type, narrowing a
bound, adding a non-defaulted trait method, removing a derive, making a public item private. Not
breaking: widening a bound, adding an inherent method, adding a variant to a `#[non_exhaustive]`
enum, adding a defaulted method to a sealed trait.

**Why:** the categories are not intuitive — several changes that look additive break callers — and a
break shipped as a minor version fails every downstream build that trusted the version number.

**Check:** before tagging, classify every change in the diff. If you are unsure,
`cargo semver-checks` is the answer (RS-BUILD-31).

```rust
// verified
// Adding a private field is a minor change: no caller can build or destructure the struct.
/// What a search found: how many lines matched and how many were skipped.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Report {
    matched: u64,
    skipped: u64,
}

impl Report {
    /// Returns an empty report.
    #[must_use]
    pub fn new() -> Self {
        Self::default()
    }

    /// Returns how many lines the search read, saturating at `u64::MAX`.
    #[must_use]
    pub fn total(&self) -> u64 {
        self.matched.saturating_add(self.skipped)
    }
}
```

### RS-API-48 [M] Deprecate before removing, and say what to use instead

``#[deprecated(since = "1.4.0", note = "use `Searcher::search_reader` instead")]``.

**Why:** the note is the whole value. A deprecation that says only "deprecated" leaves the user to
search the changelog, and many will simply pin the old version. Keep the item for at least one minor
cycle so upgraders get a warning rather than a compile error.

**Check:** does each `note` name the replacement? A missing `note` is clippy's
`deprecated_attributes_without_note`, and a missing `since` its
`deprecated_attributes_without_since`.

### RS-API-49 [S] Prefer additive evolution; batch the breaking changes

**Why:** every major version is a migration cost on every user, and not all of them pay it: the
ecosystem splits across majors whose types do not interoperate. Batching the necessary breaks pays
that cost once instead of three times, as `regex` and `rand` do.

**Check:** does the release contain any breaking change that could have waited? Is there a migration
section in the changelog (RS-DOC-26)?

## Symmetry of the public surface

### RS-API-50 [M] Give every operation its inverse, or document why there is none

If a type can be built from bytes it should be convertible back to them; `insert` implies `remove`,
`push` implies `pop`, `open` implies `close`, `encode` implies `decode`, `subscribe` implies
`unsubscribe`. How the two halves are named is RS-NAME-33.

**Why:** a caller who learns half a pair looks for the other half. A genuine absence usually means
something — the operation is lossy, irreversible, or belongs to another type — and silence makes the
caller assume an oversight and work around it.

**Check:** list the operations on each public type in pairs. For every unpaired one, either add the
inverse or state in the docs why it cannot exist ("hashing is one-way", "the handle is consumed").

```rust
// verified
// Every operation has its inverse, so a caller who learns one finds the other.
/// A key in a store, kept as a number; keys order by that number.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Key(u64);

impl Key {
    /// Returns the key as little-endian bytes, which [`Key::from_le_bytes`] reads back.
    #[must_use]
    pub const fn to_le_bytes(self) -> [u8; 8] {
        self.0.to_le_bytes()
    }

    /// Reads a key from the little-endian bytes [`Key::to_le_bytes`] wrote.
    #[must_use]
    pub const fn from_le_bytes(bytes: [u8; 8]) -> Self {
        Self(u64::from_le_bytes(bytes))
    }
}
```

### RS-API-51 [M] Keep argument order identical across sibling functions

If `copy(src, dst)` takes source first, then `move`, `link`, and `render` in the same module do too.
Fix the order once per crate and never vary it.

**Why:** siblings are called from the same code, and the reader generalizes from the first one they
learn. When the types match, the compiler cannot catch an inconsistent order, so it becomes a silent
argument swap in code that looks right.

**Check:** list every function in the module with two or more parameters of related type and compare
their orders. Any disagreement is the finding, and the fix is to change the outlier.

```rust
// verified
/// Bytes gathered from other buffers.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Buffer {
    bytes: Vec<u8>,
}

impl Buffer {
    // Every sibling is `target.…_from(source)`, so no call reads the other way round.
    /// Copies `source` onto the end, and returns how many bytes it took.
    pub fn copy_from(&mut self, source: &[u8]) -> usize {
        self.bytes.extend_from_slice(source);
        source.len()
    }

    /// Moves every byte of `source` onto the end, leaving it empty, and returns how many it took.
    pub fn move_from(&mut self, source: &mut Self) -> usize {
        let moved = source.bytes.len();
        self.bytes.append(&mut source.bytes);
        moved
    }
}
```

### RS-API-52 [M] Give sibling error variants a uniform shape

Variants of one error enum carry comparable context: if `Read` records the path, `Write` records it
too. Do not mix one variant with four fields and one with none unless the difference is real. Once
every variant carries the same field, as `path` does below, RS-ERR-15's struct with a private kind
stores it once and lets the kinds grow.

**Why:** the caller writes one `match` over all the variants, and when some carry a path and some do
not, the reporting code grows a special case per deficient variant. Uniform shape lets one function
render them all.

**Check:** tabulate the enum's variants against their fields. A column that is populated for most
variants and empty for one is either a missing field or a variant that belongs elsewhere.

```rust
// verified
use std::{io, path::PathBuf};

// Sibling variants carry comparable context, so one reporter renders them all.
/// What went wrong with a file. More failures may come in a minor version.
#[derive(Debug, thiserror::Error)]
#[non_exhaustive]
pub enum Error {
    /// The file at `path` could not be read.
    #[error("failed to read {path}")]
    Read { path: PathBuf, source: io::Error },
    /// The file at `path` could not be written.
    #[error("failed to write {path}")]
    Write { path: PathBuf, source: io::Error },
}
```

### RS-API-53 [M] Choose `Option` or `Result` uniformly for the same kind of absence

Within one type, "not found" is always `Option` or always `Result` — never `get` returning `Option`
while `lookup` returns `Result<_, NotFound>` for the same condition.

**Why:** the choice encodes whether absence is ordinary or exceptional, so varying it for the same
condition tells the caller two different things about one fact. It also forces conversion glue at
every site that uses both, which is exactly the patch code this standard is trying to eliminate.

**Check:** for each type, list the operations that can fail to produce a value and the reason each
gives. Same reason with different return shapes is a violation.

```rust
// verified
// One kind of absence, one return shape: both lookups use `Option`.
/// Names and the ids they were given.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Registry {
    entries: Vec<(String, u32)>,
}

impl Registry {
    /// Returns the id given to `name`, if it has one.
    #[must_use]
    pub fn id_of(&self, name: &str) -> Option<u32> {
        self.entries
            .iter()
            .find(|(key, _)| key == name)
            .map(|&(_, value)| value)
    }

    /// Returns the name that was given `id`, if any was.
    #[must_use]
    pub fn name_of(&self, id: u32) -> Option<&str> {
        self.entries
            .iter()
            .find(|&&(_, value)| value == id)
            .map(|(key, _)| key.as_str())
    }
}
```

### RS-API-54 [S] Give comparable sibling methods the same receiver

Methods doing comparable work take comparable receivers: if `len` takes `&self`, `capacity` does
too; if one builder step takes `self`, they all do.

**Why:** a mixed receiver set breaks method chaining at unpredictable points and forces the caller
to remember which methods consume. The information that decides the receiver is usually uniform
across the family, so the variation is nearly always accidental.

**Check:** group the type's methods by what they do — inspect, mutate, consume — and confirm the
receiver matches the group. An inspector taking `self` is the usual finding.

```rust
// verified
// Inspectors take `&self`, mutators `&mut self`, consumers `self` — uniformly.
/// A growable run of bytes.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Buffer {
    bytes: Vec<u8>,
}

impl Buffer {
    /// Returns how many bytes the buffer holds.
    #[must_use]
    pub fn len(&self) -> usize {
        self.bytes.len()
    }

    /// Returns whether the buffer holds no bytes.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.bytes.is_empty()
    }

    /// Returns how many bytes the buffer can hold without allocating.
    #[must_use]
    pub fn capacity(&self) -> usize {
        self.bytes.capacity()
    }

    /// Appends `byte`.
    pub fn push(&mut self, byte: u8) {
        self.bytes.push(byte);
    }

    /// Returns the bytes, consuming the buffer.
    #[must_use]
    pub fn into_inner(self) -> Vec<u8> {
        self.bytes
    }
}
```

## Decided by tools

A tool settles these on its own; the shipped configuration enables each at the level shown.

| Tool | Lint | Level | Forbids |
|---|---|---|---|
| clippy | `float_cmp` | warn | `==` or `!=` between floats, where `total_cmp` or a tolerance says what equal means — listed because a float's `PartialEq` is exact, which two ways of computing one value seldom are |
| clippy | `deprecated_attributes_without_note` | warn | a `#[deprecated]` with no `note` to say what replaces the item (RS-API-48) |
