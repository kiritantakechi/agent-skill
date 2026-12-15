# Cargo: Features, Version Pinning, Lints, CI

Scope: the manifest of a project that depends on Bevy — which features to turn on, how tightly to
pin the engine, which of the other standard's lints have to be relaxed and why, and what CI runs.
Everything general about manifests, features, semver and CI is unchanged and lives in the other
standard; this chapter is the Bevy delta.

## Contents

- **The dependency**
  - BV-BUILD-01 [M] Depend on the `bevy` facade, not on its subcrates
  - BV-BUILD-02 [M] Start from a feature collection
  - BV-BUILD-03 [M] Hand-pick features only against a recorded measurement
  - BV-BUILD-04 [M] Pin Bevy exactly in a binary and with a caret in a library
  - BV-BUILD-05 [M] Keep every ecosystem crate on one Bevy version
  - BV-BUILD-06 [S] Check a plugin crate's compatibility table before adding it

- **Profiles**
  - BV-BUILD-07 [M] Compile dependencies optimised in the dev profile
  - BV-BUILD-08 [S] Keep `dynamic_linking` off the committed manifest
  - BV-BUILD-09 [M] Keep `overflow-checks` on in release where release must match debug
  - BV-BUILD-10 [M] Keep tracing and dev tooling behind off-by-default features
  - BV-BUILD-11 [S] Take the overlays from `bevy_dev_tools`, behind the feature BV-BUILD-10 asks for

- **Lints**
  - BV-BUILD-12 [M] Relax `elided_lifetimes_in_paths` and `needless_pass_by_value`, and nothing else

- **CI**
  - BV-BUILD-13 [M] Build the feature set you ship
  - BV-BUILD-14 [S] Build the wasm target if the game ships to the web

- Decided by tools

---

## The dependency

### BV-BUILD-01 [M] Depend on the `bevy` facade, not on its subcrates

`bevy = { version = …, features = […] }`. Not a list of `bevy_ecs`, `bevy_render`, `bevy_ui`. A
crate that needs one subcrate and no engine should not depend on Bevy at all (BV-ARCH-06).

**Why:** the facade's feature graph is what upstream tests and documents, and the subcrate split
moves every release: 0.20 split `bevy_shape` and `bevy_curve` out of `bevy_math` and added
`bevy_extract`. A manifest naming subcrates is rewritten for each such move; the facade's is not.

**Check:** `rg -n -g '*.toml' '^bevy_'` finds a dependency named for a Bevy crate; each hit is
either a third-party plugin crate or a subcrate dependency that needs a reason.

### BV-BUILD-02 [M] Start from a feature collection

Departs from RS-BUILD-21. `default-features = false` plus `features = ["2d"]`, `["3d", "ui"]`, or
the mid-level `2d_api` / `default_app` / `default_platform` where the backends are not wanted. Not
thirty individual names — and not a collection *without* `default-features = false`, which selects
nothing: `default` is already `["2d", "3d", "ui", "audio"]`.

**Why:** hand-maintained lists rot: a feature is renamed (`animation` became `gltf_animation`) or a
new one becomes necessary, and the manifest keeps compiling while enabling something other than what
it says. Bevy 0.20 has 177 features, and nobody re-reads that list every release.

**Check:** is `default-features = false` there? Without it the list is decoration. Then count the
entries: past about six, they are describing a collection that already exists. `assets/Cargo.toml`
is a workspace manifest with the collection already chosen.

### BV-BUILD-03 [M] Hand-pick features only against a recorded measurement

A hand-picked list is allowed when there is a build-time, binary-size or dependency-count target,
the measurement is in the manifest as a comment, and each feature says why it is there.

**Why:** the trade is usually smaller than it feels, and the number is the only thing that tells a
list worth its upkeep — a re-read every release — from one that is not. Without it the list is an
assumption defended forever; with it, the next release can re-measure and decide again.

**Check:** does the manifest state the number the list buys, and the Bevy version it was taken on?
If not, switch to a collection until someone measures.

```toml
# fragment — a hand-picked list that has earned itself, with the number in it
[dependencies]
# 335 packages here against 364 with the `2d` collection, resolved for Linux
# against 0.20.1 (`cargo tree -e normal --prefix none --no-dedupe | sort -u`).
# Those 29 are the whole of what this list buys, the number the next person needs
# to decide whether to keep maintaining it. Each entry says why; anything
# unexplained goes back to the collection.
bevy = { version = "=0.20.1", default-features = false, features = [
    "std",                 # no_std Bevy exists and this game is not it
    "async_executor",      # the task-pool executor; implied by default_app, which we skip
    "reflect_auto_register", # derived `Reflect` types register themselves (BV-ECS-12)
    "multi_threaded",      # parallel executor and pipelined rendering
    "bevy_log",            # without it the engine is silent, including render-init failures
    "bevy_asset",          # bevy_image requires it; not optional in practice
    "bevy_winit",          # window and event loop
    "bevy_sprite_render",  # the load-bearing one: pulls the whole 2-D pipeline
    "bevy_text",           # Text2d, for the on-screen readouts
    "default_font",        # embeds a font so Text2d needs no asset file
    "keyboard",            # bevy_input's device modules are opt-in
    "mouse",               # ditto; without these KeyCode does not exist
    "png",                 # the only image format this game ships
    "x11",                 # inert on macOS and Windows, required on Linux
    "wayland",
] }
```

### BV-BUILD-04 [M] Pin Bevy exactly in a binary and with a caret in a library

Departs from RS-BUILD-20. A game binary writes `bevy = "=0.20.1"`. A crate other people depend on
writes `bevy = "0.20"`, as RS-BUILD-20 asks of every library.

**Why:** a caret on `0.20` already stops at the minor, so the pin holds only the patch: without it,
a `cargo update` for any other crate moves Bevy and every `bevy_*` crate at once. In a library the
pin forbids every other patch downstream, and two libraries pinned to different patches cannot meet.

**Check:** is the crate a `[[bin]]` or a `[lib]` others depend on? Exact pin for the first, caret
for the second, and the reason for the pin as a comment beside it.

### BV-BUILD-05 [M] Keep every ecosystem crate on one Bevy version

`cargo tree --duplicates` shows nothing named `bevy`. Two versions in the tree are two engines.

**Why:** the crates are named the same and the types are not: a `Handle<Image>` from one Bevy does
not satisfy a parameter expecting the other's, and the error shows two identical type names and no
explanation. It also doubles the compile time of the largest dependency in the project.

**Check:** run `cargo tree --duplicates | grep bevy` in CI. Any output fails the build.

### BV-BUILD-06 [S] Check a plugin crate's compatibility table before adding it

Most Bevy ecosystem crates publish a table of which of their versions works with which Bevy. Read it
before adding the dependency, not after the type errors.

**Why:** the ecosystem lags the engine by weeks to months, and a crate that has not caught up
resolves, compiles its own half, and fails with BV-BUILD-05's duplicate-version errors. Reading the
table first turns that into a decision about whether to wait.

**Check:** for each Bevy plugin dependency, is the version the one its table names for this engine
version?

## Profiles

### BV-BUILD-07 [M] Compile dependencies optimised in the dev profile

Departs from RS-BUILD-42. `[profile.dev.package."*"] opt-level = 3`, with the game's own crates left
at the dev default, whether or not the tests are slow.

**Why:** an unoptimised Bevy is slow enough that frame rate stops being a signal about the game, and
the engine is compiled once and cached, so the cost is paid on the first build only. The game's own
crates stay unoptimised so the edit-compile-run loop stays fast, the point of the dev profile.

**Check:** does the workspace manifest have the `[profile.dev.package."*"]` block? Without it,
everything anyone says about the game's performance in development is about the wrong build.

### BV-BUILD-08 [S] Keep `dynamic_linking` off the committed manifest

`bevy/dynamic_linking` cuts link time substantially and produces a binary that will not run on
another machine. Turn it on with `--features bevy/dynamic_linking` on the command line.

**Why:** the feature makes the binary depend on a shared object beside it, so a CI artefact built
with it is broken in a way that shows only when somebody runs it elsewhere. As a command-line flag
it is a developer's local choice; in the manifest it is everybody's.

**Check:** `rg -n -g '*.toml' 'dynamic_linking'` finds it in a committed manifest; it belongs in a
shell alias or a `.cargo/config.toml` that is not committed.

### BV-BUILD-09 [M] Keep `overflow-checks` on in release where release must match debug

Departs from RS-BUILD-40. `[profile.release] overflow-checks = true` for any game with replays,
rollback, lockstep networking or golden test vectors, with no measurement asked for. The trap is a
panic, so it needs BV-ERR-05's shipped handler, which resumes a panic: a handler that only logs
catches the trap and runs the next frame.

**Why:** integer overflow panics in debug and wraps in release, so the two builds compute different
numbers — a replay recorded in development desynchronises on a player's machine, invisibly to every
test. The cost, a check on integer arithmetic, is far below the cost of the desync.

**Check:** does the game record or transmit anything that another run has to reproduce? If so, the
line is mandatory.

### BV-BUILD-10 [M] Keep tracing and dev tooling behind off-by-default features

`bevy/trace`, `bevy/detailed_trace`, the remote protocol, an in-game inspector and a debug overlay
all go behind a feature that is off by default.

**Why:** each costs something a player should not pay: `detailed_trace` instruments the hot loops,
and the remote protocol opens a TCP listener on localhost. Off by default also makes the shipped
configuration the one built by accident, which is the right way round.

**Check:** read the default feature list. Anything whose name mentions trace, debug, remote,
inspector or editor is on by default and should not be.

### BV-BUILD-11 [S] Take the overlays from `bevy_dev_tools`, behind the feature BV-BUILD-10 asks for

`DiagnosticsOverlayPlugin`, `FpsOverlayPlugin` and `RenderDebugOverlayPlugin` all live in
`bevy_dev_tools`. Name its feature alongside the collection, inside the dev feature — never in the
default list. A feature named *beside* a collection keeps the collection's guarantee and is not the
hand-picked list BV-BUILD-03 governs; the same shape serves any feature outside the collections,
`bevy_settings` among them (BV-STATE-09).

The `render_dev_tools` feature, which bevy's `dev` collection includes, puts
`RenderDebugOverlayPlugin` into `DefaultPlugins`, disabled at runtime by default and with its keys
in `RenderDebugOverlayKeybindings`. With that feature on, do not add the plugin by hand: it would be
added twice, and `add_plugins` panics (BV-ARCH-12).

**Why:** a hand-written FPS counter is a `Text` entity, a system, a `Diagnostics` lookup and a
format string that goes stale, and the engine ships all four. `bevy_dev_tools` is in none of the
collections a build starts from — `2d`, `3d`, `ui`, any `*_api` — so BV-BUILD-02 does not reach it.

**Check:** read the default feature list, then the dev one. `bevy_dev_tools` in the first is an
overlay shipped to players; a game that renders it in a release build has answered this rule by
accident. Where either list reaches `render_dev_tools`, `rg -n 'RenderDebugOverlayPlugin' src/`
finds the hand add that duplicates it.

```toml
# fragment — the manifest shape, not a whole file
[dependencies]
bevy = { version = "=0.20.1", default-features = false, features = ["2d", "ui", "audio"] }

[features]
default = []
# Named beside the collection, never inside it. `cargo run --features dev`
# turns the overlay on; a release build cannot reach it (BV-BUILD-10).
dev = ["bevy/bevy_dev_tools", "bevy/bevy_ui_debug"]
```

## Lints

### BV-BUILD-12 [M] Relax `elided_lifetimes_in_paths` and `needless_pass_by_value`, and nothing else

Departs from RS-BUILD-24. Of `rust-style`'s lint table, two entries are `allow` here, each with a
comment saying which kind of divergence it is. `elided_lifetimes_in_paths` fires on every system
parameter, because each carries the world and state lifetimes — fourteen warnings in one five-system
plugin — and its compliant form, `Query<'_, '_, &mut Shield>` or `Res<'_, Time>`, compiles and buys
two apostrophes: a noise judgement. `clippy::needless_pass_by_value` fires on every `Res<T>` a
system does not consume, and its suggestion, `&Res<'_, T>`, is not a `SystemParam`, so following it
is `E0277` at `add_systems`: an impossibility. A third allow states what these two state — the Bevy
API that forces it, the count, and whether a compliant form exists — and `type_complexity` and
`too_many_arguments`, which upstream Bevy allows, have one each (BV-ECS-19, BV-SCHED-10), so they
stay on.

**Why:** an allow list starts with an entry copied from upstream "because Bevy" and dies one
plausible entry at a time: `redundant_clone`, `float_cmp` and `expect_used` are each allowed for
Bevy somewhere, and none of them has anything to do with it.

**Check:** the `allow` entries beyond rust-style's own are these two, each with its comment; for any
other, name the Bevy API that forces it — if the answer is the game's own code, it is a defect.

## CI

### BV-BUILD-13 [M] Build the feature set you ship

If the release build uses `default-features = false` and a list, CI builds that list. Building only
the default feature set proves nothing about the artefact. It is one more configuration beside
`rust-style`'s RS-BUILD-17 matrix, which the shipped workflow runs as well.

**Why:** a feature-gated compile error is invisible until somebody builds that configuration, and
the configuration nobody builds locally is the shipped one. Feature-conditional code also rots
fastest, because the compiler never sees it.

**Check:** compare the feature list in the CI job with the one in the release manifest or workflow.
They should be the same string; `assets/ci.yml` has the job.

### BV-BUILD-14 [S] Build the wasm target if the game ships to the web

`cargo build --target wasm32-unknown-unknown` in CI, with the same features as the web build.

**Why:** wasm is where Bevy's platform differences concentrate — no threads unless the feature is
on, other audio and windowing backends, no filesystem, and a dropped `Task` cancels rather than
detaching. None of that shows on a native build, so a green desktop CI says nothing.

**Check:** is the web target in the CI matrix? If the game ships to the web and it is not, the web
build is untested.

## Decided by tools

A tool settles these on its own; the shipped configuration enables each at the level shown.

| Tool | Lint | Level | Forbids |
|---|---|---|---|
| clippy | `type_complexity` | warn | a query type complex enough to need a `type` alias (BV-ECS-19) — listed because upstream Bevy allows it, and this standard keeps it on |
| clippy | `too_many_arguments` | warn | a system with eight or more parameters — group them with `#[derive(SystemParam)]` (BV-SCHED-10) — listed because upstream Bevy allows it, and this standard keeps it on |
