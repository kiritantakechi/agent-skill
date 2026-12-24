# check-execution Specification

## Purpose

How the harness runs what a standard ships: the one regex dialect every Check is written in and the
one tool that runs it, the pins the run rests on, and the one signature and one driver through which
every check, toolchain step and mutant reports.

## Requirements

### Requirement: One dialect across every skill

Every executable pattern a rule ships SHALL be written in a single regex dialect, and that dialect
SHALL be the one the named tool applies by default. A rule SHALL NOT select a dialect by the
presence or absence of a flag, and the standard SHALL NOT contain two patterns whose meaning depends
on which spelling of the same tool ran them.

#### Scenario: A rule ships an executable pattern

- **WHEN** a rule's Check names a command a reader is expected to run
- **THEN** the pattern is written in the tool's default dialect, and the same text pasted into the
  reader's shell means what the standard says it means

#### Scenario: A pattern uses a construct the dialect does not define

- **WHEN** a pattern relies on syntax outside the single dialect — a backreference, a lookaround, or
  an escape whose meaning is inverted between grammars
- **THEN** the standard is non-conforming, because the pattern's behavior depends on which engine
  reads it

#### Scenario: Two skills express the same predicate

- **WHEN** two skills ship a check for the same shape of defect
- **THEN** both are written in the same dialect, so a reader who learns one can read the other

### Requirement: A pattern carries no syntax from a dialect it will not be read in

A pattern SHALL NOT contain an escape whose meaning is inverted between the dialect it is written in
and another a reader may know, and SHALL NOT contain a character the executing tool rejects under
the invocation the standard prints. This SHALL be decided by inspecting the pattern, without
executing it and without reference to any corpus, so that a pattern which cannot match is caught by
its text rather than by its results.

#### Scenario: A pattern carries an escape of basic regular expressions

- **WHEN** a pattern contains `\|`, `\(`, or `\{`, which are alternation and grouping in basic
  regular expressions and literal characters here
- **THEN** the standard is non-conforming, whether or not the pattern currently matches anything

#### Scenario: A pattern contains a raw newline

- **WHEN** a pattern carries a literal newline, because the command it was written in was wrapped
  across a line of the source
- **THEN** the standard is non-conforming: the printed invocation is rejected by the tool, and the
  harness's own invocation accepts it while the alternative that follows the newline can never match

### Requirement: A pattern that could not run or could not match is a failure, never clean

Execution SHALL distinguish *a pattern that ran and found nothing* from *a pattern that could not
run or could not match*. A pattern the engine rejects, a pattern that times out, and a pattern whose
tool is absent SHALL each be reported as a failure. Every consumer of a search result SHALL test for
the absence of an answer explicitly.

#### Scenario: The tool rejects a pattern

- **WHEN** the executing tool exits with its rejected-pattern status
- **THEN** the run reports a failure naming the rule and the pattern, rather than recording zero
  hits

#### Scenario: The tool is not installed

- **WHEN** the tool that executes patterns is absent from the environment
- **THEN** the run reports that nothing executed, rather than reporting every check clean

#### Scenario: A pattern is syntactically valid but inert

- **WHEN** a pattern parses successfully yet cannot match any input — an escape read as a literal
  where alternation was meant, for example
- **THEN** its result reads exactly as a clean check's does, which is why the pattern's own text is
  inspected as well as its results

#### Scenario: A second check consumes the same search

- **WHEN** more than one check runs patterns through the same search
- **THEN** each reports the no-answer case as a failure. A search that could not answer and one that
  answered *nothing* are both falsy, so a test for emptiness would collapse them

### Requirement: An invocation is reproducible across machines

Executing a pattern SHALL NOT be influenced by configuration belonging to the machine or the user
running it. Every invocation SHALL neutralize the tool's own configuration mechanisms, and the
result SHALL depend only on the pattern, the corpus, and the pinned tool version.

#### Scenario: The machine carries a personal tool configuration

- **WHEN** verification runs where the executing tool would read a user-level configuration file
- **THEN** that configuration has no effect on the result, because the invocation disables it

#### Scenario: The same corpus is verified on two machines

- **WHEN** the same patterns and corpus are verified in two environments with the same pinned tool
- **THEN** both produce the same hits

### Requirement: A pattern is matched against one unit of code at a time

Each example the standard ships SHALL be matched as its own unit. A pattern SHALL NOT be able to
match text spanning two units, and the boundary between units SHALL NOT be expressible in a pattern.
A reported hit SHALL identify the unit it occurred in.

#### Scenario: A multi-line pattern is run over the corpus

- **WHEN** a pattern is capable of matching across line boundaries, and two unrelated examples sit
  adjacent in the corpus
- **THEN** it cannot match text drawn from both, because the units are isolated rather than
  concatenated

#### Scenario: A hit is reported

- **WHEN** a pattern matches
- **THEN** the report names the example the match occurred in and where in that example it began,
  rather than an offset into an aggregate that has no independent meaning

### Requirement: A match is a span, not a line

A hit SHALL be represented as the region of text that matched, which may cover more than one line. A
single-line match SHALL be a span of one line, so that one model serves both cases. Anything that
consumes hits — exemptions, reporting, and the decidability classification — SHALL operate on spans.

#### Scenario: A pattern matches across several lines

- **WHEN** a pattern matches a region covering more than one line
- **THEN** the whole region is the hit, and an exemption or report that examines the hit sees all of
  it rather than only the line it began on

#### Scenario: A pattern matches within one line

- **WHEN** a pattern matches text on a single line
- **THEN** it is a span of one line, handled by the same path as any other span

### Requirement: A fixture receives the preparation the corpus does

A fixture a pattern is asserted to match SHALL be prepared exactly as the corpus the same pattern is
run over: comments removed, a line rewritten, a marker blanked.

The two halves answer one question between them: the corpus proves a pattern does not fire on
compliant code, and the fixture proves it fires on the defect. Prepared differently, a pattern can
pass both while being unable to fire on anything the corpus could contain.

#### Scenario: A pattern searches the text without its comments

- **WHEN** a pattern is run against the corpus with comments removed
- **THEN** its fixture is stripped the same way before the assertion, since a fixture whose match
  depends on comment text would certify a pattern the corpus could never fire

#### Scenario: A pattern searches the text as written

- **WHEN** a pattern is one that searches the raw text
- **THEN** its fixture is left as written too, because the rule is that the two agree, not that
  either is always transformed

### Requirement: A respelled pattern finds exactly what it found before

When a pattern's spelling changes and its intent does not, the two spellings SHALL produce identical
sets of matched spans over the same corpus, and any difference SHALL be treated as a defect of the
rewrite. An empty set on both sides SHALL NOT count as evidence. Where many patterns change at once,
the rewrite SHALL be one documented transformation, tested on known pairs of input and output rather
than on what the patterns happen to match.

#### Scenario: A respelling appears to find more

- **WHEN** the new spelling matches lines the old one did not
- **THEN** it is a failure, because a rewrite that broadens is a different check wearing the old
  check's reason

#### Scenario: A respelling appears to find less

- **WHEN** the new spelling matches fewer lines than the old one
- **THEN** it is a failure, since a pattern that silently stops matching reports clean

#### Scenario: Neither spelling matches anything

- **WHEN** a pattern's hits are empty both before and after the rewrite
- **THEN** the rewrite is judged by the pattern's syntax and its fixture, not by the two empty
  results

### Requirement: A tool the harness depends on is named, pinned, and required

Every tool the harness depends on to decide whether a check passes SHALL be named in the standard,
pinned to an exact version, and treated as a required dependency rather than an assumed one. Its
absence SHALL be reported by the same mechanism that reports any other missing required tool. The
same holds for a library the standard's examples are verified against, such as an engine crate. That
library is pinned, and the pin is compared, like a tool's.

#### Scenario: The harness runs where the tool is missing

- **WHEN** verification runs in an environment without a required tool
- **THEN** it reports the tool as unavailable and the affected checks as not run

#### Scenario: A reader adopts a Check

- **WHEN** a reader copies a Check to run against their own code
- **THEN** the standard has told them which tool to install and which version it was verified
  against

#### Scenario: A language toolchain is unpinned

- **WHEN** a standard's examples are compiled by a toolchain, such as `rustc` or `zig`, that no pin
  names
- **THEN** that is the finding an unfindable pin produces, rather than the toolchain being trusted
  at whatever version is installed

### Requirement: A declared pin is verified against the running version and the newest release

The declared pin SHALL be verified against reality in two directions. The version that actually
executes SHALL be compared against the pin, and a mismatch SHALL be reported — a statement that the
standard was verified against a version is false if the harness ran a different one. The pin SHALL
also be compared against the newest release of that tool, and a superseded pin SHALL be reported, so
that moving a pin is a reviewed event rather than a note nobody reads.

#### Scenario: The running version is not the pinned version

- **WHEN** the tool that executes is a different version from the one the pin declares
- **THEN** it is reported as a failure, whichever direction the difference runs, because every claim
  the standard makes about what was verified rests on the two agreeing

#### Scenario: A newer release of a pinned tool exists

- **WHEN** the tool's newest released version is higher than the pinned one
- **THEN** it is reported, naming the available version and what moving the pin requires

#### Scenario: The release list cannot be consulted

- **WHEN** the newest released version cannot be determined — no network, or the index does not
  answer
- **THEN** it is reported as not run rather than as up to date

### Requirement: A pin may follow the local toolchain, and says why

A standard MAY instead declare that its pin follows the local toolchain. For such a pin, the
comparison against the newest release is not made. The comparison against the running version alone
is the signal: once the local toolchain moves past the pin, the mismatch is what reports the pin as
superseded. The declaration SHALL state why the standard follows the local toolchain.

#### Scenario: A pin follows the local toolchain and upstream has moved

- **WHEN** a standard declares that its pin follows the local toolchain, and upstream has released a
  newer version that this machine does not run
- **THEN** nothing is reported, because the standard is verified against what runs here and that has
  not changed

#### Scenario: A pin follows the local toolchain and the local toolchain has moved

- **WHEN** the local toolchain is upgraded past a pin that follows it
- **THEN** the running-version comparison fails, and that failure is the reviewed event that moves
  the pin

#### Scenario: A pin follows the local toolchain without a reason

- **WHEN** a standard declares a local-following pin and gives no reason
- **THEN** the run fails: such a pin stops tracking upstream on purpose, and only its reason says
  why that is acceptable for this standard

### Requirement: A pin comparison never resolves input it did not understand to agreement

Neither the comparison against the running version nor the comparison against the newest release
SHALL answer for input it did not understand. A pin whose source cannot be read and a version that
cannot be parsed SHALL each be reported, and SHALL NOT be resolved to a value that happens to
compare as agreement.

#### Scenario: The pin cannot be found

- **WHEN** a tool the harness requires has no pin to compare against
- **THEN** that is itself the finding; an unfindable pin SHALL NOT be read as agreement

#### Scenario: The declaration holding the pins cannot be read

- **WHEN** the harness runs where the file the pins are declared in is not present — installed as a
  distribution rather than run from its source tree
- **THEN** it reports that the pins could not be consulted, by the same mechanism as an unfindable
  pin, rather than raising

#### Scenario: A version cannot be parsed

- **WHEN** a version reported by a tool or an index does not fit the form the comparison expects
- **THEN** it is reported as not compared, because a value that fails to parse and sorts below every
  real version turns "could not tell" into "the pin is current"

### Requirement: Every check has one signature, and selection filters findings

Every check SHALL be a function from the whole tree to findings. A check about one skill SHALL be
lifted to that signature by one shared combinator. Selecting skills on the command line SHALL run
every check over the whole tree and then keep the findings located in the selected skills or in no
skill; it SHALL NOT change what any check reads. Naming a check or a skill that does not exist SHALL
be an error, never an empty selection.

#### Scenario: A cross-skill check under a selection

- **WHEN** `check --skill bevy-style` runs
- **THEN** `crossref` reads `rust-style` exactly as in an unselected run, and its findings in
  `bevy-style` are reported

#### Scenario: A misspelled check name

- **WHEN** `check --only no-such-check` runs
- **THEN** it exits with a usage error listing the valid names, and never prints that all checks
  passed

### Requirement: One driver runs every step of every toolchain under one policy

One driver SHALL run every step of every toolchain with one policy: a step that fails or times out
is a failure naming the step and the tool's first error line; a mutant that times out is
inconclusive and never counted as killed; a missing tool is reported as not run; an extraction that
yields no unit from a skill that has verified blocks is a failure, because that is an extractor
reporting clean on nothing.

#### Scenario: A formatter times out

- **WHEN** a toolchain's format step exceeds its timeout
- **THEN** it is reported as a failure, never as clean

#### Scenario: An extractor that yields nothing

- **WHEN** a skill has verified blocks and its toolchain extracts no unit from them
- **THEN** it is reported as a failure, never as not run and never as clean

### Requirement: A toolchain is an extraction, its inverse, and the steps and mutants for a unit

Each toolchain SHALL be an extraction and its inverse, such that restoring an extraction reproduces
every block body exactly, plus the steps and mutants for a unit. Formatting an example SHALL be the
composition of extraction, the toolchain's formatter and restoration, for every toolchain.

#### Scenario: Extraction round trip

- **WHEN** any skill's blocks are extracted and immediately restored
- **THEN** every block body is byte-identical to the source

#### Scenario: A new toolchain

- **WHEN** a toolchain is added with an extraction, its inverse and its steps
- **THEN** verification, mutation and formatting work for it with no further code

### Requirement: A mutant deletes only a statement a test could see deleted

Mutation SHALL delete, one at a time, each line of a verified block that holds one whole statement
outside the block's tests, unless the language keeps it. A language SHALL keep a statement that
binds or declares, an assertion, and an equivalent mutant: a statement no well-defined run can tell
from its deletion. Zig SHALL name a store of `undefined` as equivalent, since reading it is illegal.

#### Scenario: A poison write

- **WHEN** a zig example's `deinit` ends with `journal.* = undefined;` and its tests pass
- **THEN** no mutant deletes that line, and mutation reports no survivor at it

#### Scenario: A store a test can see

- **WHEN** a zig example assigns `cli.output = value;` and no test reads `cli.output`
- **THEN** a mutant deletes it, and mutation notes the survivor at its line

#### Scenario: A binding

- **WHEN** a zig example declares `var x: u32 = undefined;`
- **THEN** no mutant deletes it, because the binding is kept before its value is read
