# agent-skill

Engineering standards for Python, Rust, Bevy and Zig, as skills a coding agent loads when the work
calls for one. Each targets one release of its language or engine, and tells the agent what good
code on that release looks like: which spellings are gone, which still compile and mean something
else, and which design to choose where the language leaves the choice open.

A standard is a set of rules. Each says what to do, why, and how to check that it was done, and most
show it. This one is `rust-style`'s:

````markdown
### RS-ERR-08 [M] Never throw away an error's information

`map_err(|_| MyError::Io)` discards the `io::Error` and the operating system's message with it.

**Why:** the discarded message is usually the entire diagnostic. "Io error" tells the user nothing;
"Permission denied (os error 13)" tells them exactly what to do. Once the information is dropped at
one layer, no amount of reporting machinery downstream can recover it.

**Check:** `rg -n -F 'map_err(|_|' -g '*.rs'` lists every erased error; each that is not a
deliberate, commented decision is the finding, and so is an `.ok()` on a `Result` whose error is not
itself logged.

```rust
// fragment — BAD
.map_err(|_| Error::Io)?
```

```rust
// fragment — GOOD: the variant keeps the `io::Error` as its source
.map_err(Error::Io)?
```
````

The tag is the rule's tier: `[M]` is mandatory, `[M!]` mandatory in libraries and high-reliability
code, and `[S]` a default that a comment may depart from. An example marked `verified` is compiled,
and its tests run, on the release the standard targets.

## The standards

| Skill | Covers |
|---|---|
| `python-style` | Python packages, modules, scripts and tests, with the `ruff`, `ty` and CI configuration it ships |
| `rust-style` | Rust crates, traits, async tasks, `unsafe`, `Cargo.toml` and `clippy` |
| `bevy-style` | Bevy plugins, systems, queries, schedules and state: a delta on `rust-style`, read with it |
| `zig-style` | Zig code, error sets, allocators, tests, `build.zig` and `build.zig.zon` |

## Installing

The four ship as one plugin, `style-standards`. In Claude Code:

```
/plugin install style-standards --marketplace kiritantakechi/agent-skill
```

In Antigravity:

```
agy plugin install https://github.com/kiritantakechi/agent-skill/tree/main/plugins/style-standards
```

Each skill then loads on its own when the work matches its description, or by name, as
`/style-standards:python-style`. A host that takes a skill as an upload takes the `.skill` or `.zip`
attached to each [release](https://github.com/kiritantakechi/agent-skill/releases); `bevy-style`
needs `rust-style` beside it.

## The rest of the repository

Beside the standards is the harness that holds them to their word. It compiles the examples, runs
each rule's check over them, and holds all four standards to one shape and to one abstract standard,
which states once each concept they share.

- [CHANGELOG.md](CHANGELOG.md): what each version changed for whoever follows the standards.
- [CONTRIBUTING.md](CONTRIBUTING.md): the commands, the layout, changing a rule and releasing it.
- [How a standard is written](docs/standards.md): the shape of a skill, a chapter and a rule, and
  the abstract standard.
- [How the harness holds the standards](docs/harness.md): what each check catches and why, and how
  examples are formatted and rules renumbered.

The license is [MIT](LICENSE).
