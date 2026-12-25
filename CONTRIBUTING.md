# Contributing

`uv` installs what the harness itself needs. The checks also call the toolchains the standards
target: Rust with clippy, rustfmt and rust-src, Zig, Claude Code, and for python-style's examples an
environment on the free-threaded build. `.github/workflows/check.yml` installs each at its version.

## Commands

```bash
uv run agent-skill check             # run every check
uv run agent-skill check --fast      # skip the two that compile every example
uv run agent-skill fmt               # print every file in its normal form, its examples formatted
uv run agent-skill revise NAME PLAN  # merge, demote, remove or move rules, and their citations
uv run agent-skill renumber NAME     # revise with no plan: rename chapters, number rules densely
uv run agent-skill demote NAME PLAN  # revise with a plan: rules to lint rows, merges or removals
uv run agent-skill list              # print each skill's prefix, counts and toolchain
uv run agent-skill measure           # count how far each standard is from the normal form
uv run agent-skill evals             # write the plugin's eval suite, and run nothing
uv run agent-skill build             # package each skill as dist/<name>.skill and .zip
uv run agent-skill install           # link each skill into every agent on this machine
uv run agent-skill notes VERSION     # print what the changelog says of a version
uv run pytest                        # the harness's tests, every check among them
```

`check` ends in `ALL CHECKS PASSED` when every check ran and every one passed: a check whose tool is
missing says so and withholds the pass. [How the harness holds the standards](docs/harness.md)
describes each check, and what `fmt`, `revise` and `evals` write.

`install` is for trying a skill as it is edited. It links each one into every agent here that reads
the same shape, a directory per skill holding a `SKILL.md` with `name` and `description` frontmatter
and `references/` beside it:

| Agent | Skills directory |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Antigravity | `~/.gemini/config/skills/` |

An agent whose config directory is absent is skipped, and `--target` names one alone. A link rather
than a copy leaves no second copy to drift from the source. Use the links or the plugin on one
machine, not both, since both would load every skill twice.

A real directory in a link's place is moved to `skills-replaced/`, beside the skills directory: an
agent finds a skill by the name in its frontmatter, so a `rust-style.replaced` left inside would be
a second skill of the same name. A copy moved there is never overwritten. With one there already,
`install` leaves the copy in the way and exits 1 if it differs from the skill, since the agent still
reads it.

## Checking a change

CI's `fast` job runs these on every pull request, and they need no example compiled:

```bash
uv run agent-skill check --fast
uv run pytest -m "not toolchain"
uv run ruff check
uv run ruff format --check
uv run ty check
```

A change to an example or a shipped asset also needs its own skill's toolchain, such as
`uv run agent-skill check --skill rust-style --only toolchain`. The `full` job runs everything, each
example mutated as well as compiled, every week and when it is dispatched.

## Layout

```
.claude-plugin/marketplace.json    the marketplace: one plugin
.github/workflows/check.yml        the repository's CI
.github/workflows/package.yml      every skill's package, attached to a release tag's release
docs/                              how a standard is written, and how the harness holds it
abstract/                          the abstract standard: every shared concept, once
  principles.md                    the design questions every base standard's section 3 opens with
plugins/style-standards/           the plugin, the only part an install copies
  .claude-plugin/plugin.json       Claude Code's manifest
  .antigravity-plugin/plugin.json  Antigravity's manifest: the same plugin, in its own schema
  icon.png                         the icon both manifests name
  README.md                        what a listing shows before an install
  skills/<name>/                   one skill: SKILL.md, references/, assets/
  evals/<standard>/<case>/         the eval suite `agent-skill evals` writes
src/agent_skill/
  cli.py                           the commands
  doc/                             markdown: one parser, one printer, chapters, the normal form
  ids.py                           one type each for a rule ID, a tier, a version, a pin
  examples.py                      a fenced example, and what its marker says of it
  model.py                         a skill's files, each parsed once, and where each example sits
  sections.py                      the sections of a `SKILL.md`, read in one place
  abstract.py                      the abstract standard, read as a standard's chapters are
  vocabulary.py                    what a chapter may be called, and its rules' family code
  layout.py                        where the plugin, its skills and the rest of the repository live
  harness.py                       the harness's own pins, read from `pyproject.toml`
  workflow.py                      a GitHub Actions workflow, read as far as the checks read one
  spelling.py                      the British forms, and the American ones they give way to
  text.py                          code told apart from its comments and strings
  proc.py                          every subprocess, whose timeout is a result
  report.py                        what a check produces, and how it is shown
  errors.py                        the base of every exception the harness defines
  passages/                        the passages every standard carries, as templates
  profiles/<name>.py               what the harness needs to know of one skill
  lang/<language>.py               one language: its comments and strings, and a skill's settings
  toolchains/<language>.py         one toolchain: extracting, verifying and formatting its examples
  checks/<name>.py                 one check, listed in `checks/registry.py`
  checks/controls/                 the defects each check must fail on, and those exempt
  fmt.py                           `fmt`: shared passages, the normal form, examples
  revise/                          `revise`: one map from old IDs to new, over every citation
  evals.py                         `evals`: the suite the standards and their profiles generate
  measure.py                       `measure`: the counts of the normal form's checks
  changelog.py                     `notes`: one version's section of the changelog
  build.py                         `build` and `install`
tests/                             the harness's tests, every check among them
openspec/                          the changes planned here, and the specs they leave behind
.agents/skills/                    OpenSpec's workflow, as skills; `.claude/skills/` links to them
```

A skill's directory holds nothing but the skill, because the directory is what ships: copied with
the plugin, linked into each agent, packed into its archive. What the harness needs to know of a
skill is in its profile, and `layout.py` alone spells where the plugin and its skills live.

Imports run one way. `doc/` and `ids.py` know of no skill; `lang/` describes a language to the
profiles, and knows of no toolchain; and a check names neither a skill nor a language, but asks the
skill's profile and toolchain what is particular to it.

## Changing a rule

A rule is written once, in its chapter under `references/`. Edit it there and run
`uv run agent-skill fmt`, which renders what repeats it: the chapter's contents, section 4 of
`SKILL.md`, section 6's count, and, for a row of the migration table, section 2 and the command
under the table. What a program cannot render, a check asks for:

- a new `rg` pattern in a Check has a fixture in the standard's profile that shows it fire
  (`sensitivity`), and finds nothing in the standard's own examples (`self-application`);
- a rule for a concept another standard states has a row in the concept's entry under `abstract/`,
  and a concept two standards come to share has an entry (`concepts`);
- a changed example that a review case sends, or a migration row that a case asks about, changes the
  eval suite, which `uv run agent-skill evals` writes again (`evals`).

Numbers run in the order of the file, with no gap. So a new rule goes last in its chapter, under the
next number. Written anywhere else, it takes that number too, and `uv run agent-skill renumber NAME`
then numbers the chapter again and rewrites every citation, which makes the release a major one.
Merging, removing and moving a rule, or making it a lint's row, is a plan for `revise`:
[Revising rules](docs/harness.md#revising-rules) gives its form.

A change a user of the standard would notice has a line in `CHANGELOG.md`, under the version it
ships in.

## Adding a skill

A directory under `plugins/style-standards/skills/` gets every generic check. A profile, a `Profile`
record in `src/agent_skill/profiles/` named in `PROFILES`, says what is particular to it:

- its anchor, if it is a delta. A skill with none is a base standard, so every entry of the abstract
  standard owes it a row and its section 3 opens with the design questions;
- its domain chapters, each with the feature of the domain that owns it;
- its toolchain's settings, whose type names the toolchain. Rust's are a crate, with the dependency
  and the lint table its examples are compiled with; Python's are the interpreter, `ty`'s rule
  levels, and the lints a snippet is excused from, each with its reason;
- the fixtures that show its patterns fire, and the patterns left to judgment;
- the rules and spellings its eval cases are built from.

## Planning a change

A change is planned with OpenSpec 2.4.1 in `openspec/changes/<name>/`, as a proposal, a design, the
specs it changes and its tasks, and archived into `openspec/specs/` when it is done. The workflow is
a set of skills: `/openspec-propose` starts a change, and `/openspec` says where one stands and
routes any other request to the skill that does it. `openspec/config.yaml` keeps the skills in this
repository, and holds what every artifact keeps to.

`openspec update` writes the skills under `.agents/skills/` and links each into `.claude/skills/`,
where Claude Code reads it, so an edit to one is lost at the next update. `tests/test_openspec.py`
holds that each has one copy and a link. An upgrade is the new release's `openspec update`, and its
version here.

## Releasing

A release bumps `version` in both `plugin.json` files, which `plugin` holds to one value, and an
install stays on its version until that changes. It is the last change before the tag, since a
revision records its IDs under the major version after the one it finds there. The version has a
section in `CHANGELOG.md`, for whoever follows the standards: rules by ID, targets, and what they
have to change. `claude plugin tag plugins/style-standards` tags the commit
`style-standards--v<version>`, and the tag runs `package.yml`, which publishes that section as the
release's notes and attaches each skill as `<name>.skill` and `<name>.zip`: one archive under two
names, a folder named after the skill with `SKILL.md` directly in it, the shape a skill upload
takes.

The major version moves when an ID cited under the last one may name another rule or none: a
renumbering, a family removed, or a rule moved to another chapter.

## The plugin's manifests

The two manifests state one plugin in two schemas. Antigravity's calls the icon `logo`, takes up to
three `suggestedPrompts` and allows no field it does not name. CI cannot install `agy`, so the
`plugin` check holds that manifest to the schema itself, and to Claude Code's manifest on every
field the two share. The logo is a square of at least 128 pixels with a transparent tenth on each
side, the margin Antigravity's listings ask for, and the description is within the 120 to 160
characters it suggests for a card. Antigravity's marketplace shows the plugin's own `README.md`
before an install, and Claude Code's directory reads it in place of the repository's.

Antigravity inlines a `SKILL.md` body whole up to 24,000 bytes. `plugin` notes a longer one, which
zig-style's is: a preloaded copy loses its end, and a read on demand takes all of it. Most of the
difference is section 2, the migration table rendered for the target, which a reader is meant to
meet first.
