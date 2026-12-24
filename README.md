# agent-skill

Four engineering standards as agent skills, and the harness that builds and verifies them. The
skills ship as one plugin, `style-standards`, for Claude Code and Antigravity:

| Skill | Standard |
|---|---|
| `python-style` | Python packages, modules, scripts and tests, with the `ruff`, `ty` and CI configuration it ships |
| `rust-style` | Rust crates, traits, async tasks, `unsafe`, `Cargo.toml` and `clippy` |
| `bevy-style` | Bevy plugins, systems, queries, schedules and state: a delta on `rust-style`, read with it |
| `zig-style` | Zig code, error sets, allocators, tests, `build.zig` and `build.zig.zon` |

Each rule has a tier, a reason and a check, and every example is compiled and run on the release its
standard targets. The harness holds the four to one shape and to one abstract standard, which states
once each concept they share.

## Installing the plugin

In Claude Code, whose marketplace this repository is:

```
/plugin install style-standards --marketplace kiritantakechi/agent-skill
```

Before Claude Code 2.1.275 that takes two steps:

```
/plugin marketplace add kiritantakechi/agent-skill
/plugin install style-standards@kiritantakechi
```

In Antigravity:

```
agy plugin install https://github.com/kiritantakechi/agent-skill/tree/main/plugins/style-standards
```

or link `plugins/style-standards` into `~/.gemini/config/plugins/`.

Both hosts name a plugin's skills `<plugin>:<skill>`, so they are `/style-standards:python-style`
and the rest, and each loads on its own when the work matches its description. A host that takes a
skill as an upload takes the `.skill` or `.zip` attached to each
[release](https://github.com/kiritantakechi/agent-skill/releases); `bevy-style` needs `rust-style`
beside it.

## Working on the standards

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
uv run pytest                        # the harness's tests, every check among them
```

`ALL CHECKS PASSED` means that every check ran and every one passed: a check whose tool is missing
says so and withholds the pass.

`install` is for working on a skill. It links each one into every agent here that reads the same
shape, a directory per skill holding a `SKILL.md` with `name` and `description` frontmatter and
`references/` beside it:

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

## Layout

```
.claude-plugin/marketplace.json    the marketplace: one plugin
.github/workflows/check.yml        the repository's CI
.github/workflows/package.yml      every skill's package, attached to a release tag's release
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
  cli.py                           the commands above
  doc/                             markdown: one parser, one printer, chapters, the normal form
  ids.py                           one type each for a rule ID, a tier, a version, a pin
  model.py                         a skill's files, each parsed once, and where each example sits
  sections.py                      the sections of a `SKILL.md`, read in one place
  abstract.py                      the abstract standard, read as a standard's chapters are
  vocabulary.py                    what a chapter may be called, and its rules' family code
  layout.py                        where the plugin, its skills and the rest of the repository live
  shared/                          the passages every standard carries, as templates
  profiles/<name>.py               what the harness needs to know of one skill
  lang/<language>.py               one toolchain: extracting, verifying and formatting its examples
  checks/<name>.py                 one check
  checks/controls/                 the defects each check must fail on, and those exempt
  fmt.py                           `fmt`: shared passages, the normal form, examples
  revise/                          `revise`: one map from old IDs to new, over every citation
  evals.py                         `evals`: the suite the standards and their profiles generate
  measure.py                       `measure`: the counts of the normal form's checks
  build.py                         `build` and `install`
openspec/                          the changes planned here, and the specs they leave behind
.agents/skills/                    OpenSpec's workflow, as skills; `.claude/skills/` links to them
```

A skill's directory holds nothing but the skill, because the directory is what ships: copied with
the plugin, linked into each agent, packed into its archive. What the harness needs to know of a
skill is in its profile, and `layout.py` alone spells where the plugin and its skills live.

## The standards

### One shape

All four standards have one shape, so a reader who knows where one keeps something finds it in the
next. A check holds each part of it.

- `SKILL.md` has one title form, eight sections and fewer than 500 lines, and its section 5 follows
  the review protocol's order (`skeleton`). Its description fills one template in at most 500
  characters: `Use when …. Applies to …. Targets <language> <target>.` (`frontmatter`).
- What every standard says alike — how to read it, the tiers, the marker legend — is one template in
  `src/agent_skill/shared/`. Each `SKILL.md` carries it filled in, because a skill is installed
  alone (`shared-text`).
- A chapter is named from one vocabulary, and its rules carry that word's family code, so
  `errors.md` and `ERR` mean the same thing everywhere. It opens with a title, a `Scope:` paragraph
  and its contents, and ends with `Decided by tools`. Outside section 6, only a `Scope:` paragraph
  names a chapter (`skeleton`).
- Rule numbers are dense, and `references/renames.md` maps every old ID to what it became.
- Section 2 is three subsections. 2.1 and 2.2 are the migration table's `changed` and `gone` rows of
  the target release, rendered by `fmt`; each item of 2.3 names the rule that owns it (`skeleton`).
- Section 3 opens with the abstract standard's design questions, word for word and in order, each
  answered in the standard's own terms; its own questions follow. A delta's section 3 is its
  departures table (`concepts`).
- Section 4 is a projection: it lists chapter rules by ID, grouped as section 6 orders the chapters,
  and `fmt` renders each line's tier and title, so it cannot drift from the chapters (`skeleton`).

Below the chapters, each statement has one normal form. `fmt` prints what a formatter can place, and
a check holds what only a person can.

- A rule is its heading; a statement that does not restate the title; a relaxed form exactly when it
  is `[M!]`; a Why of three lines at most; a Check; then at most one GOOD and one BAD example. A
  second BAD is a second rule, or a tool's row (`anatomy`).
- A tier is one predicate. `[M!]` is mandatory within section 1's scope, its relaxed form says what
  holds outside it, and no rule restates that scope. The title of an `[M]` or `[M!]` rule commands
  or prohibits (`anatomy`).
- A Check is either judgment, in prose, or `rg` commands with the finding each reports. Prose that
  says to search for something runs nothing and reads like a command, so it fails (`anatomy`).
- A rule is cited by its bare ID, never quoted and never behind its chapter's path, since section 6
  maps every family to its file (`anatomy`).
- A rule names no release older than the target. History is the migration chapter's and section 2's
  (`anatomy`).
- What a lint decides alone is a row of its chapter's `Decided by tools`, not a rule. Every lint the
  shipped configuration sets one by one has exactly one row, a row for a lint on by default says why
  it is listed, and a rule whose Check is only a lint becomes its row (`citations`). A compiler
  ships no configuration, so a `zig` row names the error it reports, and a probe in the profile must
  be rejected with that error.
- The migration chapter holds one table, keyed by the old spelling:
  `| Old | <target> | Status | Since | Rule |`. A `gone` spelling is one the target rejects; a
  `changed` one it accepts with another meaning; an `alias` or a `deprecated` one it accepts with
  the same. Since is the release, or for Rust the edition, from which that holds. `fmt` generates
  the `rg` command under the table from its `gone` and `alias` rows, and `toolchain` looks every
  `gone` row up in the pinned release, so a row naming a live API fails.
- A delta states every departure from its anchor in one table: the anchor's rule, `overrides`,
  `tightens` or `extends`, its own rule, the tier before and after, and the reason. The departing
  rule opens `Departs from <ID>.` (`crossref`).
- A standard states facts and cites sources. Who checked one, on which machine and when are the
  residue of writing it, and no reader can act on them (`prose`).

### One abstract standard

Where two or more standards say the same thing, `abstract/` says it once. It holds a file for every
chapter word that two base standards ship, in the chapter template, and `principles.md`, the design
questions. An entry is shaped like a rule: `### AS-ERR-03 [M] Title`, a statement naming no
construct of any one language, then a table with a row for each base standard:

```markdown
| Standard | Rule | Relation | Tier | Reason |
|---|---|---|---|---|
```

The rule is that standard's realization of the concept, and it stands in the chapter whose word
holds the entry. The relation is one of six:

| Relation | The standard's rule | Tier | Reason |
|---|---|---|---|
| `realizes` | states the concept | the entry's | |
| `extends` | states it and more | the entry's | given |
| `tightens` | states it at a higher tier | raised | given |
| `overrides` | says something else | any | given |
| `decided` | is a row of `Decided by tools` | | given |
| `absent` | does not exist, because the domain has no instance | | given |

`ids.breaches` holds the rows here and a delta's departures to that one law. `fmt` renders the Tier
cell from the rule, and `revise` rewrites the ID with every other citation. A rule realizes one
entry, and a standard has one rule for an entry. A delta has no row: it realizes a concept through
its anchor, unless its departures table says otherwise.

Every concept that two base standards state is an entry, and each base standard answers it: it
realizes the concept, departs from it with a reason, or says why its domain has none, as a Python
integer never overflows and a Zig error carries no cause to chain. A chapter whose word names no
abstract chapter is a domain chapter. Its profile declares it with the feature of the domain that
owns it — the borrow checker for rust-style's `ownership`, compile-time execution for zig-style's
`comptime` — and it realizes nothing. An abstract chapter may still hold a domain's own rules on a
shared concern, as python-style's `concurrency.md` holds its free-threading rules.

The abstract standard is for the harness and the authors. No skill cites it, because a skill is
installed alone and its reader has none to look in. `concepts` holds the map, and notes any two
rules of two standards whose titles overlap and that no entry holds. `measure` counts each
standard's realizations by relation.

### Block markers

Every fenced example opens with a marker, in its language's comment syntax:

```
// verified               compiles as written, and any test it ships passes
// fragment — …           shown in context rather than run as a unit
// rejected — clippy: …   the rejection is the point, and the tool that rejects it is named
```

`rejected` names its tool because a language has several ways to be wrong — Python's interpreter,
type checker and linter; Rust's compiler and clippy — and a profile declares the tools its standard
may name. `— GOOD` or `— BAD` after the marker says which side of the rule a block shows. A `BAD`
block and one `(quoted from …)` a source are evidence rather than advice, so the standard's own
rules are not applied to them.

## The harness

### One reader per concept

One parser reads every markdown file into a tree, and one printer writes it. Fences are recognized
first, so nothing inside an example is read as a heading, a row or a list item, and the chapter
layer reads that tree as sections, rules and their parts, contents and tables. Two readers of one
structure agree on the files they were written against and on nothing else: one that knows nothing
of fences cuts a rule in half at a `## ` line inside its own example, and every check after it still
passes.

The values the harness reasons about have one type each in `ids`, with one parser and one printer. A
rule-ID pattern that drops an inserted letter leaves a citation of a rule that does not exist, and a
version read by hand as three numbers sorts an index's `1.2.3.post1` below the pin.
`tests/test_one_spelling.py` reads every module as source and fails on a second spelling of a rule
ID, a version, a fence, a heading or the column limit.

### The checks

A check earns its place by catching what every other check lets pass.

| Check | Catches | Why |
|---|---|---|
| `frontmatter` | the block an agent reads first: the spec's keys, the name, and a description that fills the shared template in at most 500 characters, with no count of rules | An agent decides from this block alone whether to load the skill, so a field misshapen here costs the whole of it. |
| `anatomy` | rule shape: its own Why and Check, its parts in one order, a statement that does not restate its title, one GOOD and one BAD at most, a relaxed form only on `[M!]`; the contents against the rules; duplicate titles and near-duplicate reasons; a citation that dangles, is mis-filed, quoted, behind a path or abbreviated; an ID that runs backwards; a release older than the target; a Check that names a search and runs none; a rule restating the `[M!]` scope; a mandatory title that advises | A rule is applied by its shape: what it says, when to depart from it, how to settle it. A copy of another chapter's text goes stale in silence, a release before the target is history a reader cannot act on, and an abbreviated ID is one that a renumbering cannot rewrite. |
| `skeleton` | the shape every standard shares: the title and its target, the eight sections, chapter names and family codes from one vocabulary, each chapter's title and `Scope:`, the review protocol, section 2's subsections and section 4 as the projections they are, one migration table and the command it generates, `SKILL.md` under 500 lines | Held by imitation, four standards drift into two conventions for naming a chapter, two codes for one concept and three severity models. |
| `shared-text` | a shared passage that is not its template in `agent_skill/shared/`, filled in with the standard's values | Passages copied and edited in place agree only nearly, and no reader can tell a difference that was meant from a slip. |
| `layout` | a file not in canonical form, the text `fmt` prints, at its first differing line; an example's tabs, carriage returns and width; a fence never closed; backticks inside running text; a table row with more cells than its header; and, as notes, a title or code span no line can hold | With one printed form, a diff shows only what changed. GitHub splits a cell at a bare pipe even inside a code span, so `X \| None` breaks its table unless the pipe is escaped. |
| `markers` | a block with no marker, two markers, or one that does not lead it | The marker tells the tools which blocks to compile and which to leave, and one they cannot read leaves out a block without a word. |
| `conventions` | the standard's own rules, over its own examples | An example edited to satisfy one rule can break a rule in another chapter, where nobody editing it is looking. |
| `spelling` | a British form in a standard's prose, or in a comment or docstring of its examples and assets; an identifier is spelled as its API spells it | English spelled two ways makes one word two to anyone searching for it. |
| `prose` | build provenance, a second marker legend, a broken blockquote, a cross-reference by position, a statement dated by its writing | A reader can act on what is true, and not on who checked it or when. A legend restated in each chapter is soon a legend per chapter. |
| `assets` | the files a reader copies: `zig fmt` and `ast-check`, a TOML parse, workflow keys and indentation, and an asset that nothing references | These files are used as they stand, so a defect in one is a defect in every repository that copies it. |
| `lints` | a shipped lint table or `clippy.toml` that is not the one the examples are verified against | An example verified under a weaker table than the reader's teaches code that the reader's build rejects. |
| `concepts` | the abstract standard's own form, and its map: one row per base standard, each naming a rule in the entry's chapter, at a relation its tier obeys, with its reason; every chapter an abstract one's or a declared domain chapter; section 3 opening with the design questions; no skill citing an abstract ID; and, as notes, rules that look alike and that no entry holds | With no one statement of a shared concept, nothing says which of two standards is wrong about it, and nothing notices the standard that has no rule for it. |
| `crossref` | a rule ID that names nothing, cited from another skill, the code or this file; a delta's departures table, each row's relation, tiers and reason against the rules, and each departing rule's opening against the rows; and the anchor's own patterns, over the delta's examples | A delta is read beside its anchor, so a departure nobody declared, or a citation of the wrong rule, contradicts the page next to it. |
| `self-application` | every `rg` command a Check ships, over every `// verified` block; and each step the repository's workflow shares with python-style's `ci.yml`, against that asset | A standard whose examples fail its own patterns is not a standard. The repository's CI is that standard's workflow too, and a copy that drifts from its asset is the same defect one file over. |
| `toolchain` | a `// verified` block that does not compile, with every declaration analyzed, or whose tests fail; a `gone` migration row that the pinned release still provides | The marker is a claim. Only the compiler can say that the API an example teaches exists. |
| `citations` | a cited lint that the shipped configuration does not enable; a lint the configuration sets one by one without exactly one row; a row of a default lint that does not say why it is listed; a Check that is only a lint; a lint the examples are excused from without a reason | A cited code can be one the configuration disables, one its tool withdrew or one that never existed, and each of them reads as enforced. |
| `plugin` | each host's manifest and the marketplace, against the layout and the skills: `claude plugin validate`, Antigravity's closed schema, the fields the two manifests share, the icon and the logo; and, as a note, a `SKILL.md` body Antigravity would cut when inlined | These files decide what a reader installs, and their mistakes are silent: an icon no field names, or a version left behind in one of the two manifests. |
| `pins` | a superseded pin of a Python tool or interpreter, of the Rust toolchain or of Bevy; a Zig pin that is not the local compiler; an asset installing a build the harness did not verify against; a range of `uv_build` that leaves out the uv its workflow installs; an action named by a ref that can move (`movable_action`), by a commit with no release beside it (`unversioned_action`), or handed a version YAML reads as a number (`numeric_version`) | A pin goes stale on a day nobody is watching for, and a note to move it is read by nobody. |
| `dialect` | a pattern carrying syntax from a grammar it will not be read in | `\|` is alternation to `grep` and a literal pipe to `rg`, so a pattern carried over from one to the other matches nothing, and a pattern that matches nothing reports clean. |
| `sensitivity` | an `rg` pattern that none of its rule's fixtures shows to fire, and a fixture that no pattern hits; a rule shipping a pattern with no fixture is listed in its profile as unproven, and an entry that stopped being true fails | `self-application` shows that a pattern stays silent on compliant code, which a pattern that can never fire does perfectly. One fixture for a rule of four patterns proves one of them. |
| `evals` | an eval case that is not as the standards generate it, and a selection no case can be built from: a rule with no verified BAD example, or an old spelling that is no `gone` row of the target | A suite kept by hand goes on testing a rule that has changed under it, and a grader seeking text its own prompt holds passes with no work done. |
| `documented` | a check with no row or no reason in this table, a row for no check, and a scope stated otherwise than the check states it | A claim about every check is worth what holds it to every check. |
| `mutation` | statements a shipped test does not pin | A test that passes whether or not its function does anything promises the reader what it does not hold. |
| `controls` | that every branch that can fail a run, except those exempted, still fails on the defect it owns and no other branch does, with each exemption naming its reason | A check that cannot fail looks exactly like a check that passes. |

### Searching as a reader would

`self-application` runs a Check's patterns with `rg`, the tool its reader runs them with. Compiled
by Python's `re` instead, `[[:space:]]` is a set of characters, then a literal bracket, and the
pattern can never fire. A pattern `rg` rejects is a failure, never retried as a fixed string, since
a broken pattern read as a literal matches nothing and reports clean.

Each example is a file of its own, because `--multiline` matches across whatever it is given and a
corpus in one file has hits that straddle two examples. A pattern matches the code of each line,
unless it holds the language's comment token, since a Check that searches for a comment means the
comment.

A hit counts by what shipped it. An `rg` command that decides fails the run. A pattern in prose, or
a Check listed in its profile's `not_decisive`, leaves a note, and so does a pattern with more hits
than `judgment` allows, which enumerates rather than accuses. Each `not_decisive` entry quotes the
Check it is about, so a Check that is rewritten cannot leave an entry silencing it.

### Negative controls

`controls` copies the tree once per control, injects one defect, and asserts that the branch the
control names reports a failure and that no other branch of the check does. Every branch that can
fail a run has one control or one stated exemption, and `pytest` runs the same table, a test per
control. A control whose defect no longer fits the text it edits fails too. A probe in a function
Zig never analyzes finds every symbol present, a made-up one included; clippy exits 0 on a warning,
so a lint table that is half `warn` reads clean. Only a defect that must be reported tells such a
check from one that works.

Two kinds of finding have no check, because a check people learn to route around is worse than none.
A summary that cites the wrong rule cannot be told from one that says the right rule in other words.
A title that no longer describes its rule scores no lower against it than a good one does, since a
title and its statement deliberately do not repeat each other. Both are caught by reading.

### Formatting

`fmt` brings a skill to its normal form. It rewrites each shared passage from its template, keeping
what the standard wrote in the passage's free regions. It prints every file: each paragraph filled
one way, every citation bare, each rule's parts in order, and sections 2 and 4 and the migration
command rendered from what they project. Then it writes each example to a file of its own, runs the
language's formatter over it and puts the result back in the fence it came from, so an example is
wrapped where its reader's own formatter would wrap it. What `fmt` cannot place, such as a block
that is no part of a rule, stays where it is, and a check reports it. A second run changes nothing.

### Revising rules

Rules are numbered densely, so a renumbering reuses IDs: the old `-03` becomes `-02` while another
rule becomes `-03`. A chain of replacements would turn each overlap into a citation of the wrong
rule that reads exactly like a right one. So merging, demoting, removing, moving and renumbering
rules, and renaming chapters, are one operation, `revise`, and a citation is never rewritten by
hand.

A plan is a JSON object from the ID of each rule it changes to what the rule becomes:

| Value | The rule |
|---|---|
| `{"merge": "<rule ID>"}` | is merged into another |
| `{"remove": "<reason>"}` | is removed |
| `{"lint": ["<tool>", "<lint>"]}` | is a tool row its standard already has |
| `{"rows": [["<tool>", "<lint>", "<level>", "<forbids>"]]}` | becomes a new tool row |
| `{"move": "<chapter>", "after": "<rule ID>"}` | moves after a rule of another chapter |
| `{"move": "<chapter>", "after": "## <section>"}` | moves to the start of a section there |

Dense renumbering then closes the gaps, and one pass from one map rewrites every citation in the
skills, the abstract standard, `src/`, `tests/` and this file. A move carries the rule's contents
line and its section 4 line, and gives it the family code of its new chapter; a chapter the standard
does not ship is created, with a `TODO` for its `Scope:` that `skeleton` fails until it is written,
and a chapter left empty is deleted. Rules moved after one rule keep the plan's order. `renumber` is
a revision with no plan, and `demote` one with a plan.

`revise` refuses, and writes nothing, while a citation names a rule the plan takes away, since only
a person can say what it should name instead, and while a citation names an ID that no rule holds
and that the renumbering would give to one. For the same reason no shared passage cites a rule:
`fmt` would write back the citation `revise` had to remove. A revision followed by its inverse
restores every byte, which the tests hold on copies of the shipped standards.

Each revision adds a table to the standard's `references/renames.md`: the range each family ran
before it, and the rule, tool row or removal that each changed ID became. Only the migration chapter
names that file, so a reader holding an old ID finds it and nobody else loads it.

### The eval suite

`plugins/style-standards/evals/` is the suite `claude plugin eval` runs, and `agent-skill evals`
writes it from the standards and each profile's selection. Each standard has three kinds of case:

- a *review* of a selected rule's verified BAD example, which passes when the reply cites the rule;
- a *migration* of a selected `gone` spelling, which passes when the reply gives its replacement and
  cites the row's rule;
- one *negative* case, the first review prompt of a standard in another language, which passes when
  this skill does not fire.

Every grader is a regex over the reply or a count of a tool's calls, so no case calls a judge. No
check and no test runs the suite, since each case is a model session on its owner's credential. Its
owner runs it with

```bash
claude plugin eval plugins/style-standards --runs 1 --max-cost-usd 20 --no-publish
```

which runs each case with the plugin and without it, and starts no more once its estimate reaches
$20. `--tag python-style` or `--tag negative` runs a part. The report goes to
`plugins/style-standards/evals/results/`, which git ignores.

### The harness keeps the standard it ships

`pyproject.toml` extends python-style's `assets/ruff.toml`, and `ty` runs under its
`assets/ty.toml`, on the interpreter the standard names. `tests/test_own_standard.py` runs both
tools over `src/` and `tests/` and lists the one relaxation, `print` in `cli.py`, with its reason.

The CI is that standard's workflow too: `self-application` holds each step that `check.yml` and
`package.yml` share with python-style's `assets/ci.yml` to the asset's action, commit, inputs and
command. The `fast` job, on every pull request and push to `main`, runs every check that compiles no
example, and every test but those that run a toolchain. The `full` job, weekly and on dispatch, runs
all of them.

An action is named by a full commit with its release beside it, `owner/action@<commit>  # v1.2.3`,
since a tag can be moved after review and the code a workflow runs moves with it. A pin that no
exact version in `pyproject.toml` states — uv, Claude Code, an action — is the newest release at
least seven days old. `zig-style` follows the `zig` on this machine, so its pin moves when `pins`
reports that the local compiler has.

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
install stays on its version until that changes. `claude plugin tag plugins/style-standards` tags
the commit `style-standards--v<version>`, and the tag runs `package.yml`, which attaches each skill
to the tag's release as `<name>.skill` and `<name>.zip`: one archive under two names, a folder named
after the skill with `SKILL.md` directly in it, the shape a skill upload takes.

The major version moves when an ID cited under the last one may name another rule or none: a
renumbering, a family removed, or a rule moved to another chapter.

The two manifests state one plugin in two schemas. Antigravity's calls the icon `logo`, takes up to
three `suggestedPrompts` and allows no field it does not name. CI cannot install `agy`, so the
`plugin` check holds that manifest to the schema itself, and to Claude Code's manifest on every
field the two share. The logo is a square of at least 128 pixels with a transparent tenth on each
side, the margin Antigravity's listings ask for, and the description is within the 120 to 160
characters it suggests for a card. Antigravity's marketplace shows the plugin's own `README.md`
before an install, and Claude Code's directory reads it in place of this one.

Antigravity inlines a `SKILL.md` body whole up to 24,000 bytes. `plugin` notes a longer one, which
zig-style's is: a preloaded copy loses its end, and a read on demand takes all of it. Most of the
difference is section 2, the migration table rendered for the target, which a reader is meant to
meet first.
