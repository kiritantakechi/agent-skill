# Style Standards

Engineering standards for Python, Rust, Bevy and Zig, as agent skills. Each rule states a tier, a
reason and a check, and an example marked `verified` is compiled, and its tests run, on the release
the standard targets. Each skill's description names that release.

## Skills

- `python-style`: Python packages, modules, scripts and tests, with the `ruff`, `ty` and CI
  configuration the standard ships.
- `rust-style`: Rust crates, traits, async tasks, `unsafe`, `Cargo.toml` and `clippy`.
- `bevy-style`: Bevy plugins, systems, queries, schedules and state. It extends `rust-style`, and is
  read with it.
- `zig-style`: Zig code, error sets, allocators, tests, `build.zig` and `build.zig.zon`.

A skill loads on its own when the work matches its description, or by name, as
`/style-standards:rust-style` and the rest.

## Install

In Claude Code:

```
/plugin install style-standards --marketplace kiritantakechi/agent-skill
```

In Antigravity:

```
agy plugin install https://github.com/kiritantakechi/agent-skill/tree/main/plugins/style-standards
```

## Source

The standards, and the harness that verifies them, are kept at
[kiritantakechi/agent-skill](https://github.com/kiritantakechi/agent-skill), under the MIT license.
