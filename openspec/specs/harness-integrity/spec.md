# harness-integrity Specification

## Purpose

The discipline the harness applies to itself: every failure it can report is shown to be reachable,
every list of what it must verify is derived from the thing it verifies, and what the repository
says and ships about itself is held by the checks it ships to others.

## Requirements

### Requirement: Every branch that can fail has one negative control or one recorded exemption

Every place a check can report a finding SHALL be a named branch, declared with the one level it
reports at, and every finding SHALL carry the branch that produced it. Every branch that can report
a failure SHALL have exactly one negative control or exactly one recorded exemption with its reason,
never both. An exemption naming a branch no check declares SHALL fail. The `controls` check and the
test suite SHALL run controls through one runner.

#### Scenario: A branch is added

- **WHEN** a check gains a new failure site
- **THEN** the suite fails until that branch has a control or a stated exemption

#### Scenario: A branch has no control

- **WHEN** no control proves that a branch can fail
- **THEN** its exemption records why that branch is different, so a reader can tell whether the
  reason still holds

#### Scenario: A branch is removed

- **WHEN** a control or exemption names a branch no check declares
- **THEN** the suite fails, because an exemption standing over nothing is one nobody re-examined

### Requirement: A control passes only through the branch it names

A control SHALL inject a defect its own branch reports, and SHALL pass only when a failure from that
branch is reported. A failure from any other branch SHALL NOT satisfy it, and one beside it SHALL
fail the control unless the control states why the defect reaches that branch too.

#### Scenario: The named branch is made unreachable

- **WHEN** the code path a control covers stops executing, by a restructuring, a misplaced early
  return or a narrowed condition
- **THEN** that control fails, though the injected defect also trips something else: a control that
  passed through a sibling branch would prove only that the check can fail

#### Scenario: A control fires a neighbor as well

- **WHEN** a control's own branch fires, and another branch of the same check fires beside it
- **THEN** the control fails, unless it names that branch with the reason its defect cannot help
  reaching it

#### Scenario: A control is written or rewritten

- **WHEN** a control is added for a branch
- **THEN** it is verified against the working code and against the code with that branch disabled,
  and it must fail in the second case before it is accepted

#### Scenario: A control's fixture drifts

- **WHEN** the text a control injects its defect into no longer appears in the skill
- **THEN** the control fails rather than silently injecting nothing

### Requirement: A branch that reports that a check could not look is reached by an absent tool

Every branch that reports that a check could not look SHALL be reached by making a tool the check
declares absent, or be listed with the reason no absence reaches it. A branch that only informs
SHALL fail no run, and is outside both the rule that a branch has one control or one exemption and
the rule that a could-not-look branch is reached by an absent tool.

#### Scenario: A branch reports that a check could not look

- **WHEN** a check gains a branch at `UNRUN`
- **THEN** the suite fails until making some declared tool absent reaches it, or it is listed with
  the reason none does

### Requirement: What must be verified is derived from what is being verified

A list of subjects a guarantee applies to SHALL be computed from those subjects rather than written
alongside them. A subject that acquires the property the guarantee is about SHALL be covered by that
guarantee without anyone editing a list.

A derivation SHALL NOT skip a subject it fails to resolve. Where a derived guarantee locates each
subject by some means — a lookup, a search, a name — failing to locate one SHALL be a failure of the
guarantee, not an omission from it.

#### Scenario: A check gains a dependency on an external tool

- **WHEN** a check begins to require a tool it did not require before
- **THEN** the guarantee that a missing tool withholds the pass covers it immediately, without a
  separate list being updated

#### Scenario: A derivation produces nothing

- **WHEN** the computed set of subjects is empty, or smaller than the set known to qualify
- **THEN** that is a failure, because a guarantee that applies to nothing passes trivially and reads
  exactly like one that applies to everything

#### Scenario: A subject cannot be located

- **WHEN** a derived guarantee cannot resolve one of its subjects — the lookup that finds it returns
  nothing
- **THEN** the guarantee fails naming that subject, because a subject silently skipped is
  indistinguishable from one that satisfied the guarantee

#### Scenario: The means of locating a subject is incidental to it

- **WHEN** a guarantee could resolve a subject by matching how it happens to be written
- **THEN** it asks the object the registry holds instead, since a reformatting that changes nothing
  about the subject would otherwise remove it from coverage

#### Scenario: A category of check needs different treatment

- **WHEN** a guarantee must treat some checks differently — those that read one skill against
  another, for instance
- **THEN** the distinction is declared by the check itself rather than by a set of names maintained
  elsewhere

### Requirement: A claim the repository makes about its own checks is compared against the registry

Where the repository states in prose which checks exist, what they cover, or that something holds of
every check, that statement SHALL be compared against the registry and SHALL fail when the two
disagree. A claim written for a reader SHALL NOT be exempt from verification because its audience is
a person.

Where the comparison asks whether a field is present, it SHALL read the whole field. A parse that
truncates the field can find content in what is empty, or emptiness in what is not.

#### Scenario: A check ships without being documented

- **WHEN** the registry holds a check that the documented list does not name
- **THEN** the run fails, because the file that promises a reason for every check is missing one

#### Scenario: Documentation names a check that does not exist

- **WHEN** the documented list names something the registry does not
- **THEN** the run fails, the same way an exemption outliving its branch does

#### Scenario: A universal claim is made about checks

- **WHEN** prose states that something holds of every check
- **THEN** what it quantifies over is derived from the registry, so the claim cannot become false by
  a check being added

#### Scenario: A documented scope is narrower than the claim

- **WHEN** a check covers some checks and not others, and the prose says it covers all of them
- **THEN** the run fails, and the number or the exemptions it names come from the registry rather
  than from what someone typed

#### Scenario: A documented field contains its format's delimiter

- **WHEN** a recorded reason contains a character the surrounding format uses as a separator,
  escaped the way that format requires
- **THEN** the whole reason is read, because a parse that stops at the escape judges a fragment

#### Scenario: Prose drifts for reasons that are not defects

- **WHEN** wording, column order, or style changes without changing which checks are named or
  whether each carries a note
- **THEN** nothing fails, because the claim has not changed

### Requirement: Per-skill facts live only in profiles, and profiles are data

Everything the harness knows about one skill or one toolchain SHALL be declared in that skill's
profile or that toolchain's module, as data. Generic code SHALL NOT branch on a skill name, a
language name or a check name, and SHALL NOT hold a table keyed by any of them. Profiles SHALL have
no behavior beyond what one shared engine interprets.

#### Scenario: A delta's anchor

- **WHEN** a check needs to know which standard a delta extends
- **THEN** it reads the profile's declared anchor, never a constant in the check and never a value
  derived from the content under check

#### Scenario: A skill name in generic code

- **WHEN** a module outside `profiles/`, `lang/` and `toolchains/` contains a skill or toolchain
  name as a literal
- **THEN** the test suite fails and names the module

### Requirement: Machinery that nothing reaches is removed, not carried

Code that nothing calls or reads SHALL be deleted. A restructuring SHALL NOT preserve a member
solely because it stood in what was restructured.

#### Scenario: A refactor moves a module's contents

- **WHEN** code is split or relocated
- **THEN** what nothing reaches is removed as part of the move, because a restructuring that
  relocates without examining has changed where the code is and not what it is

#### Scenario: A member is computed and never read

- **WHEN** a value is assigned and no caller reads it
- **THEN** it is deleted, and the work that produced it with it

### Requirement: The harness meets the standard it ships for its own language

The harness is written in Python, and SHALL pass the configuration `python-style` ships: its ruff
selection, its type-checker rules, and its target version. A deviation SHALL be declared where the
configuration is extended, with the reason, and SHALL NOT be made by weakening the shipped asset.

#### Scenario: A harness module breaks a shipped rule

- **WHEN** a file under `src/` or `tests/` fails the shipped `ruff.toml` or `ty.toml`
- **THEN** the test suite fails, naming the file and the rule

#### Scenario: The harness needs a rule off

- **WHEN** a rule does not fit the harness, such as `print` in the command-line entry point
- **THEN** the repository's own configuration disables it for that file with a comment giving the
  reason, and the asset readers copy is unchanged

#### Scenario: The standard moves its target

- **WHEN** `python-style` moves to a new Python version
- **THEN** the harness's own `requires-python` and target version move with it, because a harness
  that verifies against a version it does not itself run on is checking a claim it does not live by

### Requirement: The repository runs its own harness in CI, in the shape it ships

The repository SHALL have a workflow that runs, on every push and pull request, the fast check, the
tests that need no toolchain, and the linters and type checker the shipped Python configuration
names. A second job SHALL run the full harness, toolchains included, on a schedule and on demand.
The workflow SHALL use python-style's shipped CI steps, at the same pins, and SHALL meet the
action-pinning requirement the shipped assets meet.

#### Scenario: The workflow drifts from the asset

- **WHEN** the repository's workflow sets up uv at a version other than the one python-style's
  `ci.yml` pins, or names an action at another commit
- **THEN** the run fails, naming the step

#### Scenario: A pull request

- **WHEN** a pull request is opened
- **THEN** the fast job runs every check but the toolchain and mutation runs, with the tools those
  checks call (the compilers `assets`, `citations` and `pins` ask for a version, and the plugin
  validator), and its result shows on the pull request

#### Scenario: The full harness

- **WHEN** the schedule fires or the owner dispatches the workflow
- **THEN** the full job installs the pinned Python, Rust and Zig and runs `agent-skill check` with
  toolchains and mutation included

### Requirement: A skill's package is a zip a skill marketplace accepts

`agent-skill build` SHALL write each skill's package as `<name>.skill` and as `<name>.zip`, one
archive under both names. The archive SHALL hold one top-level folder, named after the skill, with
the skill's `SKILL.md` directly inside it and every other file the skill ships below it. It SHALL
hold nothing the repository ignores.

#### Scenario: A package is built

- **WHEN** `agent-skill build` packages `zig-style`
- **THEN** it writes `dist/zig-style.skill` and `dist/zig-style.zip`, the same bytes, whose every
  entry starts with `zig-style/`, and which hold `zig-style/SKILL.md`

#### Scenario: A cache in a skill's directory

- **WHEN** a tool has left `__pycache__/` or `.ruff_cache/` inside a skill's directory
- **THEN** the package leaves it out

### Requirement: A release tag publishes every skill's package

The repository SHALL have a workflow that builds every skill's package with `agent-skill build`. On
a `style-standards--v*` tag, it SHALL attach each package to the tag's release as its own asset. On
dispatch, it SHALL upload the packages as an artifact. It SHALL meet the action-pinning and
self-application requirements the repository's other workflow meets.

#### Scenario: The owner tags a release

- **WHEN** `style-standards--v2.1.0` is pushed
- **THEN** its release holds each skill's `.skill` and `.zip`, for `python-style`, `rust-style`,
  `bevy-style` and `zig-style`, each ready to upload

#### Scenario: A setup step drifts

- **WHEN** the workflow sets up uv at a version other than the one python-style's `ci.yml` pins
- **THEN** `self-application` fails, naming the step
