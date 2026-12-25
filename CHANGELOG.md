# Changelog

What each version of style-standards changed for whoever follows the standards, newest first. A
version's date is its tag's. An entry cites a rule by the ID it had in that version, and each
standard's `references/renames.md` maps an ID cited under an earlier major version to what it is
now.

## 3.1.0

The standards target Python 3.15, Rust 1.101, Zig 0.17 and Bevy 0.20. No rule ID or tier changed.

### Added

- rust-style: RS-BUILD-48, `trim-paths = "object"` in the release profile, so a shipped binary names
  no path of the machine that built it. The manifests rust-style and bevy-style ship set it.
- rust-style: what Rust 1.101 stabilized, where it replaces a longer spelling: `split_once` on a
  slice, `Vec::try_remove`, `String::into_chars`, `try_cast_aligned`, `sync::SyncView` and
  `CStr::display`. The migration chapter has the release's deprecation and the changes that compile
  and behave differently.
- rust-style and bevy-style: clippy's `deprecated_attributes_without_note`, which decides RS-API-48.
- python-style: ty's `non-exhaustive-match` in the shipped `ty.toml`, which decides PS-TYPE-14.
- python-style: how a script with inline metadata is locked (PS-BUILD-10), and a `uv_build` range
  tied to the uv that CI pins (PS-BUILD-13).
- python-style and zig-style: what a program does when whoever reads its output stops early, as
  `tool | head` does (PS-OUT-16, ZS-OUT-18).
- bevy-style: a table in the migration chapter of the APIs that replace an older pattern, each with
  the release it arrived in.

### Changed

- Every `[M]` and `[M!]` title commands or prohibits. 113 titles read differently, and each asks for
  what it did.
- python-style pins ruff 0.17.8, ty 1.5.0, CPython 3.15.3 and uv 0.14.
- rust-style no longer asks for a `BufReader` around stdin, whose lock already is one (RS-PERF-19).
- zig-style's workflow reads the repository and nothing else, and keeps no token on disk.
- The manifests and the license name the author Takechi Kiritan.

### Fixed

- All four: `references/renames.md` says what each ID of 1.0.0 is now, and names each table by the
  version that changed the IDs. It had a table only for the IDs from before 1.0.0, in which an ID
  cited under 1.0.0 finds another rule.
- rust-style and bevy-style: the workflow's minimum-version job installed Rust 1.1, because YAML
  reads an unquoted `1.100` as a number. Whoever copied `assets/ci.yml` from 3.0.0 has to quote the
  version.
- bevy-style: "What Bevy 0.20 gained" lists what 0.20 added, where it held twelve features of
  earlier releases.
- The plugin's listing says that the examples marked `verified` are verified, not that every example
  is.

## 3.0.0

rust-style's rules are renumbered, so 105 IDs cited under 2.x in `RS-API`, `RS-FUNC` and `RS-MOD`
may name another rule or none.

### Added

- The plugin installs in Antigravity as well as in Claude Code, with an icon and a display name.
- bevy-style: rust-style's whole lint table but for two relaxations Bevy needs, which adds
  `redundant_test_prefix`, `mod_module_files`, `wildcard_enum_match_arm` and rustdoc's
  `broken_intra_doc_links`.
- python-style: doctests under `src` are collected by the shipped pytest configuration.

### Changed

- rust-style: every module is private, and each public item has one path, re-exported from the crate
  root (RS-API-04).
- rust-style: a crate exports only types and traits, and a function or a constant is an associated
  item (RS-API-11).
- rust-style: a `const fn` that takes nothing is a `const` (RS-FUNC-24).
- bevy-style cites rust-style by its new numbers, so the two are used at the same version.
- python-style pins ruff 0.17.7, ty 1.4.0 and uv 0.13.13, and follows the rule names ruff renamed.
- Everything is spelled the American way.

### Removed

- rust-style: the rule for a prelude and the rule for a nested public module, which RS-API-04 leaves
  nothing to say about.

### Fixed

- All four: facts found wrong in a review against the pinned toolchains, such as where zig-style's
  `init.gpa` holds, and examples that broke their own standard's rules.

## 2.1.0

rust-style and bevy-style target Rust 1.100. No rule ID changed.

### Added

- rust-style: RS-ERR-34, an error that cannot happen is spelled `!`, and its result bound with
  `let Ok`.
- rust-style: RS-BUILD-47, Cargo resolves no crate version published in the last seven days.
- python-style: ty's `mismatched-enum-name` and `mismatched-namedtuple-name` in the shipped
  `ty.toml`.

### Changed

- rust-style: one scope's cleanup is a `mem::DropGuard`, now `[M]`, and never a `defer`-style crate
  (RS-OWN-35).
- rust-style: `Vec::from_fn`, `trim_prefix` and `trim_suffix` in place of their longer forms
  (RS-FUNC-08).
- python-style pins ruff 0.17.6 and ty 0.0.115.

## 2.0.2

### Added

- Each skill comes as `<name>.skill` and `<name>.zip`, attached to the release and ready to upload.

### Changed

- python-style pins ty 0.0.101.

## 2.0.1

### Changed

- zig-style targets Zig 0.17.1, and what its chapters state of the compiler was measured again on
  it.

## 2.0.0

Every standard's rules are renumbered, so an ID cited under 1.0.0 may name another rule or none.

### Added

- Rules for concepts another of the standards already held: python-style goes from 236 rules to 262,
  and zig-style from 356 to 383.
- Chapters under one vocabulary, so a concept is in the chapter of the same name everywhere:
  `modules` in python-style; `api`, `documentation`, `modules` and `types` in zig-style; `data`,
  `output` and `types` in rust-style.
- `references/renames.md` in each standard, with what became of every ID.

### Changed

- Section 3 of every base standard opens with the same design questions, each answered in its own
  terms.
- An action in a shipped workflow is pinned to a commit, with its release beside it.

### Removed

- The `CORE` family. Section 4 lists chapter rules by their own IDs.
- Rules that a lint decides alone, which are rows of each chapter's `Decided by tools`.

## 1.0.0

The first release: python-style for Python 3.15, rust-style for Rust 1.99, zig-style for Zig 0.17,
and bevy-style for Bevy 0.20 as a delta on rust-style, as one Claude Code plugin.
