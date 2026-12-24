# Naming: Casing, Conversions, Word Order, and Generics

Scope: how identifiers are cased and worded, the cost contract carried by the `as_`/`to_`/`into_`
prefixes, getter and predicate shape, how iterators and their types are named, how crates, modules,
features, and files are named, how generic parameters, lifetimes, and associated types are spelled,
and the line width `rustfmt` leaves to the author. What a constructor takes is the API chapter's;
the design of an error type is the errors chapter's; where a module's boundary falls is the modules
chapter's; what a feature may do is the build chapter's.

## Contents

- **Names by kind**
  - RS-NAME-01 [M] Capitalize acronyms as ordinary English words
  - RS-NAME-02 [M] Let Cargo translate between package and crate names
  - RS-NAME-03 [S] Never prefix or suffix a crate with `rust`
  - RS-NAME-04 [M] Name a module for its concept; never `utils`, `helpers`, `common`
  - RS-NAME-05 [M] Name a feature for the capability, not the dependency
  - RS-NAME-06 [S] Do not prefix a feature with `use-`, `with-`, or `enable-`
  - RS-NAME-07 [M] Do not repeat a type's name in the members it contains
  - RS-NAME-08 [S] Name a quantity for what it measures, with the unit as a suffix
  - RS-NAME-09 [S] Name a type parameter by its role: a conventional letter, else a word
  - RS-NAME-10 [M] Name the file after the module, without re-stating the directory
- **Conversions and access**
  - RS-NAME-11 [M] Reserve `as_` for a free borrowed view
  - RS-NAME-12 [M] Reserve `to_` for a conversion that costs something
  - RS-NAME-13 [M] Reserve `into_` for a conversion that consumes its receiver
  - RS-NAME-14 [M] Do not use a conversion prefix for a computation
  - RS-NAME-15 [M] Name a getter without `get_`
  - RS-NAME-16 [M] Match the getter to the field, and suffix the mutable variant `_mut`
  - RS-NAME-17 [M] Mark fallible conversions `try_`
  - RS-NAME-18 [M] Use the three canonical iterator constructor names
  - RS-NAME-19 [S] Name an iterator type after the method that produces it
  - RS-NAME-20 [S] Name secondary constructors `with_*` / `from_*`, never `new_with_*`
  - RS-NAME-21 [M] Name a predicate as a question, and return `bool`
- **Words and word order**
  - RS-NAME-22 [S] Name what acts with a verb, and what gives with a noun
  - RS-NAME-23 [S] Follow `std`'s word order, extend by suffix, and keep parallel names parallel
  - RS-NAME-24 [M] Give one concept one term, crate-wide
  - RS-NAME-25 [M] Spell names out; abbreviate only where the abbreviation is the standard word
  - RS-NAME-26 [S] Restrict single-letter locals to short, genuinely generic bindings
  - RS-NAME-27 [S] Name the positive; convert negations once, at the boundary
  - RS-NAME-28 [M] Never suffix a name with the language construct
  - RS-NAME-29 [S] Apply role suffixes consistently or not at all
  - RS-NAME-30 [M] Name a library's error `Error`, and a conversion error after its type
- **Generic parameters and lifetimes**
  - RS-NAME-31 [S] Name a lifetime for the source of the borrow once several coexist
  - RS-NAME-32 [M] Never restate the kind in a parameter's name
- **Symmetry of names**
  - RS-NAME-33 [M] Name the two halves of a pair symmetrically
- **Formatting**
  - RS-NAME-34 [M] Hold every line to 100 columns, rustfmt's default
  - RS-NAME-35 [M!] Hold a function to 100 lines
- Decided by tools

---

## Names by kind

### RS-NAME-01 [M] Capitalize acronyms as ordinary English words

`HttpClient`, `Uuid`, `TcpStream`, `OsStr`, `IoSlice`. Never `HTTPClient`, `UUID`, `IOSlice`. In
`snake_case` the acronym is simply lowercase: `to_ascii_uppercase`, `into_os_string`.

**Why:** `std` is uniform about it, and losing the casing loses the word boundary — `HTTPSProxy` has
no readable split, `HttpsProxy` does. Two-letter acronyms are not exempt: `std` writes `Io`, not
`IO`.

**Check:** clippy `upper_case_acronyms`, which the shipped `clippy.toml` makes aggressive, flags
every run of capitals in a type name, two-letter ones included. A hit that mirrors a foreign symbol
byte-for-byte (a C `#define`, an on-disk constant) takes an `#[expect]` saying so.

```rust
// verified
/// Reads the URL of an HTTPS proxy.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct HttpsProxyUrlParser;

/// A universally unique identifier, as its sixteen bytes.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Uuid([u8; 16]);

#[must_use]
fn parse_utf8(bytes: &[u8]) -> Option<&str> {
    std::str::from_utf8(bytes).ok()
}
```

### RS-NAME-02 [M] Let Cargo translate between package and crate names

Package names on crates.io may use hyphens; Cargo maps them to underscores for the crate name. Pick
the hyphenated package name and let the translation happen — do not name the package `foo-bar` and
the lib target `foobar`.

**Why:** a mismatch means `foo-bar` in `Cargo.toml` and `foobar::` in code, so neither name is
searchable from the other, and every new contributor has to learn the exception.

**Check:** in `Cargo.toml`, is there a `[lib] name = …` that is not the package name with hyphens
replaced by underscores? If so, delete it and fix the `use` statements.

### RS-NAME-03 [S] Never prefix or suffix a crate with `rust`

`ignore`, `globset`, `regex-automata` are the model. `rust-ignore`, `ignore-rs`, `rust_globset` are
not.

**Why:** the registry is Rust-only, so the prefix carries zero information and costs four characters
in every dependency line and every `use`. The rare defensible exception is a crate whose unprefixed
name is already taken by an unrelated ecosystem-wide term.

**Check:** does the crate name contain `rust` or end in `-rs`? If yes, is the unprefixed name
actually taken by something a user could confuse it with?

### RS-NAME-04 [M] Name a module for its concept; never `utils`, `helpers`, `common`

Module names are singular nouns describing one concept: `matcher`, `printer`, `config`, `walk`. A
grab-bag name — `utils`, `helpers`, `common`, `misc`, `shared`, or `types`, `lib` and `core` used as
one — names a container, and a container can hold anything.

**Why:** the module name is the first half of every path — `matcher::Config` says which concept
`Config` belongs to. A grab-bag admits the boundary has not been found, so nobody can predict what
landed in it, and it only grows: nothing is ever obviously *not* a utility.

**Check:** `rg -n '\bmod (utils?|helpers?|common|misc|shared)\b' -g '*.rs'` finds each grab-bag
module; every hit is the finding, and each item in it moves to the type or concept it serves. For
the other modules, write one sentence saying what belongs in each: "things used in more than one
place" means it needs dissolving.

```rust
// verified
// Named for the concept it serves, never `utils`.
mod terminal {
    //! Text as a terminal will show it.

    #[must_use]
    pub(super) fn escape(input: &str) -> String {
        input.replace('\x1b', "^[")
    }
}
```

### RS-NAME-05 [M] Name a feature for the capability, not the dependency

`simd-accel`, `pcre2`, `unicode`. A feature named after its dependency is acceptable only when it
exists solely to enable that dependency's impls — `serde`, `rayon`.

**Why:** feature names are the vocabulary users reason about when they run `--no-default-features`.
`mycrate/fast-path` tells them what they lose; `mycrate/aho-corasick` tells them only which internal
you chose, and swapping it becomes a breaking change.

**Check:** for each feature, can a user who has never read your source predict what turning it off
removes? If not, rename it.

### RS-NAME-06 [S] Do not prefix a feature with `use-`, `with-`, or `enable-`

Write `features = ["simd"]`, not `features = ["use-simd"]`.

**Why:** the manifest syntax already says "enable". The prefix is three characters of noise on every
line of every dependent's manifest, and it sorts all your features under one letter.

**Check:** `rg -n '^(use|with|enable)-' -g '*.toml'` finds the prefixed features; each hit is the
finding.

### RS-NAME-07 [M] Do not repeat a type's name in the members it contains

`Shape::Circle`, not `Shape::ShapeCircle`. `Error::Io`, not `Error::IoError`. An associated type is
named for the thing it produces — `type Item`, `type Output`, `type Error` — and never prefixed with
the trait's name.

**Why:** the path already carries the type. The repetition costs characters at every match arm and
reads as stuttering: `Error::IoError(e)`, and an associated type is always written qualified —
`I::Item`, `T::Error` — so `type IteratorItem` renders as `I::IteratorItem`.

**Check:** on an enum of three or more variants, clippy `enum_variant_names` flags a variant that
starts or ends with the enum's name, and variants that all share a prefix or suffix. It says nothing
below three variants or about a synonym: for each enum, does any variant start or end with the
enum's name, a synonym or an abbreviation of it? And does any associated type's name begin with the
trait's name or an abbreviation of it?

```rust
// verified
// The associated types are named for the things they are, never `DecoderFrame`.
/// A decoder of frames from a stream of bytes.
pub trait Decoder {
    type Frame;
    type Error;

    /// Decodes one frame from the start of `input`, or returns `None` while `input` does not yet
    /// hold a whole one.
    ///
    /// # Errors
    /// Returns `Self::Error` when `input` does not start with a valid frame.
    fn decode(&mut self, input: &[u8]) -> Result<Option<Self::Frame>, Self::Error>;
}
```

### RS-NAME-08 [S] Name a quantity for what it measures, with the unit as a suffix

`MAX_RETRIES`, `DEFAULT_BUFFER_BYTES`, and `TIMEOUT_MS` where the value cannot be a `Duration`. Not
`BUF_SIZE_USIZE`, and not `TIMEOUT` with the unit hidden in a comment. For a parameter or field
whose type cannot carry the unit, the name must (RS-DATA-02).

**Why:** the type is visible in the declaration, so encoding it in the name is redundant; the unit
is *not* visible in `u64`, so it must be somewhere the call site can see it. Better still, make it a
`Duration` and drop the suffix (RS-DATA-02).

**Check:** every numeric constant, parameter, and field whose value has a physical unit — time,
bytes, counts of a specific thing — either names the unit or has a type that does.

### RS-NAME-09 [S] Name a type parameter by its role: a conventional letter, else a word

A role the ecosystem has a letter for takes it: `T`/`U` for values, `E` for an error, `K`/`V` for
map keys and values, `F` for a closure, `I` for an iterator, `S` for string-like, and `R`/`W` for a
reader and a writer. In a crowded signature the letter matches its bound, as in
`fn copy<R: Read, W: Write>`. Once the roles stop being obvious — three or more parameters of
asymmetric role, or a documented type such as `Cache<Key, Value>` — use words.

**Why:** the letters are ecosystem-wide, so `fn read_from<R: Read>(r: R)` parses without a pause,
and a letter that matches its bound pairs parameter to constraint at a glance. Past that,
`Cache<K, V, S, H>` sends the reader to the prose to find out which is which.

**Check:** in rustdoc, can a reader assign a meaning to every parameter from the signature alone?
Does any parameter use a conventional letter for an unconventional role — `E` for an element type,
`S` for a state?

```rust
// verified
use std::io::{self, Read, Write};

// `R` and `W` are the conventional letters, and each matches its bound.
/// Copies everything `reader` yields into `writer`, and returns how many bytes it copied.
///
/// # Errors
/// Propagates any read or write error.
fn copy<R: Read, W: Write>(reader: &mut R, writer: &mut W) -> io::Result<u64> {
    io::copy(reader, writer)
}
```

### RS-NAME-10 [M] Name the file after the module, without re-stating the directory

`searcher.rs` inside `grep/`, not `grep_searcher.rs` inside `grep/`.

**Why:** the path is already `grep::searcher`; the prefix duplicates it in the file tree, makes the
directory listing hard to scan, and breaks alphabetical grouping when a second prefix appears.

**Check:** does any file name start with the name of its parent directory?

## Conversions and access

### RS-NAME-11 [M] Reserve `as_` for a free borrowed view

`str::as_bytes`, `Path::as_os_str`, `String::as_str`. Borrow in, borrow out, no allocation, no
computation beyond a pointer adjustment.

**Why:** the three prefixes form a cost contract that experienced Rust programmers read as a
performance annotation. An `as_*` that allocates breaks that contract silently — the caller puts it
in a loop because the name promised it was free.

**Check:** for every `as_*` method, does the body allocate, iterate, or call anything that does? If
so, it is `to_*`.

```rust
// verified
// `as_` is a free borrowed view: no allocation, no computation.
/// One line of text, without its line ending.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Line(String);

impl Line {
    /// Returns the text of the line, borrowed.
    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.0
    }
}
```

### RS-NAME-12 [M] Reserve `to_` for a conversion that costs something

`str::to_owned`, `f64::to_string`, `Path::to_path_buf`. It allocates, copies, or computes.

**Why:** same contract, other direction. The one established exception is a cheap `Copy`-to-`Copy`
conversion such as `char::to_ascii_uppercase`, where the cost is a register move and `std` has
already fixed the spelling — mirror `std` rather than "correcting" it.

**Check:** an expensive `as_*` and a free `to_*` are both violations; the free case is the milder
one, but it still misinforms.

### RS-NAME-13 [M] Reserve `into_` for a conversion that consumes its receiver

`String::into_bytes`, `BufWriter::into_inner`, `Vec::into_boxed_slice`. It takes `self` and hands
back ownership, ideally without copying.

**Why:** `into_` at a call site tells the reader the original binding is gone — which is the single
most useful thing a name can say about a move. A `self`-taking method that does not meaningfully
transfer ownership should not use the prefix.

**Check:** clippy `wrong_self_convention` flags a prefix whose receiver breaks its contract: an
`into_*` that borrows, an `as_*` that takes `self`. It cannot see cost, so read the rest: does every
`self`-by-value conversion use `into_`?

```rust
// verified
/// A growable buffer of bytes.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Buffer {
    bytes: Vec<u8>,
}

impl Buffer {
    /// Returns the bytes, borrowed, which costs nothing.
    #[must_use]
    pub fn as_slice(&self) -> &[u8] {
        &self.bytes
    }

    /// Returns a copy of the bytes, which allocates.
    #[must_use]
    pub fn to_vec(&self) -> Vec<u8> {
        self.bytes.clone()
    }

    /// Returns the bytes, consuming the buffer, which moves them without a copy.
    #[must_use]
    pub fn into_vec(self) -> Vec<u8> {
        self.bytes
    }
}
```

### RS-NAME-14 [M] Do not use a conversion prefix for a computation

A method that performs work and happens to return a different type is `compute_*`, `parse`,
`render`, or `build` — not `to_*`.

**Why:** `to_summary()` implies a representation change; `summarize()` implies work. Users budget
for the second and not the first, and the difference shows up as a profiler surprise.

**Check:** would a reader be surprised to learn this method runs a regex, hits the filesystem, or
sorts? If yes, the name must say so.

### RS-NAME-15 [M] Name a getter without `get_`

`fn len(&self)`, `fn name(&self)`, `fn config(&self)`.

**Why:** the Rust API Guidelines are explicit (C-GETTER), and `std` is uniform. `get_` is reserved
for the `Index`-like case where the lookup can fail and returns `Option`/`Result` — `HashMap::get`,
`slice::get` — and for the `get_mut`/`get_unchecked` family that pairs with it.

**Check:** `rg -n 'fn get_' -g '*.rs'` lists the `get_` methods; each that returns neither `Option`
nor `Result`, and is not the `_unchecked`/`_mut` sibling of one that does, is the finding.

```rust
// verified
// Getters omit `get_`: what is returned is the whole name.
/// A growable buffer of bytes.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Buffer {
    bytes: Vec<u8>,
}

impl Buffer {
    /// Returns the bytes written so far.
    #[must_use]
    pub fn bytes(&self) -> &[u8] {
        &self.bytes
    }

    /// Returns how many bytes it holds before it must reallocate.
    #[must_use]
    pub fn capacity(&self) -> usize {
        self.bytes.capacity()
    }
}
```

### RS-NAME-16 [M] Match the getter to the field, and suffix the mutable variant `_mut`

`fn matcher(&self) -> &Matcher` and `fn matcher_mut(&mut self) -> &mut Matcher`. Setters are
`set_name`, and exist only when a builder is inappropriate.

**Why:** the pairing lets a reader move between field, getter, and mutator without a search, and the
`_mut` suffix is what the whole ecosystem uses (`iter`/`iter_mut`, `get`/`get_mut`).

**Check:** does every `&mut`-returning accessor end in `_mut`? Does any getter's name differ from
the field it exposes? Note that exposing `&mut` to invariant-bearing state is a separate, more
serious defect (RS-DATA-07).

### RS-NAME-17 [M] Mark fallible conversions `try_`

`try_into_inner`, `usize::try_from`, or an implementation of `TryFrom`.

**Why:** an infallible-sounding name that returns `Result` makes the `?` at the call site look like
noise, so it gets `unwrap`ped. The prefix warns before the signature is read.

**Check:** does any `Result`-returning conversion lack `try_` and lack a `TryFrom` impl behind it?

```rust
// verified
use std::num::TryFromIntError;

/// A person's age in whole years; ages order by years.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Age(u8);

/// The number of years is more than an [`Age`] holds.
// No `Hash`: `TryFromIntError` has none.
#[derive(Debug, Clone, Copy, PartialEq, Eq, thiserror::Error)]
#[error("an age is at most 255 years")]
pub struct AgeError(#[from] TryFromIntError);

// `TryFrom` lets the call site say the conversion can fail: `Age::try_from(years)?`.
impl TryFrom<u32> for Age {
    type Error = AgeError;

    fn try_from(years: u32) -> Result<Self, Self::Error> {
        Ok(Self(u8::try_from(years)?))
    }
}
```

### RS-NAME-18 [M] Use the three canonical iterator constructor names

`iter`, `iter_mut`, `into_iter`. Any other iterator-returning method describes what it yields:
`lines`, `char_indices`, `split_whitespace`, `ancestors`.

**Why:** C-ITER. Users try `.iter()` first on anything collection-shaped; if you named it
`.elements()`, they find it only by reading the docs. Conversely, a method named `iter` that yields
something other than the collection's elements is actively misleading.

**Check:** does the type have a natural element sequence but no `iter()`? Does any `iter*` method
yield something other than the elements?

```rust
// verified
// The three canonical iterator constructors, each returning a type named for
// it (RS-NAME-19) that keeps the `Vec` behind it private (RS-API-10).
/// A set of numbers, in insertion order.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Set {
    items: Vec<u32>,
}

/// What `Set::iter` returns.
#[derive(Debug)]
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct Iter<'set>(std::slice::Iter<'set, u32>);

impl<'set> Iterator for Iter<'set> {
    type Item = &'set u32;

    fn next(&mut self) -> Option<Self::Item> {
        self.0.next()
    }
}

/// What `Set::iter_mut` returns.
#[derive(Debug)]
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct IterMut<'set>(std::slice::IterMut<'set, u32>);

impl<'set> Iterator for IterMut<'set> {
    type Item = &'set mut u32;

    fn next(&mut self) -> Option<Self::Item> {
        self.0.next()
    }
}

/// What `Set::into_iter` returns.
#[derive(Debug)]
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct IntoIter(std::vec::IntoIter<u32>);

impl Iterator for IntoIter {
    type Item = u32;

    fn next(&mut self) -> Option<Self::Item> {
        self.0.next()
    }
}

impl Set {
    /// Returns an iterator over the numbers, borrowed.
    pub fn iter(&self) -> Iter<'_> {
        Iter(self.items.iter())
    }

    /// Returns an iterator over the numbers, borrowed mutably.
    pub fn iter_mut(&mut self) -> IterMut<'_> {
        IterMut(self.items.iter_mut())
    }
}

impl<'set> IntoIterator for &'set Set {
    type Item = &'set u32;
    type IntoIter = Iter<'set>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

impl<'set> IntoIterator for &'set mut Set {
    type Item = &'set mut u32;
    type IntoIter = IterMut<'set>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter_mut()
    }
}

impl IntoIterator for Set {
    type Item = u32;
    type IntoIter = IntoIter;

    fn into_iter(self) -> Self::IntoIter {
        IntoIter(self.items.into_iter())
    }
}
```

### RS-NAME-19 [S] Name an iterator type after the method that produces it

`lines()` → `Lines`, `split_terminator()` → `SplitTerminator`, `iter()` → `Iter<'_, T>`.

**Why:** C-ITER-TY. It lets a reader map a return type in rustdoc back to its origin without
searching, which matters because iterator types are otherwise opaque.

**Check:** for each public iterator type, is there a method with the same name in `snake_case`?

```rust
// verified
/// A log of lines, oldest first.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Log {
    lines: Vec<String>,
}

impl Log {
    /// Returns the lines that report an error.
    pub fn errors(&self) -> Errors<'_> {
        Errors(self.lines.iter())
    }
}

// Named after the method that returns it, as `str::lines` returns `Lines`.
/// The lines of a [`Log`] that report an error, from [`Log::errors`].
#[derive(Debug, Clone)]
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct Errors<'a>(std::slice::Iter<'a, String>);

impl<'a> Iterator for Errors<'a> {
    type Item = &'a str;

    fn next(&mut self) -> Option<Self::Item> {
        self.0
            .by_ref()
            .map(String::as_str)
            .find(|line| line.starts_with("ERROR"))
    }
}
```

### RS-NAME-20 [S] Name secondary constructors `with_*` / `from_*`, never `new_with_*`

`Vec::with_capacity`, `u32::from_str_radix`, `Searcher::from_parts`.

**Why:** `new_with_config` is `with_config` plus three characters of ceremony, and it breaks the
alphabetical grouping that puts all the `with_*` constructors together in rustdoc.

**Check:** `rg -n 'fn new_with_' -g '*.rs'` finds a secondary constructor named `new_with_*`; each
hit is the finding. `new_in`, `new_uninit` and `new_cyclic` are std's own and stand.

```rust
// verified
use std::time::Duration;

/// How often, and how far apart, a failed request is tried again.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Retry {
    attempts: u32,
    backoff: Duration,
}

impl Retry {
    /// The wait between attempts when none is given.
    pub const DEFAULT_BACKOFF: Duration = Duration::from_millis(100);

    /// Returns a policy of `attempts` tries, [`DEFAULT_BACKOFF`](Self::DEFAULT_BACKOFF) apart.
    #[must_use]
    pub fn new(attempts: u32) -> Self {
        Self::with_backoff(attempts, Self::DEFAULT_BACKOFF)
    }

    /// Returns a policy of `attempts` tries, `backoff` apart.
    #[must_use]
    pub fn with_backoff(attempts: u32, backoff: Duration) -> Self {
        Self { attempts, backoff }
    }
}
```

### RS-NAME-21 [M] Name a predicate as a question, and return `bool`

`is_empty`, `is_ascii`, `has_root`, `contains`, `starts_with`.

**Why:** the reader parses `if entry.is_hidden()` as a sentence. `check_*` and `validate_*` read as
commands, so they imply an effect a `bool` does not have; and a check worth a command's name is a
parse that returns the checked value (RS-FUNC-35).

**Check:** every `bool`-returning method starts with `is`, `has`, `can`, `should`, or is a verb that
reads as a question (`contains`, `starts_with`, `intersects`).

```rust
// verified
// A predicate reads as a question and returns `bool`.
/// A file found in a directory listing.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Entry {
    name: String,
    size: u64,
}

impl Entry {
    /// Returns whether the file holds no bytes.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.size == 0
    }

    /// Returns whether the file's name hides it from a plain listing.
    #[must_use]
    pub fn is_hidden(&self) -> bool {
        self.name.starts_with('.')
    }
}
```

## Words and word order

### RS-NAME-22 [S] Name what acts with a verb, and what gives with a noun

`parse()`, `flush()`, `search()`, `spawn()` versus `len()`, `capacity()`, `stdout()`.

**Why:** the part of speech is the cheapest available signal about whether a call has an effect. A
noun-named method that mutates is a bug in the name, and it will be called inside a `debug!` where
its effect is invisible.

**Check:** for each noun-named method, does it mutate, allocate significantly, or perform I/O?

### RS-NAME-23 [S] Follow `std`'s word order, extend by suffix, and keep parallel names parallel

Verb-object-qualifier: `Vec::insert`, `Result::unwrap_or_else`, `str::parse`. When adding a variant
of an existing method, extend the suffix rather than reordering: `write_all`, `write_fmt`,
`write_vectored`. Parallel names put their words in the same order: `read_timeout` and
`write_timeout`, not `timeout_write`; `max_depth` and `max_width`, not `width_limit`.

**Why:** C-WORD-ORDER. Consistent order means related names sort, complete, and grep together, which
is how users discover the variant they need, and no reader pauses to ask whether a different order
signals a different meaning.

**Check:** sort each module's identifiers and each type's rustdoc method list. Members of one family
should end up adjacent; a stray is a name whose word order differs.

```rust
// verified
use std::time::{Duration, Instant};

// Parallel names put their words in the same order, so each family sorts together.
/// What one connection may do: how long it waits, and how large a document may grow.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Limits {
    read_timeout: Duration,
    write_timeout: Duration,
    max_depth: u32,
    max_width: u32,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            read_timeout: Duration::from_secs(30),
            write_timeout: Duration::from_secs(30),
            max_depth: 64,
            max_width: 1024,
        }
    }
}

impl Limits {
    /// Returns these limits, with reads given `read_timeout` to finish.
    #[must_use]
    pub fn with_read_timeout(self, read_timeout: Duration) -> Self {
        Self {
            read_timeout,
            ..self
        }
    }

    /// Returns these limits, with writes given `write_timeout` to finish.
    #[must_use]
    pub fn with_write_timeout(self, write_timeout: Duration) -> Self {
        Self {
            write_timeout,
            ..self
        }
    }

    /// Returns these limits, with documents nested at most `max_depth` levels deep.
    #[must_use]
    pub fn with_max_depth(self, max_depth: u32) -> Self {
        Self { max_depth, ..self }
    }

    /// Returns these limits, with at most `max_width` items in one level.
    #[must_use]
    pub fn with_max_width(self, max_width: u32) -> Self {
        Self { max_width, ..self }
    }

    /// Returns when a read that starts at `start` must have finished.
    #[must_use]
    pub fn read_deadline(&self, start: Instant) -> Instant {
        start + self.read_timeout
    }

    /// Returns when a write that starts at `start` must have finished.
    #[must_use]
    pub fn write_deadline(&self, start: Instant) -> Instant {
        start + self.write_timeout
    }

    /// Returns whether a document may nest `depth` levels deep.
    #[must_use]
    pub fn allows_depth(&self, depth: u32) -> bool {
        depth <= self.max_depth
    }

    /// Returns whether one level of a document may hold `width` items.
    #[must_use]
    pub fn allows_width(&self, width: u32) -> bool {
        width <= self.max_width
    }
}
```

### RS-NAME-24 [M] Give one concept one term, crate-wide

If the crate says `matcher`, never introduce `pattern_engine` for the same concept in a new module;
not `path` here and `file` there for one argument, nor `id`, `key`, and `handle` for one identifier.

**Why:** a reader builds a vocabulary from your crate, and every synonym makes them check whether it
is a distinction. It also defeats search: no one finds every site that touches a concept spelled
three ways. Two names for one thing is worse than one imperfect name.

**Check:** list the nouns in the public surface and the words the crate uses for each, and group
them by referent. Any group with more than one spelling needs a decision and a rename.

```rust
// verified
use std::path::Path;

// One concept, one word: it is `path` in every signature, never `file` in some.
/// Returns whether the file at `path` is hidden from a plain listing.
#[must_use]
fn is_hidden(path: &Path) -> bool {
    path.file_name()
        .and_then(|name| name.to_str())
        .is_some_and(|name| name.starts_with('.'))
}

#[must_use]
fn parent_of(path: &Path) -> Option<&Path> {
    path.parent()
}
```

### RS-NAME-25 [M] Spell names out; abbreviate only where the abbreviation is the standard word

`config`, `regex`, `buf`, `ctx` in narrow scopes, `idx` in a loop, `recv`/`send` on channels — these
are public dictionaries. `rslt`, `mngr`, `hdlr`, `cfgmgr` are private ones.

**Why:** an abbreviation the reader has to expand costs more than the characters it saved, and
private abbreviations do not survive contact with a second contributor.

**Check:** for each abbreviation, does it appear in `std`, in a major crate's public API, or in the
domain's own literature? If not, expand it.

```rust
// verified
// `manifest`, never `mnfst`: an abbreviation no dictionary holds is one every reader expands.
/// Returns whether the manifest text declares a workspace.
#[must_use]
fn is_workspace(manifest: &str) -> bool {
    manifest.lines().any(|line| line.trim() == "[workspace]")
}
```

### RS-NAME-26 [S] Restrict single-letter locals to short, genuinely generic bindings

Closure parameters in a two-line chain, loop indices, and mathematical code where the letter is the
domain notation.

**Why:** a single letter carries no information, which is fine when the binding's meaning is fully
determined by the two lines around it and fatal when it is not.

**Check:** does any single-letter binding live longer than about ten lines, or cross a block
boundary? Give it a name.

### RS-NAME-27 [S] Name the positive; convert negations once, at the boundary

`no_color`, `disable_cache`, and `skip_hidden` compose into double negation: `if !no_color`. The CLI
flag may be negative because the convention demands it — convert to a positive field once, where the
flag is parsed (RS-CLI-12).

**Why:** every reader of `if !no_color` performs a small logic operation to recover the intent, and
under an `&&` with a second negation they will eventually get it wrong.

**Check:** is `!` applied to an identifier containing `no_`, `not_`, `disable`, `skip`, or
`without`?

```rust
// verified
// The command line spells the negative, so the flag's type spells it too, and nothing else does.
/// Whether `--no-color` was passed. Closed: it was or it was not.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub enum NoColor {
    /// `--no-color` was passed.
    Set,
    /// It was not.
    #[default]
    Unset,
}

/// What the run does, as the flags decided it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Options {
    color: bool,
}

impl Options {
    /// Returns whether output is colored.
    #[must_use]
    pub fn wants_color(self) -> bool {
        self.color
    }
}

// The positive is named, and the negation is turned around once, here.
impl From<NoColor> for Options {
    fn from(no_color: NoColor) -> Self {
        Self {
            color: no_color == NoColor::Unset,
        }
    }
}

// The same answer as passing no flag at all, so the two cannot drift apart.
impl Default for Options {
    fn default() -> Self {
        NoColor::default().into()
    }
}
```

### RS-NAME-28 [M] Never suffix a name with the language construct

No `ConfigTrait`, `ErrorEnum`, `WrapperStruct`, `HandlerImpl`, `FooType`.

**Why:** the declaration already says `trait`/`enum`/`struct`, and the suffix announces the
mechanism instead of the concept — it is the naming equivalent of a comment that restates the code.

**Check:** `rg -n '\b(struct|enum|trait|type) \w+(Trait|Enum|Struct|Impl|Class|Object)\b' -g '*.rs'`
finds a type named for its construct; each hit is the finding.

### RS-NAME-29 [S] Apply role suffixes consistently or not at all

`Builder`, `Guard`, `Handle`, `Ref`, `Iter`, `Error`, `Config`: use the suffix whenever the type
plays that role, and never when it does not.

**Why:** a half-applied convention is worse than none, because the reader cannot tell whether the
absence of `Guard` means "not a guard" or "we forgot". `SearcherBuilder`, `MutexGuard`, and
`JoinHandle` work as a system precisely because there are no exceptions.

**Check:** list every type playing each role. Is the suffix present on all of them, or on none?

### RS-NAME-30 [M] Name a library's error `Error`, and a conversion error after its type

The error a library's operations return is `Error`, at the root (RS-ERR-10), as `serde_json::Error`
is. The conversion error RS-ERR-10 also allows is named after the type it builds: `PortError` is the
`Err` of `Port`'s `FromStr`, as `ParseIntError` is the integers'. There is no third spelling: not
`ConfigError` beside `Error`, and not a run error named for its one failure, such as `OpenFailed`.

**Why:** a caller guesses an error's name before meeting it: `Error` for what the functions return,
`<Type>Error` for turning a value into `<Type>`. Every module is private here (RS-API-04), so the
name at the root is the only one, and it has to say which error it is.

**Check:** list the library's public error types. One not named `Error` that is not the `FromStr` or
`TryFrom` error of the type its name begins with is the finding.

## Generic parameters and lifetimes

### RS-NAME-31 [S] Name a lifetime for the source of the borrow once several coexist

`'a` when there is one. `'src`, `'input`, `'haystack` when there are several and it matters which is
which. Use `'_` wherever it is accepted (rustc `elided_lifetimes_in_paths`).

**Why:** `fn find<'a, 'b>(h: &'a str, n: &'b str) -> &'a str` requires the reader to track two
letters back to their bindings; `<'haystack, 'needle>` does not.

**Check:** does any signature carry two or more named lifetimes with single-letter names?

```rust
// verified
// Two borrows come in, and the name says which one the result comes from.
/// Returns the first line of `haystack` that contains `needle`.
#[must_use]
fn find_line<'haystack>(haystack: &'haystack str, needle: &str) -> Option<&'haystack str> {
    haystack.lines().find(|line| line.contains(needle))
}
```

### RS-NAME-32 [M] Never restate the kind in a parameter's name

No `'life`, no `'lifetime`, no type parameter named `Type` or `Generic`.

**Why:** the sigil already conveys the kind, exactly as with RS-NAME-28. `<'lifetime, Type>` is
noise in every signature that mentions it.

**Check:** `rg -n "'life\b|'lifetime\b|<Type\b|<Generic\b" -g '*.rs'` finds a parameter named for
its kind; each hit is the finding.

```rust
// verified
// `T` and `K` name the roles; `<Type, KeyType>` would restate the kind the sigils already give.
/// Returns the item whose key is largest, or `None` when `items` is empty.
fn largest_by<T, K: Ord>(items: &[T], mut key: impl FnMut(&T) -> K) -> Option<&T> {
    items.iter().max_by_key(|item| key(item))
}
```

## Symmetry of names

### RS-NAME-33 [M] Name the two halves of a pair symmetrically

A pair uses matched words: `encode`/`decode`, not `encode`/`parse`; `open`/`close`, not
`open`/`release`; `lock`/`unlock`, not `lock`/`release`. Reuse the ecosystem's pair where one
exists.

**Why:** matched names are what make a pair recognizable as a pair, which is how a reader knows the
inverse exists without looking (RS-API-50). Mismatched halves read as unrelated operations, and the
reader searches for a `decode` that is spelled `parse`.

**Check:** list every operation with an inverse and read the two names together. If they do not
sound like a pair said aloud, rename the odd half.

```rust
// verified
// A pair uses matched words: `open` / `close`, never `open` / `release`.
/// A valve, closed until it is opened.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct Valve {
    open: bool,
}

impl Valve {
    /// Opens the valve.
    pub fn open(&mut self) {
        self.open = true;
    }

    /// Closes the valve.
    pub fn close(&mut self) {
        self.open = false;
    }

    /// Returns whether the valve is open.
    #[must_use]
    pub fn is_open(&self) -> bool {
        self.open
    }
}
```

## Formatting

### RS-NAME-34 [M] Hold every line to 100 columns, rustfmt's default

Code, comments, doc comments and string literals stay within 100 columns. `rustfmt` wraps code to
that width and leaves a comment, a string literal and a URL as written, so the author wraps those.
Leave `max_width` unset (RS-BUILD-26).

**Why:** 100 columns is the width `rustfmt` and nearly all of `std` use, and a line past it is the
one a side-by-side diff cuts off. A project that sets another width reopens an argument the default
closes.

**Check:** `rg -n '.{101,}' -g '*.rs'` — a line over 100 characters is the finding, except a URL or
a string literal that cannot be wrapped, which carries a comment saying so.

### RS-NAME-35 [M!] Hold a function to 100 lines

A function body stays within the 100 lines `clippy::too_many_lines` counts, which `clippy::pedantic`
turns on (RS-BUILD-23); a blank line and a comment do not count. When one is longer, the fix is
almost always extracting a pure helper and leaving a thin caller (RS-API-16).

*Relaxed form:* a function over the bound that is one flat `match` with a short arm per case carries
`#[expect(clippy::too_many_lines, reason = "...")]` saying so.

**Why:** a function that fits in view can be checked for a missed case by looking; past that the
reader reconstructs it from memory. Four levels of indentation or eight live `let mut` bindings
means the reader is simulating the function well before the bound.

**Check:** `clippy::too_many_lines` fires on the function. Below the bound, what is the maximum
indentation depth, and how many `let mut` are live at once?

## Decided by tools

A tool settles these on its own; the shipped configuration enables each at the level shown.

| Tool | Lint | Level | Forbids |
|---|---|---|---|
| rustc | `non_camel_case_types` | warn | a type, trait or enum variant not in `UpperCamelCase` — listed because, with `non_snake_case`, the three rustc casing lints hold the casing every name here follows |
| rustc | `non_upper_case_globals` | warn | a constant, static or const generic parameter not in `SCREAMING_SNAKE_CASE` — listed because it is one of the three rustc casing lints |
| clippy | `upper_case_acronyms` | warn | a run of capitals in a type name — `Http`, not `HTTP`, with the shipped aggressive setting — listed because `upper-case-acronyms-aggressive = true` widens it to two-letter runs, and `avoid-breaking-exported-api = false` to public items, both in the shipped `clippy.toml` (RS-NAME-01) |
| clippy | `enum_variant_names` | warn | on an enum of three or more variants, one that repeats the enum's name (`Error::IoError`) or variants that all share a prefix or suffix, such as `ReadFailed`, `WriteFailed`, `SeekFailed` — listed because `avoid-breaking-exported-api = false` in the shipped `clippy.toml` turns it on for public enums, which RS-NAME-07 is about |
| clippy | `wrong_self_convention` | warn | an `as_`, `to_` or `into_` method whose receiver breaks its prefix: an `into_*` taking `&self` — listed because `avoid-breaking-exported-api = false` in the shipped `clippy.toml` turns it on for public methods, which RS-NAME-11 to RS-NAME-13 are about |
