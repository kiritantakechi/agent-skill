# How the harness holds the standards

`agent-skill` reads the four standards, checks them, and rewrites them where a program can do it
better than a person: it prints their normal form, renumbers their rules, and generates their eval
suite. [How a standard is written](standards.md) is what it holds them to.

## One reader per concept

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

## The checks

A check earns its place by catching what every other check lets pass.

| Check | Catches | Why |
|---|---|---|
| `frontmatter` | the block an agent reads first: the spec's keys, the name, and a description that fills the shared template in at most 500 characters, with no count of rules | An agent decides from this block alone whether to load the skill, so a field misshapen here costs the whole of it. |
| `anatomy` | rule shape: its own Why and Check, its parts in one order, a statement that does not restate its title, one GOOD and one BAD at most, a relaxed form only on `[M!]`; contents that are not the rendering of the chapter's sections and rules; duplicate titles and near-duplicate reasons; a citation that dangles, is mis-filed, quoted, behind a path or abbreviated; an ID that runs backwards; a release older than the target; a Check that names a search and runs none; a rule restating the `[M!]` scope; a mandatory title that advises | A rule is applied by its shape: what it says, when to depart from it, how to settle it. A copy of another chapter's text goes stale in silence, a release before the target is history a reader cannot act on, and an abbreviated ID is one that a renumbering cannot rewrite. |
| `skeleton` | the shape every standard shares: the title and its target, the eight sections, chapter names and family codes from one vocabulary, each chapter's title and `Scope:`, the review protocol, section 2's subsections and section 4 as the projections they are, one migration table and the command it generates, `SKILL.md` under 500 lines | Held by imitation, four standards drift into two conventions for naming a chapter, two codes for one concept and three severity models. |
| `shared-text` | a shared passage that is not its template in `agent_skill/passages/`, filled in with the standard's values | Passages copied and edited in place agree only nearly, and no reader can tell a difference that was meant from a slip. |
| `layout` | a file not in canonical form, the text `fmt` prints, at its first differing line; an example's tabs, carriage returns and width; a fence never closed; backticks inside running text; a table row with more cells than its header; and, as notes, a title or code span no line can hold | With one printed form, a diff shows only what changed. GitHub splits a cell at a bare pipe even inside a code span, so `X \| None` breaks its table unless the pipe is escaped. |
| `markers` | a block with no marker, two markers, or one that does not lead it | The marker tells the tools which blocks to compile and which to leave, and one they cannot read leaves out a block without a word. |
| `conventions` | the standard's own rules, over its own examples | An example edited to satisfy one rule can break a rule in another chapter, where nobody editing it is looking. |
| `spelling` | a British form in a standard's prose, or in a comment or docstring of its examples and assets; an identifier is spelled as its API spells it | English spelled two ways makes one word two to anyone searching for it. |
| `prose` | build provenance, a second marker legend, a broken blockquote, a cross-reference by position, a statement dated by its writing | A reader can act on what is true, and not on who checked it or when. A legend restated in each chapter is soon a legend per chapter. |
| `assets` | the files a reader copies: `zig fmt` and `ast-check`, a TOML parse, workflow keys and indentation, and an asset that nothing references | These files are used as they stand, so a defect in one is a defect in every repository that copies it. |
| `lints` | a shipped lint table or `clippy.toml` that is not the one the examples are verified against | An example verified under a weaker table than the reader's teaches code that the reader's build rejects. |
| `concepts` | the abstract standard's own form, and its map: one row per base standard, each naming a rule in the entry's chapter, at a relation its tier obeys, with its reason; every chapter an abstract one's or a declared domain chapter; section 3 opening with the design questions; no skill citing an abstract ID; and, as notes, rules that look alike and that no entry holds | With no one statement of a shared concept, nothing says which of two standards is wrong about it, and nothing notices the standard that has no rule for it. |
| `crossref` | a rule ID that names nothing, cited from another skill, the code or the repository's documents; a delta's departures table, each row's relation, tiers and reason against the rules, and each departing rule's opening against the rows; and the anchor's own patterns, over the delta's examples | A delta is read beside its anchor, so a departure nobody declared, or a citation of the wrong rule, contradicts the page next to it. |
| `self-application` | every `rg` command a Check ships, over every `// verified` block; and each step the repository's workflow shares with python-style's `ci.yml`, against that asset | A standard whose examples fail its own patterns is not a standard. The repository's CI is that standard's workflow too, and a copy that drifts from its asset is the same defect one file over. |
| `toolchain` | a `// verified` block that does not compile, with every declaration analyzed, or whose tests fail; a `gone` migration row that the pinned release still provides | The marker is a claim. Only the compiler can say that the API an example teaches exists. |
| `citations` | a cited lint that the shipped configuration does not enable; a lint the configuration sets one by one without exactly one row; a row of a default lint that does not say why it is listed; a Check that is only a lint; a lint the examples are excused from without a reason | A cited code can be one the configuration disables, one its tool withdrew or one that never existed, and each of them reads as enforced. |
| `plugin` | each host's manifest and the marketplace, against the layout and the skills: `claude plugin validate`, Antigravity's closed schema, the fields the two manifests share, the icon and the logo; a version `CHANGELOG.md` has no section for; and, as a note, a `SKILL.md` body Antigravity would cut when inlined | These files decide what a reader installs, and their mistakes are silent: an icon no field names, a version left behind in one of the two manifests, or a release whose notes say nothing. |
| `pins` | a superseded pin of a Python tool or interpreter, of the Rust toolchain or of Bevy; a Zig pin that is not the local compiler; an asset installing a build the harness did not verify against; a range of `uv_build` that leaves out the uv its workflow installs; an action named by a ref that can move (`movable_action`), by a commit with no release beside it (`unversioned_action`), or handed a version YAML reads as a number (`numeric_version`) | A pin goes stale on a day nobody is watching for, and a note to move it is read by nobody. |
| `dialect` | a pattern carrying syntax from a grammar it will not be read in | `\|` is alternation to `grep` and a literal pipe to `rg`, so a pattern carried over from one to the other matches nothing, and a pattern that matches nothing reports clean. |
| `sensitivity` | an `rg` pattern that none of its rule's fixtures shows to fire, and a fixture that no pattern hits; a rule shipping a pattern with no fixture is listed in its profile as unproven, and an entry that stopped being true fails | `self-application` shows that a pattern stays silent on compliant code, which a pattern that can never fire does perfectly. One fixture for a rule of four patterns proves one of them. |
| `evals` | an eval case that is not as the standards generate it, and a selection no case can be built from: a rule with no verified BAD example, or an old spelling that is no `gone` row of the target | A suite kept by hand goes on testing a rule that has changed under it, and a grader seeking text its own prompt holds passes with no work done. |
| `documented` | a check with no row or no reason in this table, a row for no check, and a scope stated otherwise than the check states it | A claim about every check is worth what holds it to every check. |
| `mutation` | statements a shipped test does not pin | A test that passes whether or not its function does anything promises the reader what it does not hold. |
| `controls` | that every branch that can fail a run, except those exempted, still fails on the defect it owns and no other branch does, with each exemption naming its reason | A check that cannot fail looks exactly like a check that passes. |

## Searching as a reader would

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

## Negative controls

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

## Formatting

`fmt` brings a skill to its normal form. It rewrites each shared passage from its template, keeping
what the standard wrote in the passage's free regions. It prints every file: each paragraph filled
one way, every citation bare, each rule's parts in order, and what repeats a rule rendered from it:
each chapter's contents, sections 2 and 4, section 6's counts and the migration command. Then it
writes each example to a file of its own, runs the language's formatter over it and puts the result
back in the fence it came from, so an example is wrapped where its reader's own formatter would wrap
it. What `fmt` cannot place, such as a block that is no part of a rule, stays where it is, and a
check reports it. A second run changes nothing.

## Revising rules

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
skills, the abstract standard, `src/`, `tests/` and the repository's documents. A move gives the
rule the family code of its new chapter, and what lists or counts it is rendered again; a chapter
the standard does not ship is created, with a `TODO` for its `Scope:` that `skeleton` fails until it
is written, and a chapter left empty is deleted. Rules moved after one rule keep the plan's order.
`renumber` is a revision with no plan, and `demote` one with a plan.

`revise` refuses, and writes nothing, while a citation names a rule the plan takes away, since only
a person can say what it should name instead, and while a citation names an ID that no rule holds
and that the renumbering would give to one. For the same reason no shared passage cites a rule:
`fmt` would write back the citation `revise` had to remove. A revision followed by its inverse
restores every byte, which the tests hold on copies of the shipped standards.

A revision is recorded in the standard's `references/renames.md`, in the table of the major version
it ships in: the range each family ran before that version, and the rule, tool row or removal that
each changed ID became. The tables of earlier versions are carried forward, so each gives what its
IDs are now. Only the migration chapter names that file, so a reader holding an old ID finds it and
nobody else loads it.

## The eval suite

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

## The harness keeps the standard it ships

`pyproject.toml` extends python-style's `assets/ruff.toml`, and `ty` runs under its
`assets/ty.toml`, on the interpreter the standard names. `tests/test_own_standard.py` runs both
tools over `src/` and `tests/` and lists the one relaxation, `print` in `cli.py`, with its reason.

The same file holds what the standard asks of a package's structure and no linter decides: no module
imports one that imports it, a package's root holds only its re-exports, every module constant is
`Final`, and every exception the harness defines is a `HarnessError`.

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
