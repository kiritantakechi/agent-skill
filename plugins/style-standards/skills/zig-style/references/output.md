# Output: Formatting Values, Program Output, and Logging

Scope: turning values into bytes (`{f}` and the custom `format` method, the complete 0.17 specifier
set, width/fill/alignment/precision, the `std.fmt` API, `parseInt`/`parseFloat`), and where those
bytes are allowed to go (buffered `*Io.Writer` for program output, `std.log` for diagnostics,
`std.process.fatal` for a fatal CLI condition), the stderr lock, flushing, color, what a library may
not do, the exit status, and logging (`std.log`, its levels and scopes, and a custom `logFn`).
Stream mechanics — obtaining `Io`, `Io.Writer` internals, buffering, and authoring a custom writer —
are the concurrency chapter's (ZS-CONC-04, ZS-CONC-05); classifying a failure is the errors
chapter's (ZS-ERR-01, ZS-ERR-16). **Source-code** formatting — `zig fmt`, the trailing comma, 100
columns — is another subject, ZS-NAME-15 and ZS-NAME-16.

Every example assumes a file opening with `const std = @import("std");`, `const Io = std.Io;`,
`const Writer = std.Io.Writer;` and `const assert = std.debug.assert;` — assertions are called bare,
per ZS-ASSERT-01. In the `{t}` examples, `Level` is `std.log.Level` and `Node` is a small tagged
union declared beside the test.

## Contents

- **`{}` versus `{f}`**
  - ZS-OUT-01 [M] Use `{f}` for any type that defines `format`; `{}` silently ignores it
  - ZS-OUT-02 [M] Write the `format` signature exactly: value, writer, `Writer.Error!void`
  - ZS-OUT-03 [S] Express a second rendering with `std.fmt.alt`, not a second `format` method
- **The specifier set**
  - ZS-OUT-04 [M] Choose the specifier deliberately; this is the complete 0.17 set
  - ZS-OUT-05 [M] Print an enum, union tag, or error name with `{t}`
  - ZS-OUT-06 [M] Give `{?}` and `{!}` an inner specifier for the payload
  - ZS-OUT-07 [M] Never use `{any}` as an output format: it is a debugging dump
  - ZS-OUT-08 [S] Keep `{*}`, which prints an address, out of anything compared or persisted
- **Width, fill, alignment, precision**
  - ZS-OUT-09 [M] Never align non-ASCII text by width, which counts bytes
  - ZS-OUT-10 [M] Give width and precision to numbers and strings only; on an enum they panic
- **The `std.fmt` API**
  - ZS-OUT-11 [M] Use the 0.17 names: `Options`, `Alt`/`alt`, `std.mem.printSentinel`
  - ZS-OUT-12 [M!] Use `std.mem.print`, not `gpa.print`, when a constant bounds the size
  - ZS-OUT-13 [S] Use `comptimePrint` for compile-time strings and `count` for exact sizing
  - ZS-OUT-14 [M] Parse with `parseInt`/`parseFloat` and handle both failure modes by name
  - ZS-OUT-15 [M] Round-trip every format you persist or transmit, in a test
- **Where the bytes go**
  - ZS-OUT-16 [M] Never use `std.debug.print` for program output; it is a debugging tool
  - ZS-OUT-17 [M] Write application stderr through `io.lockStderr`
  - ZS-OUT-18 [M] Flush every buffered writer before it goes out of scope
  - ZS-OUT-19 [M] Never end the process or print from a library
  - ZS-OUT-20 [M] Decide color with `Io.Terminal`, not with your own `isatty` check
  - ZS-OUT-21 [M] Pick the failure channel by who needs to read it
  - ZS-OUT-22 [M] Exit non-zero on failure, with a code of its own for each class a caller must tell apart
- **Logging**
  - ZS-OUT-23 [M] Log from a library through a scoped `std.log` namespace
  - ZS-OUT-24 [M] Use std's four log levels, configured from the root file
  - ZS-OUT-25 [S] Override `std.options.logFn` for timestamps or a sink; it is the only route

---

## `{}` versus `{f}`

### ZS-OUT-01 [M] Use `{f}` for any type that defines `format`; `{}` silently ignores it

The `{f}` specifier — with `{qf}`, its quoting twin — is the *only* thing that calls a type's
`format` method. A bare `{}` falls through to the compiler's default value dump. Both compile.

The reverse direction *is* checked: `{f}` on a type with no `format` method is
`error: no field or member function named 'format' in 'Plain'`. So the asymmetry is entirely
one-sided — over-specifying is safe, under-specifying is silent.

**Why:** the failure mode is **wrong output, not a compile error**: a log line, a serialized record,
or a golden-file test meant to read `(1, 2)` reads `.{ .x = 1, .y = 2 }`, and nothing in the build
tells you.

**Check:** every bare `{}` placeholder in the diff, against the type of the argument it consumes: if
that type declares `pub fn format`, the `{}` is a defect. Reading each `pub fn format` type's call
sites finds them from the other direction.

```zig
// verified — GOOD
const std = @import("std");
const Writer = std.Io.Writer;
const Point = struct {
    x: u32,
    y: u32,

    pub fn format(p: Point, w: *Writer) Writer.Error!void {
        try w.print("({d}, {d})", .{ p.x, p.y });
    }
};

test "{} ignores format, {f} calls it" {
    // `{}` silently prints the compiler's default struct dump.
    try std.testing.expectFmt(".{ .x = 1, .y = 2 }", "{}", .{Point{ .x = 1, .y = 2 }});
    // `{f}` is the only spelling that reaches `Point.format`.
    try std.testing.expectFmt("(1, 2)", "{f}", .{Point{ .x = 1, .y = 2 }});
}
```

### ZS-OUT-02 [M] Write the `format` signature exactly: value, writer, `Writer.Error!void`

`pub fn format(value: T, w: *std.Io.Writer) std.Io.Writer.Error!void`. There is no format-string
parameter and no options parameter any more, and the writer is the concrete `*Io.Writer`, not
`anytype`. A four-parameter `format` (value, format string, options, writer) fails with
`error: member function expected 3 argument(s), found 1` — a clear error, but only if you reach it.

Keep the error set at `Writer.Error` (`error{WriteFailed}`) and nothing wider. A `format` method
that can fail for its own reasons has no way to report them — the specifier has no error channel —
so validate at construction instead.

Two sibling hooks exist for numeric types: `{d}`/`{x}`/`{X}`/`{b}`/`{o}`/`{e}` on a struct dispatch
to `formatNumber(value, w, std.fmt.Number)`, and `{B}`/`{Bi}` dispatch to
`formatByteSize(value, w, mode)`. Implement `formatNumber` only when your type genuinely *is* a
number and should honor base, width, and precision.

**Why:** `std.Io.Writer.printValue` dispatches `{f}` as literally `value.format(w)`. Dropping the
format string is what makes the method non-generic: it can no longer branch on the caller's
specifier, which is why a second rendering needs `std.fmt.alt` (ZS-OUT-03) instead.

**Check:** any `pub fn format(` with more than two parameters, with a `comptime fmt` or `options`
parameter, with `w: anytype` rather than `w: *Writer`, or with an inferred `!void` return in place
of `Writer.Error!void`.

```zig
// verified — GOOD
/// A version number rendered as `major.minor.patch`.
const std = @import("std");
const Writer = std.Io.Writer;
const Version = struct {
    major: u16,
    minor: u16,
    patch: u16,

    /// Value first, `*Io.Writer` second, no format string and no options.
    /// Fail only with what the writer failed with.
    pub fn format(v: Version, w: *Writer) Writer.Error!void {
        try w.print("{d}.{d}.{d}", .{ v.major, v.minor, v.patch });
    }
};

test "{f} prints a Version as major.minor.patch" {
    const v: Version = .{ .major = 0, .minor = 17, .patch = 0 };
    try std.testing.expectFmt("zig 0.17.0", "zig {f}", .{v});
}
```

```zig
// rejected — zig: member function expected 3 argument(s), found 1
const std = @import("std");
const Old = struct {
    x: u32,

    // The four-parameter signature: `{f}` passes the writer alone.
    pub fn format(o: Old, comptime f: []const u8, opts: anytype, w: anytype) !void {
        _ = .{ f, opts };
        try w.print("{d}", .{o.x});
    }
};

comptime {
    _ = std.fmt.comptimePrint("{f}", .{Old{ .x = 1 }});
}
```

### ZS-OUT-03 [S] Express a second rendering with `std.fmt.alt`, not a second `format` method

`std.fmt.alt(value, .method_name)` wraps a value so that `{f}` dispatches to `method_name` instead
of `format`. It replaced `std.fmt.Formatter`. Deviate when a rendering is elaborate enough to
deserve a named function the caller invokes directly.

**Why:** `format` takes no specifier, so one type gets one default rendering and there is nowhere to
hang a "short" or "verbose" variant. `alt` puts the choice at the call site where it is visible,
rather than encoding it in a wrapper struct the reader has to go look up.

**Check:** a wrapper struct whose only member is a `format` method over one borrowed field — that is
a hand-rolled `Alt`. Also a `format` method that reads a mode/verbosity field of its own value to
pick between renderings.

```zig
// verified — GOOD
const std = @import("std");
const Writer = std.Io.Writer;
const Sha = struct {
    bytes: [4]u8,

    pub fn format(s: Sha, w: *Writer) Writer.Error!void {
        try w.print("{x}", .{&s.bytes});
    }

    /// Alternate rendering, reached with `std.fmt.alt(sha, .short)`.
    pub fn short(s: Sha, w: *Writer) Writer.Error!void {
        try w.print("{x}", .{s.bytes[0..2]});
    }
};

test "alt selects a second rendering" {
    const s: Sha = .{ .bytes = .{ 0xde, 0xad, 0xbe, 0xef } };
    try std.testing.expectFmt("deadbeef", "{f}", .{s});
    try std.testing.expectFmt("dead", "{f}", .{std.fmt.alt(s, .short)});
}
```

## The specifier set

### ZS-OUT-04 [M] Choose the specifier deliberately; this is the complete 0.17 set

The placeholder grammar is `{[argument][specifier]:[fill][alignment][width].[precision]}`.

| Spec | Correct for | Renders |
|---|---|---|
| `{s}` | `[]const u8`, `[N]u8`, `[*:0]const u8` | the bytes as text — the only way to print a string |
| `{d}` | ints, floats, enums, `formatNumber` structs | base 10; on an enum this is the **tag's integer**, not its name |
| `{x}` / `{X}` | ints, floats, byte slices/arrays | lower/upper hex; on a slice, a hex dump of the bytes |
| `{b}` / `{o}` | ints, enums, `formatNumber` structs | base 2 / base 8 |
| `{c}` | an integer of **at most 8 bits** | one ASCII byte. `{c}` on a `u32` is a compile error |
| `{u}` | an integer of at most 21 bits | the codepoint encoded as UTF-8 |
| `{e}` / `{E}` | **floats only** | scientific notation. `{e}` on an integer is a compile error |
| `{t}` | enums, tagged unions, error sets | the bare name — see ZS-OUT-05 |
| `{?}` / `{!}` | optionals / error unions | payload or `null` / payload or the error — see ZS-OUT-06 |
| `{*}` | pointers | `Child@hexaddress` — see ZS-OUT-08 |
| `{f}` | any type declaring `format` | that method's output — see ZS-OUT-01 |
| `{q}` | `[]const u8`, `[N]u8`, `[*:0]const u8` | the bytes in double quotes; `\n`, `\r`, `\t`, `\\` and `"` escaped, control bytes and invalid UTF-8 hex-encoded |
| `{qf}` | any type declaring `format` | that method's output, double-quote escaped the same way |
| `{any}` | anything | the compiler's default dump, depth-limited — see ZS-OUT-07 |
| `{b64}` | byte slices/arrays | standard base64 |
| `{B}` / `{Bi}` | integers, `formatByteSize` structs | SI (`1.5kB`) / IEC (`1.5KiB`) byte sizes |
| `{}` | ints, floats, bools, enums, error sets, structs, unions | the default rendering for that type |

**There is no `{D}`**: on a `u64` it is `error: invalid format string 'D' for type 'u64'`. Durations
carry their own `format` method, so a `std.Io.Duration` prints with `{f}`:
`Io.Duration.fromMilliseconds(1500)` renders `1.5s`.

Four cases where a bare `{}` is a **compile error**, which is the API telling you to be explicit:
slices (`{s}`, `{x}`, `{b64}`, or `{any}`), optionals (`{?}` or `{any}`), error unions (`{!}` or
`{any}`), and many/C pointers (`{s}` or `{*}`).

**Why:** this is not the set most Zig was written against — `{f}`, `{t}`, `{q}` and `{qf}` are new,
`{D}` is gone, and several specifiers once optional are mandatory — so guessing produces a compile
error you fix by guessing again, or the wrong output.

**Check:** `{D}` anywhere in the diff, `{e}`/`{E}` over an integer argument, `{c}` over an argument
wider than 8 bits, `{u}` over one wider than 21 bits, and a bare `{}` over a slice, optional, error
union, or many/C pointer. All but the format-string typos are compile errors — finding them in
review is cheaper than finding them from the compiler twice.

```zig
// verified — GOOD
const std = @import("std");
test "each specifier renders as the table shows" {
    try std.testing.expectFmt("abc", "{s}", .{"abc"});
    try std.testing.expectFmt("42 -7", "{d} {d}", .{ 42, -7 });
    try std.testing.expectFmt("3.14", "{d:.2}", .{3.14159});
    try std.testing.expectFmt("ff FF", "{x} {X}", .{ 255, 255 });
    try std.testing.expectFmt("dead DEAD", "{x} {X}", .{ "\xde\xad", "\xde\xad" });
    try std.testing.expectFmt("1011 777", "{b} {o}", .{ 11, 511 });
    try std.testing.expectFmt("Z", "{c}", .{@as(u8, 'Z')});
    try std.testing.expectFmt("1.2345e3", "{e}", .{1234.5});
    try std.testing.expectFmt("{ 1, 2, 3 }", "{any}", .{[_]u8{ 1, 2, 3 }});
    try std.testing.expectFmt("aGk=", "{b64}", .{"hi"});
    try std.testing.expectFmt("1.5kB 1.5KiB", "{B} {Bi}", .{ 1500, 1536 });
    try std.testing.expectFmt("\"a\\\"b\\n\"", "{q}", .{"a\"b\n"});
}
```

### ZS-OUT-05 [M] Print an enum, union tag, or error name with `{t}`

`{t}` yields `@tagName` for enums, enum literals, and tagged unions, and `@errorName` for error
sets. `{}` on the same values yields Zig *syntax* — `.warn`, `error.FileNotFound`. `{d}` on an enum
prints the tag's integer value, not its name — three different renderings of the same value, only
one of which is usually what you want.

`{t}` is also the right specifier for logging a captured error — `log.err("failed: {t}", .{err})` —
which is the form used throughout ZS-ERR-16.

**Why:** the two are for different audiences: `{t}` is the name for a log line, a wire protocol, a
JSON field, or a user-facing message; `{}` is a debug dump that happens to be paste-able Zig, so
shipping `.warn` where you meant `warn` breaks every consumer that parses the field.

**Check:** a `{}` or `{d}` whose argument is an enum, tagged union, or error value inside a log
line, a serialized field, or a user-facing message. Also `@tagName(` or `@errorName(` used solely to
feed a `{s}` — that is `{t}` written the long way.

```zig
// fragment — GOOD
const std = @import("std");
test "{t} prints names, {} prints syntax" {
    try std.testing.expectFmt("warn", "{t}", .{Level.warn});
    try std.testing.expectFmt("leaf", "{t}", .{Node{ .leaf = 1 }});
    try std.testing.expectFmt("FileNotFound", "{t}", .{error.FileNotFound});

    // `{}` renders Zig syntax instead, which is a debug dump, not a name.
    try std.testing.expectFmt(".warn", "{}", .{Level.warn});
    try std.testing.expectFmt("error.FileNotFound", "{}", .{error.FileNotFound});
}
```

### ZS-OUT-06 [M] Give `{?}` and `{!}` an inner specifier for the payload

`{?x}` means "hex if present, otherwise `null`"; `{!d}` means "decimal if successful, otherwise the
error". The character after `?` or `!` is the payload's specifier.

Formatting an error union is a *debugging* convenience, not error handling: it consumes the error
without propagating it, which destroys the error return trace (ZS-ERR-16). Handle the error, then
format the outcome.

**Why:** a bare `{?}` or `{!}` applies the *default* rendering to the payload, which for a slice
payload is a compile error and for an enum payload is `.name` rather than the name. Spelling the
inner specifier keeps one placeholder honest about both branches.

**Check:** the literal strings `{?}` and `{!}` — a bare sigil with nothing between it and the
closing brace — and their aligned forms `{?:` and `{!:`.

```zig
// verified — GOOD
const std = @import("std");
test "optionals and error unions carry an inner specifier" {
    const present: ?u32 = 255;
    const absent: ?u32 = null;
    try std.testing.expectFmt("ff null", "{?x} {?x}", .{ present, absent });

    const ok: anyerror!u32 = 7;
    const bad: anyerror!u32 = error.Broken;
    try std.testing.expectFmt("7 error.Broken", "{!d} {!d}", .{ ok, bad });
}
```

### ZS-OUT-07 [M] Never use `{any}` as an output format: it is a debugging dump

`{any}` prints the compiler's structural rendering and stops at `std.options.fmt_max_depth` (default
3), replacing anything deeper with `.{ ... }`. It is the right tool inside `log.debug` and while
bisecting a bug.

**Why:** the output is silently *truncated* rather than wrong-but-complete, and its exact shape is a
compiler implementation detail that changes between releases. Anything a machine will read, a user
will see, or a test will compare needs a `format` method and `{f}`.

**Check:** `{any}` in a format string that is not the argument of `log.debug` — specifically inside
`expectFmt`, a writer that reaches a file or socket, or any string later parsed.

```zig
// verified — GOOD: demonstrating the truncation, not endorsing the format
const std = @import("std");
test "{any} is depth limited" {
    const L3 = struct { v: u32 };
    const L2 = struct { c: L3 };
    const L1 = struct { b: L2 };
    const Outer = struct { a: L1 };
    const o: Outer = .{ .a = .{ .b = .{ .c = .{ .v = 1 } } } };
    // std.options.fmt_max_depth defaults to 3: deeper fields become `.{ ... }`.
    try std.testing.expectFmt(".{ .a = .{ .b = .{ .c = .{ ... } } } }", "{any}", .{o});
}
```

### ZS-OUT-08 [S] Keep `{*}`, which prints an address, out of anything compared or persisted

`{*}` renders `Child@hexaddress`. A single-item pointer to a non-container type renders the same way
under a bare `{}`. Deviate when identity is exactly what you are debugging — a use-after-free, an
aliasing question, a vtable mix-up — and say so in the message.

**Why:** addresses vary per run under ASLR, so a golden test containing one is flaky by
construction, and a log line containing one is meaningless to anyone without the same process image.

**Check:** `{*}` in an `expectFmt` or golden-file comparison, in a `format` method, or in anything
written to disk or a wire. Also a bare `{}` whose argument is a `*T` where `T` is not a container,
which renders the same address.

```zig
// fragment
std.log.debug("node {*} reparented under {*}", .{ child, parent }); // identity is the point
```

## Width, fill, alignment, precision

### ZS-OUT-09 [M] Never align non-ASCII text by width, which counts bytes

`{s:>6}` pads to six *bytes*. The `Io.Writer.print` doc comment says it outright: "Alignment is not
Unicode-aware; appropriate only when used with raw bytes or ASCII."

For a table whose cells may contain non-ASCII, compute the display width yourself (count codepoints
with `std.unicode`, and account for wide and combining characters) and emit the padding explicitly.
Reserve `{s:<N}` for text you know is ASCII — hex digests, identifiers, enum names via `{t}`.

**Why:** any column layout built with `{s:<N}` over user-supplied text misaligns the moment a
non-ASCII byte appears, and it misaligns *more* for scripts with wide glyphs, where even a codepoint
count would be wrong.

**Check:** a `{s:` carrying a width or fill whose argument can originate outside the program — a
filename, a username, a record field, a translated message. A width over a hex digest, an
identifier, or a `{t}` name is fine.

```zig
// verified — GOOD: showing the trap
const std = @import("std");
test "width counts bytes, not codepoints" {
    // "ok" is 2 bytes, so it is padded to 6.
    try std.testing.expectFmt("[    ok]", "[{s:>6}]", .{"ok"});
    // "héllo" is 5 codepoints but 6 bytes, so it is not padded at all.
    try std.testing.expectFmt("[héllo]", "[{s:>6}]", .{"héllo"});
}
```

### ZS-OUT-10 [M] Give width and precision to numbers and strings only; on an enum they panic

`fill`, `alignment`, and `width` apply to numbers and to string-like renderings (`{s}`, `{t}`,
bools). `precision` applies to floats. Applying width to a value that renders through the "options
forbidden" path — a bare `{}` on an enum or an error set, `{x}` on a slice, `{b64}` — trips
`assert(options.width == null)` at **runtime**. The assertion lives in `optionsForbidden`, a private
helper in `std/Io/Writer.zig`. The fix is always to name the rendering you want: `{t:>8}`, not
`{:>8}`.

Two grammar details worth memorizing: a fill byte other than `0` **must** be followed by an
alignment character, or the parser reads it as the width; and `{d:0>8}` is the zero-padding idiom,
since `0` is the one fill byte allowed to appear without an explicit alignment. Precision has no
effect on `{s}` — `{s:.2}` of `"abcdef"` is `abcdef`, not `ab`, so truncate with a slice expression
instead.

**Why:** the check is an assertion, not a `@compileError`, so `"{:>8}"` on an enum builds cleanly
and then panics with `reached unreachable code` in `debug` and `safe` — or, in `fast`, silently
proceeds with a violated invariant (see ZS-ASSERT-02).

**Check:** `rg -n -F '{:' -g '*.zig'` finds a placeholder whose specifier is empty but which carries
a `:`; each hit is the finding, as is `{[`…`]:` with no specifier letter after the argument. A width
on `{x}`/`{X}`/`{b64}` over a slice is read by its argument's type. These build cleanly, so review
is the only line of defense.

```zig
// fragment — GOOD
const std = @import("std");
test "fill and alignment pad to the width, and precision rounds" {
    try std.testing.expectFmt("[      42]", "[{d:>8}]", .{42});
    try std.testing.expectFmt("[42      ]", "[{d:<8}]", .{42});
    try std.testing.expectFmt("[   42   ]", "[{d:^8}]", .{42});
    try std.testing.expectFmt("[00000042]", "[{d:0>8}]", .{42});
    try std.testing.expectFmt("[***ab****]", "[{s:*^9}]", .{"ab"});
    try std.testing.expectFmt("[3.142]", "[{d:.3}]", .{@as(f64, 3.14159)});
    // Width is legal on {t} because it renders a string...
    try std.testing.expectFmt("[    warn]", "[{t:>8}]", .{Level.warn});
}
```

```zig
// fragment — BAD: compiles, then panics in Io/Writer.zig optionsForbidden
try w.print("[{:>8}]", .{Level.warn});
```

## The `std.fmt` API

### ZS-OUT-11 [M] Use the 0.17 names: `Options`, `Alt`/`alt`, `std.mem.printSentinel`

At 0.17.1, `std.fmt.Formatter`, `std.fmt.FormatOptions` and `std.fmt.bufPrintZ` **do not exist**;
`std.fmt.Options`, `std.fmt.Alt`/`std.fmt.alt` and `std.mem.printSentinel(buffer, fmt, args, 0)` are
their replacements. The printing functions moved out of `std.fmt` as well: `std.fmt.bufPrint`,
`bufPrintSentinel`, `BufPrintError`, `allocPrint` and `allocPrintSentinel` still compile, but each
carries `/// Deprecated in favor of` its replacement — respectively `mem.print`,
`mem.printSentinel`, `mem.PrintError`, `Allocator.print` and `Allocator.printSentinel`.

The full current surface: `comptimePrint`, `count`, `printInt`, `parseInt`, `parseUnsigned`,
`parseIntSizeSuffix`, `parseFloat`, `hexToBytes`, `bytesToHex`, `Options`, `Number`, `Alignment`,
`Case`, `Alt`, `alt`, `Placeholder`, `Parser`, `Specifier` — and, outside `std.fmt`,
`std.mem.print`, `std.mem.printSentinel`, `std.mem.PrintError`, `Allocator.print` and
`Allocator.printSentinel`.

**Why:** the removals are compile errors and will be caught. The five deprecated print functions are
the dangerous ones — silent deprecation aliases, the same category of staleness as `std.mem.indexOf`
(SKILL.md 2.3): the build stays green while the code reads a generation old.

**Check:** `std.fmt.Formatter`, `std.fmt.FormatOptions`, or `std.fmt.bufPrintZ` anywhere in the
diff, and any `std.fmt.bufPrint`, `bufPrintSentinel`, `BufPrintError`, `allocPrint` or
`allocPrintSentinel`. Only those last five still compile; the command after the migration table
finds them, and ZS-MIG-03 runs it in CI.

```zig
// verified — GOOD
const std = @import("std");
const Writer = std.Io.Writer;
test "printing to the heap or a buffer gives the same text, and Options pads" {
    const gpa = std.testing.allocator;

    const heap = try gpa.print("{s}-{d}", .{ "id", 7 });
    defer gpa.free(heap);
    try std.testing.expectEqualStrings("id-7", heap);

    var buffer: [16]u8 = undefined;
    const stack = try std.mem.print(&buffer, "{s}-{d}", .{ "id", 7 });
    try std.testing.expectEqualStrings("id-7", stack);

    const z = try std.mem.printSentinel(&buffer, "{d}", .{7}, 0);
    try std.testing.expectEqual(0, z[z.len]);

    // std.fmt.Options is the options struct; there is no FormatOptions.
    const options: std.fmt.Options = .{ .width = 5, .fill = '0', .alignment = .right };
    var w: Writer = .fixed(&buffer);
    try w.printInt(@as(u32, 42), 10, .lower, options);
    try std.testing.expectEqualStrings("00042", w.buffered());
}
```

### ZS-OUT-12 [M!] Use `std.mem.print`, not `gpa.print`, when a constant bounds the size

If the longest possible rendering can be derived from the argument types or from a named `_max`
constant, format into a fixed array with `std.mem.print`. Reach for `Allocator.print` (`gpa.print`)
only when the length genuinely depends on unbounded runtime data. (`bufPrint` and `allocPrint` are
deprecated aliases of these two.)

The example's `catch unreachable` is only legitimate because the constant one line up *is* the
proof, in the sense ZS-ERR-08 requires. Without a derived bound, handle `error.NoSpaceLeft`:
`std.mem.print` writes as much as fits and then fails, so the partial output must not be used. Note
also that `Io.Writer.Allocating` reports allocation failure as `error.WriteFailed`, whereas
`Allocator.print` maps it back to `error.OutOfMemory` for you (ZS-CONC-06).

*Relaxed form:* `gpa.print` is fine for one-shot, human-facing strings; keep `std.mem.print` for
anything on a hot path or inside a loop.

**Why:** this is the bounded-limits principle (ZS-ASSERT-19 and ZS-ASSERT-21) applied to formatting.
A derived bound removes an allocation, an error path, a `defer gpa.free` and one way to leak, and it
*states* the maximum length a reviewer needs.

**Check:** an `Allocator.print`/`printSentinel` call (`gpa.print(`), or the deprecated
`allocPrint`/`allocPrintSentinel`, whose format string contains only fixed-width integer, float,
`{t}`, or literal-length placeholders — no `{s}` over unbounded input. Its maximum is derivable, so
a `std.mem.print` and a named `_max` constant belong there instead. An allocating print inside a
loop body is the same finding with the cost multiplied.

```zig
// verified — GOOD
const std = @import("std");
/// Longest rendering of a shard label: the widest u16, counted at compile time.
const shard_label_max = std.fmt.count("shard-{d}", .{std.math.maxInt(u16)});

fn shardLabel(buffer: *[shard_label_max]u8, shard: u16) []const u8 {
    // The bound is derived from the type, so NoSpaceLeft is unreachable here
    // and the proof is the constant above.
    return std.mem.print(buffer, "shard-{d}", .{shard}) catch unreachable;
}

test "std.mem.print with a derived bound needs no allocator" {
    var buffer: [shard_label_max]u8 = undefined;
    try std.testing.expectEqualStrings("shard-65535", shardLabel(&buffer, 65535));
    try std.testing.expectEqualStrings("shard-0", shardLabel(&buffer, 0));
}
```

### ZS-OUT-13 [S] Use `comptimePrint` for compile-time strings and `count` for exact sizing

`comptimePrint(fmt, args)` returns a `*const [N:0]u8` whose length is comptime-known;
`count(fmt, args)` returns the byte length a `print` would produce, without writing it. Deviate when
the string is only used once at runtime; a comptime string costs binary size.

To count bytes produced by a *runtime* stream rather than a format call, use `Io.Writer.Discarding`,
whose total is `dw.fullCount()`.

**Why:** `comptimePrint` moves the formatting to compile time, and its result's length participates
in later comptime arithmetic — array sizes, `@compileError` messages, generated identifiers. `count`
is how you size a buffer for a rendering whose bound is not obvious from the types.

**Check:** a `std.mem.print` (or deprecated `bufPrint`) into an array whose length is a bare numeric
literal rather than a named constant derived by `comptimePrint`, `count`, or arithmetic over the
argument types. In the other direction: a `comptimePrint` whose result feeds exactly one runtime
`print`.

```zig
// verified — GOOD
const std = @import("std");
const assert = std.debug.assert;
test "comptimePrint gives a comptime-known string and count only measures" {
    const banner = std.fmt.comptimePrint("v{d}.{d}", .{ 0, 17 });
    comptime assert(banner.len == 5); // length is known at compile time
    try std.testing.expectEqualStrings("v0.17", banner);
    try std.testing.expectEqual(5, std.fmt.count("{d}", .{65535}));
}
```

### ZS-OUT-14 [M] Parse with `parseInt`/`parseFloat` and handle both failure modes by name

`std.fmt.parseInt(T, text, base)` fails with `error.InvalidCharacter` or `error.Overflow`;
`parseFloat(T, text)` fails with `error.InvalidCharacter`. Base `0` infers from a `0x`/`0o`/`0b`
prefix. This is the canonical boundary check from ZS-ASSERT-08: text arriving from outside the
process is validated with an error, never an assertion.

The destination type *is* the range check: `parseInt(u16, ...)` rejects `99999` for you, so choose
the narrowest type the field admits rather than parsing into `u64` and comparing afterwards.

**Why:** the two integer errors need different messages — one means "that is not a number", the
other means "that number is too big for this field" — and collapsing them into a single "bad input"
loses the only actionable half of the diagnostic.

**Check:** a `parseInt` whose failure is handled by one `catch` arm, a `catch unreachable`, or a
message that names neither `InvalidCharacter` nor `Overflow`. Also a `parseInt(u64, …)` or
`parseInt(usize, …)` followed by a hand-written range comparison, where a narrower destination type
would have done the check.

```zig
// verified — GOOD
const std = @import("std");
fn parsePort(text: []const u8) error{ InvalidCharacter, Overflow }!u16 {
    return std.fmt.parseInt(u16, text, 10);
}

test "parseInt reports both failure modes" {
    try std.testing.expectEqual(8080, try parsePort("8080"));
    try std.testing.expectError(error.InvalidCharacter, parsePort("80x"));
    try std.testing.expectError(error.Overflow, parsePort("99999"));
    try std.testing.expectEqual(1.5, try std.fmt.parseFloat(f64, "1.5"));
}
```

### ZS-OUT-15 [M] Round-trip every format you persist or transmit, in a test

For any rendering that will be written to disk, sent over a wire, or read back by another program,
write a test that formats a value and parses it back, and assert equality over a set of values that
includes the extremes.

That is every format you cannot change later: an on-disk record, a wire protocol, a log format
tooling consumes, anything with a version number. Output only a person reads instead gets an
`std.testing.expectFmt` test of the exact expected string for at least the boundary values, which
catches the same class of regression without requiring a parser.

In the example, `RecordId.text_max` is counted by `std.fmt.count` over the widest values, not by
hand — the ZS-OUT-12 and ZS-OUT-13 discipline again. A `std.testing.Smith` fuzz target over the same
pair is the natural next step (ZS-TEST-25).

**Why:** this is ZS-ASSERT-15 — check a property on both code paths — applied to serialization, and
the cheapest defense against the ZS-OUT-01 failure mode: a `{}` that should have been `{f}` changes
the output, and the round-trip test notices.

**Check:** a type declaring both `format` and a `parse`/`decode`/`fromBytes` function, with no test
whose body calls one on the output of the other. Also any diff that edits a `format` method of a
persisted type and adds no test.

```zig
// verified — GOOD
const std = @import("std");
const Writer = std.Io.Writer;
const RecordId = struct {
    epoch: u32,
    index: u32,

    pub fn format(id: RecordId, w: *Writer) Writer.Error!void {
        try w.print("{d}:{d}", .{ id.epoch, id.index });
    }

    pub const ParseError = error{InvalidFormat} || std.fmt.ParseIntError;

    pub fn parse(text: []const u8) ParseError!RecordId {
        const epoch, const index = std.mem.cutScalar(u8, text, ':') orelse {
            return error.InvalidFormat;
        };
        return .{
            .epoch = try std.fmt.parseInt(u32, epoch, 10),
            .index = try std.fmt.parseInt(u32, index, 10),
        };
    }

    /// The longest rendering: two of the widest u32 around a colon.
    const text_max = std.fmt.count("{d}:{d}", .{ std.math.maxInt(u32), std.math.maxInt(u32) });
};

test "format and parse are checked against each other" {
    var buffer: [RecordId.text_max]u8 = undefined;
    for ([_]RecordId{
        .{ .epoch = 0, .index = 0 },
        .{ .epoch = 1, .index = 4_294_967_295 },
    }) |id| {
        const text = try std.mem.print(&buffer, "{f}", .{id});
        try std.testing.expectEqual(id, try RecordId.parse(text));
    }
}
```

## Where the bytes go

### ZS-OUT-16 [M] Never use `std.debug.print` for program output; it is a debugging tool

Its own doc comment describes it as "a low-level debugging primitive that bypasses the `Io`
interface": it formats through a 64-byte stack buffer that is flushed on every call, writes with the
most basic syscalls available, does not switch threads or stacks, and `catch return`s every error.
Each kind of byte has one destination:

| Kind | Destination | Never |
|---|---|---|
| Program output — what the program exists to produce | a `*Io.Writer` the caller handed you, then `flush()` (ZS-OUT-18) | `std.debug.print`, `std.log` |
| Diagnostics — progress, warnings, "what is it doing" | `std.log`, scoped in a library (ZS-OUT-23) | `std.debug.print` |
| Temporary debugging you will delete before committing | `std.debug.print` | leaving it in a commit |

The same ban covers raw stderr writes. `std.log` takes the stderr lock and so interleaves correctly
with panics and `std.Progress`; reaching stderr outside it or `io.lockStderr` (ZS-OUT-17)
interleaves your bytes with a `std.Progress` redraw or a panic trace. In a **library** all three of
`std.debug.print`, `std.debug.lockStderr`, and unscoped `std.log.*` are defects — a library does not
own the process's stderr policy (ZS-OUT-19).

**Why:** it writes to stderr, so `prog > out.txt` leaves an empty file and a terminal full of
results; it cannot be substituted in a test, is one syscall per call, and bypasses the `Io` you were
handed, so under an evented backend it is the one write that does not cooperate with the scheduler.

**Check:** any `std.debug.print` surviving in a diff **outside a `test` block**. In library and
application code there is no legitimate committed use: if the line is worth keeping it is
`std.log.debug`, and if it is not, delete it. Tests are the one exception — a failure diagnostic on
an `errdefer` line is required there by ZS-TEST-10, because a test binary's stderr is captured by
the build runner and `std.log` would not be attributed to the failing test.

```zig
// fragment — BAD: program output on the diagnostic channel
std.debug.print("processed {d} rows\n", .{n});
```

```zig
// fragment — GOOD
try stdout.print("processed {d} rows\n", .{n});   // output
std.log.debug("row cursor now {d}", .{cursor});   // diagnostic
```

### ZS-OUT-17 [M] Write application stderr through `io.lockStderr`

`io.lockStderr(&buffer, null)` returns a `LockedStderr` with a `file_writer` field;
`io.unlockStderr()` releases it and flushes.

**Why:** `std.log`, the panic handler, and `std.Progress` all take the same lock. Writing to stderr
outside it interleaves your bytes with a progress bar's escape sequences or a panic trace.
`std.debug.lockStderr` is the `Io`-bypassing variant reserved for debugging.

**Check:** any write reaching `Io.File.stderr()` that is not inside an `io.lockStderr` /
`io.unlockStderr` pair, and any `lockStderr` whose `defer io.unlockStderr()` is not on the very next
line (ZS-ERR-10).

```zig
// fragment — GOOD
var stderr_buffer: [stderr_buffer_max]u8 = undefined;
const locked = try io.lockStderr(&stderr_buffer, null);
defer io.unlockStderr(); // unlockStderr flushes; no manual flush needed
try locked.file_writer.interface.writeAll("done\n");
```

### ZS-OUT-18 [M] Flush every buffered writer before it goes out of scope

`Io.Writer` buffers into a caller-supplied `[]u8`. Data sitting in that buffer when the writer dies
is silently discarded — no error, no diagnostic, exit code 0.

Prefer `try w.flush()` as a real statement over `defer w.flush() catch {}`: the deferred form
swallows `error.WriteFailed`, which is exactly the full disk you needed to know about. A zero-length
buffer (`&.{}`) means unbuffered and makes `flush` a no-op — use it deliberately, never by accident.

On stdout, one such failure is none: a reader that closes the pipe early, as `tool | head` does, has
what it asked for, so `error.BrokenPipe` ends the run quietly. `std` ignores `SIGPIPE`, so the write
fails where the signal would have ended the process, and a `main` that returns the error prints a
trace.

**Why:** it is the commonest bug in new code. The program below compiles cleanly, runs cleanly,
exits 0, and prints nothing.

**Check:** for every `writerStreaming(`, `.writer(io,`, or `Io.File.Writer.init(` in a diff, a
`flush()` on every success path leaving that scope. Also any `defer w.flush() catch {}`, and any
`return` between the last `print`/`writeAll` and the `flush`; and anything on stderr from
`tool | head -1`.

```zig
// fragment — BAD: compiles, runs, exits 0, prints NOTHING
pub fn main(init: std.process.Init) !void {
    const io = init.io;
    var buffer: [stdout_buffer_max]u8 = undefined;
    var fw = std.Io.File.stdout().writerStreaming(io, &buffer);
    try fw.interface.print("this line is silently lost\n", .{});
}
```

```zig
// verified — GOOD
const std = @import("std");
const Io = std.Io;

/// Bytes of output held before they reach stdout.
const stdout_buffer_max = 4096;

pub fn main(init: std.process.Init) !void {
    var buffer: [stdout_buffer_max]u8 = undefined;
    var fw = Io.File.stdout().writerStreaming(init.io, &buffer);
    // The concrete error is on the file's writer (ZS-CONC-07).
    writeRows(&fw.interface) catch |err| switch (fw.err orelse err) {
        error.BrokenPipe => {},
        else => |cause| return cause,
    };
}

fn writeRows(stdout: *Io.Writer) Io.Writer.Error!void {
    for (0..3) |row| try stdout.print("row {d}\n", .{row});
    try stdout.flush(); // last statement of the writer's lifetime
}
```

### ZS-OUT-19 [M] Never end the process or print from a library

A reusable module returns errors. This governs *operating* errors: a library must never convert a
recoverable condition into a process abort. `@panic`, `std.process.exit`, `std.process.fatal`,
`std.debug.print`, and writing to stderr are all reserved for the application's top level (`main`)
or for `build.zig`. Output follows the same split: a library renders into the caller's
`w: *Io.Writer`, returning `Io.Writer.Error!void`, or returns an owned `[]u8` the caller frees. It
never opens stdout, and never decides where its output goes.

It does **not** govern assertions. A violated internal invariant has exactly one correct response in
any code, library or not, so `assert` and a project-local always-on `assertAlways` (ZS-ASSERT-04)
are legal in a library — including in allocators and crypto, which are libraries by construction.
The optimize mode is the consumer's to choose (ZS-ASSERT-04).

**Why:** a library does not know whether its caller can recover. Aborting the process removes the
caller's ability to retry, degrade, or report, and makes the library untestable — a test cannot
assert on a process that has already exited.

**Check:** `rg -n '@panic\(|process\.(exit|fatal)\(|debug\.print\(|\.std(out|err)\(\)' -g '*.zig'` —
each hit in a file that is neither `main.zig` nor `build.zig` is the finding; `assert(`,
`unreachable` and `assertAlways(` are not hits. The milder form is a `pub fn` that renders a value
and returns `void` without taking a `w: *Io.Writer`.

```zig
// fragment — BAD
pub fn parse(gpa: Allocator, text: []const u8) Ast {
    return parseInner(gpa, text) catch @panic("bad input"); // Caller had a fallback. Too late.
}
```

```zig
// verified — GOOD
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    if (args.len < 2) std.process.fatal("usage: {s} <count>", .{args[0]});

    const count = std.fmt.parseInt(u32, args[1], 10) catch |err| switch (err) {
        error.InvalidCharacter => std.process.fatal("'{s}' is not a number", .{args[1]}),
        error.Overflow => std.process.fatal("'{s}' does not fit in a u32", .{args[1]}),
    };
    _ = count;
}
```

### ZS-OUT-20 [M] Decide color with `Io.Terminal`, not with your own `isatty` check

`Io.Terminal` is `{ writer: *Io.Writer, mode: Mode }`, and `t.setColor(color)` emits through it. For
stderr, `io.lockStderr(&buffer, null)` has already chosen the mode, from the handle and from
`NO_COLOR` and `CLICOLOR_FORCE` in the process environment: take `locked.terminal()`. For any other
file, build the mode with `Io.Terminal.Mode.detect(io, file, NO_COLOR, CLICOLOR_FORCE)`, where the
two `bool`s mean "the environment variable is present and non-empty" — read them from
`init.environ_map`. `detect` calls `file.enableAnsiEscapeCodes`, which on Windows mutates console
mode. `Mode` is `union(enum) { no_color, escape_codes, windows_api }`, so `.no_color` makes
`setColor` a no-op and the same code path serves a pipe.

A format whose color is part of the data rather than a presentation choice is outside this rule; say
so in a comment.

**Why:** the mode folds four decisions into one value — is the handle a terminal, can ANSI escapes
be *enabled* on it, does `NO_COLOR` forbid color, does `CLICOLOR_FORCE` demand it anyway — and
hand-rolling them gets the Windows console path and the `NO_COLOR` convention wrong.

**Check:** any `isatty`, `std.io.tty`, or hard-coded `"\x1b[31m"` in a diff; reading `NO_COLOR`
without also honoring `CLICOLOR_FORCE`; and a `Mode.detect` on stderr, whose lock already holds the
mode.

```zig
// verified — GOOD
const std = @import("std");
test "color goes through the terminal that locking stderr detected" {
    const io = std.testing.io;
    var buffer: [64]u8 = undefined;
    // The lock detected the mode, honoring NO_COLOR and CLICOLOR_FORCE.
    const locked = try io.lockStderr(&buffer, null);
    defer io.unlockStderr();
    const t = locked.terminal();
    try t.setColor(.red);
    try t.setColor(.reset);
}
```

### ZS-OUT-21 [M] Pick the failure channel by who needs to read it

Three mechanisms, one decision:

| Situation | Mechanism | What the user sees |
|---|---|---|
| Bad arguments, missing input, unusable environment — the user must fix something | `std.process.fatal(fmt, args)` | one line on stderr, exit code 1 |
| Something went wrong and the program continues | `std.log.err(fmt, args)` | one line on stderr, exit code unchanged |
| A bug, or a failure whose *origin* is the diagnostic | `return err` from `main` | `error: Name` plus the error return trace, which exists only in `debug` and `safe` (ZS-ERR-16): a `fast` build prints the bare `error: Name` |

`std.process.fatal(comptime format: []const u8, format_arguments: anytype) noreturn` is
`std.log.err(format, format_arguments); exit(1);`, so it honors the application's `logFn` and the
same stderr lock, unlike a hand-rolled `stderr.print` + `exit`. TigerBeetle's `fatal`, with a
leading `reason` enum, is a project-local helper. The example's `fatal` prints
`error: 'abc' is not a number` and exits 1 with stdout empty; its `return error.UnluckyCount` prints
the error name *and* the `return` site with source lines.

**Why:** a stack trace is a message to *you*; a sentence is a message to the *user*. A CLI that
dumps an error return trace because someone typed a non-numeric port is unusable, and a service that
swallows a corrupt-state error into one line has thrown away the only record of its origin.

**Check:** a `main` that propagates a raw error out of argument parsing or environment lookup — the
user gets a stack trace for a typo. Conversely, a `std.process.fatal` whose message describes an
internal invariant rather than something the user can fix. And any hand-rolled `stderr.print(...)`
followed by `std.process.exit(1)`, which bypasses the application's `logFn`.

```zig
// verified — GOOD: a complete CLI failure surface
const std = @import("std");
pub fn main(init: std.process.Init) !void {
    const arena = init.arena.allocator();
    const args = try init.minimal.args.toSlice(arena);
    if (args.len < 2) std.process.fatal("usage: {s} <count>", .{args[0]});

    const count = std.fmt.parseInt(u32, args[1], 10) catch |err| switch (err) {
        error.InvalidCharacter => std.process.fatal("'{s}' is not a number", .{args[1]}),
        error.Overflow => std.process.fatal("'{s}' does not fit in a u32", .{args[1]}),
    };
    if (count == 13) return error.UnluckyCount; // a bug: let the trace speak
}
```

### ZS-OUT-22 [M] Exit non-zero on failure, with a code of its own for each class a caller must tell apart

`std.process.fatal` and a `main` that returns an error both exit `1`, and where nobody needs more
than that, `1` is the whole contract. When a script must tell one failure from another, a bad
argument from a failed run or no match from an error, `main` returns `u8` and returns one named
constant per class: `0` for success, `1` for a failure of the run, `2` for a usage error. Document
the codes in the usage text.

**Why:** a script branches on the exit code and cannot branch on prose. With only `1`, a usage
mistake, a missing input and a bug are the same status, and a script cannot retry the first and
report the last.

**Check:** a program whose callers branch on its status and that still reaches `fatal` or
`std.process.exit(1)` for a usage error is the finding; so is a code that is a bare number.

```zig
// verified — GOOD
const std = @import("std");

/// What a run returns to the shell; each class a script must tell apart has its own value.
const Status = enum(u8) {
    ok = 0,
    failed = 1,
    usage = 2,
    no_match = 3,
};

pub fn main(init: std.process.Init) !u8 {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    if (args.len < 2) {
        std.log.err("usage: {s} <count>", .{args[0]});
        return @backingInt(Status.usage);
    }
    const count = std.fmt.parseInt(u32, args[1], 10) catch |err| {
        switch (err) {
            error.InvalidCharacter => std.log.err("'{s}' is not a number", .{args[1]}),
            error.Overflow => std.log.err("'{s}' does not fit in a u32", .{args[1]}),
        }
        return @backingInt(Status.usage);
    };
    if (count == 0) return @backingInt(Status.no_match);
    return @backingInt(Status.ok);
}
```

## Logging

### ZS-OUT-23 [M] Log from a library through a scoped `std.log` namespace

`const log = std.log.scoped(.mylib);` at the top of the file, then `log.warn(…)`. One scope per
module, named for the module. std itself logs rarely: the bar is high. Program *output* is not
logging (ZS-OUT-16).

**Why:** `std.log` routes through `std.options.logFn`, so the *application* decides format,
destination, filtering, and whether a library is audible at all. `log_scope_levels` filters by scope
(ZS-OUT-24); an unscoped log lands in `.default` and cannot be silenced alone.

**Check:** in a library file, `std.log.warn(` / `std.log.err(` used directly instead of through a
file-level `scoped` alias.

```zig
// verified — GOOD
const std = @import("std");
const log = std.log.scoped(.mylib);

pub fn parseHeader(bytes: []const u8) error{Truncated}!u32 {
    if (bytes.len < 4) {
        log.debug("header truncated: {d} bytes", .{bytes.len});
        return error.Truncated;
    }
    return std.mem.readInt(u32, bytes[0..4], .little);
}
```

### ZS-OUT-24 [M] Use std's four log levels, configured from the root file

`std.log.Level` is `{ err, warn, info, debug }`, documented as: `err` — something has gone wrong;
`warn` — uncertain whether something has gone wrong, but worth investigating; `info` — general
state; `debug` — only useful when debugging. `std.log.default_level` is `.debug` in `debug` builds
and `.info` in `safe`, `fast` and `small` builds; in tests, `std.testing.log_level` defaults to
`.warn`. Log *or* return an error, not both, unless you are adding context and re-propagating
(ZS-ERR-06).

**Why:** levels are a filter, not a severity vocabulary you get to redefine. If your library logs at
`err` for a condition it also returns as an error, the application sees it twice and cannot suppress
either copy independently.

**Check:** a `log.err(` on a path that also `return`s an error from the same function — pick one.
And a `pub const std_options` declared anywhere other than the root source file, where it is
silently inert.

```zig
// fragment — GOOD: in the root source file
pub const std_options: std.Options = .{
    .log_level = .info,
    .log_scope_levels = &.{
        .{ .scope = .mylib, .level = .debug },
    },
};
```

### ZS-OUT-25 [S] Override `std.options.logFn` for timestamps or a sink; it is the only route

`std.log.defaultLog` writes `level(scope): message` to stderr with color and nothing else — no
timestamp, no key/value structure, no destination choice. Overriding `logFn` in the root source file
is the whole extension mechanism; keep `defaultLog` whenever stderr text is enough, since a custom
`logFn` is infrastructure to maintain. Its signature, the `logFn` field of `std.Options` shown first
below, decides what the body may do. It receives **no `Io`**, so it cannot await, cannot do async
I/O, and must not call anything that suspends: it takes `std.debug.lockStderr`, the `Io`-bypassing
variant, where code holding an `Io` takes `io.lockStderr` (ZS-OUT-17). Its first three parameters
are `comptime`, so level, scope, and the format string cost nothing at runtime and can be
concatenated into a prefix at compile time. And it is one global function, so filtering by scope
belongs in `std_options.log_scope_levels` (ZS-OUT-24), not in an `if` chain in the body.

Taking the lock is not optional: `std.log`, the panic handler, and `std.Progress` all serialize on
it, and `lockStderr` clears any progress bar before you write (`LockedStderr.clear`). `unlockStderr`
flushes, so the writer needs no separate `flush`. For a file sink, open the file once at startup and
hold it in a global the `logFn` reads — it cannot open one itself without an `Io`, and it must not
fail.

**Why:** writing to stderr outside the lock interleaves log lines with progress escape sequences and
panic traces, and a `logFn` that suspends or fails has nobody to report to: its signature gives it
no `Io` and no error union.

**Check:** inside a `logFn` body: a write to stderr not obtained from `std.debug.lockStderr`, a
missing `defer std.debug.unlockStderr()`, any `io.` call or other operation that can suspend, a file
open, a `try`, or a `catch unreachable`. Also an `if` chain on `scope` inside the body, which
belongs in `std_options.log_scope_levels`.

```zig
// fragment
logFn: fn (
    comptime message_level: log.Level,
    comptime scope: @EnumLiteral(),
    comptime format: []const u8,
    args: anytype,
) void = log.defaultLog,
```

```zig
// verified — GOOD: prints "info default: starting 1"
const std = @import("std");
/// Bytes of a log line held before they reach stderr.
const log_buffer_max = 512;
pub const std_options: std.Options = .{
    .log_level = .debug,
    .logFn = logWithPrefix,
};

fn logWithPrefix(
    comptime level: std.log.Level,
    comptime scope: @EnumLiteral(),
    comptime format: []const u8,
    args: anytype,
) void {
    // No `Io` is available here, so use the debug-level stderr lock. It is the
    // same mutex `std.Progress` and the panic handler take.
    var buffer: [log_buffer_max]u8 = undefined;
    const stderr = std.debug.lockStderr(&buffer);
    defer std.debug.unlockStderr();

    const w = &stderr.file_writer.interface;
    w.print("{t} {t}: ", .{ level, scope }) catch return;
    w.print(format ++ "\n", args) catch return;
}
```
