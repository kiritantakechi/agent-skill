# How a standard is written

The four standards have one shape, state the concepts they share the way one abstract standard does,
and mark each example with what it claims. A name in parentheses after a statement is the check that
holds it, and [the harness](harness.md) says what each check catches.

## One shape

A reader who knows where one standard keeps something finds it in the next.

- `SKILL.md` has one title form, eight sections and fewer than 500 lines, and its section 5 follows
  the review protocol's order (`skeleton`). Its description fills one template in at most 500
  characters: `Use when …. Applies to …. Targets <language> <target>.` (`frontmatter`).
- What every standard says alike — how to read it, the tiers, the marker legend — is one template in
  `src/agent_skill/passages/`. Each `SKILL.md` carries it filled in, because a skill is installed
  alone (`shared-text`).
- A chapter is named from one vocabulary, and its rules carry that word's family code, so
  `errors.md` and `ERR` mean the same thing everywhere. It opens with a title, a `Scope:` paragraph
  and its contents, and ends with `Decided by tools`. Outside section 6, only a `Scope:` paragraph
  names a chapter (`skeleton`).
- A chapter's contents list its sections and their rules, and section 6 counts each family's rules.
  `fmt` renders both, so a rule's tier and title are written once, in its heading (`anatomy`,
  `skeleton`).
- Rule numbers are dense, and `references/renames.md` has a table for each major version that
  changed them, from every ID before it to what the ID is now.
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

## One abstract standard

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

## Block markers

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
