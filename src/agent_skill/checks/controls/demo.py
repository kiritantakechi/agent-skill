"""A small standard in normal form, for the controls and the tests.

It keeps every property `anatomy` and `skeleton` hold a standard to, the
normal form's among them, so one edit breaks one: a control on it fires
its branch alone, where an edit to a shipped standard of hundreds of
rules could reach a branch beside its own. A test builds it to try a
check or a command on a standard small enough to read whole.

There are three parts: the standard, a delta on it, and the abstract
standard it realizes. Each is written into a throwaway tree and read
with a profile no skill ships with. Its shared passages are filled by
`passages.rewrite`, as `fmt` fills a shipped standard's, and every file
is printed canonically.
"""

import shutil
lazy from collections.abc import Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill import passages
from agent_skill.abstract import PRINCIPLES
from agent_skill.checks.controls.record import Control
from agent_skill.checks.controls.scratch import each
from agent_skill.doc import canonical
from agent_skill.doc.normal import older
from agent_skill.ids import Pin
from agent_skill.lang.python import PythonSnippet
from agent_skill.layout import ABSTRACT, REFERENCES, SKILL_MD, SKILLS
from agent_skill.model import Skill
from agent_skill.profiles import Delta, Evals, Profile
from agent_skill.profiles.record import listed, rules
lazy from agent_skill.checks.controls.record import Defect, Edited
lazy from agent_skill.report import Branch

# ------------------------------------------------------------------
# the standard

#: The demo's profile: Demo 1.2. It names no language, so no example is
#: compiled or searched; its `text` examples carry markers, which is
#: what its eval selection reads a BAD example by. Its two `rg` patterns
#: are listed unproven, as a shipped standard's are. Its lint
#: configuration is a `ty.toml`, read as Python's toolchain reads one,
#: so the lint bijection has a configuration to hold its rows to; it
#: ships no `ruff.toml`, so nothing is asked of `ruff`.
PROFILE: Final = Profile(
    name="demo-style",
    prefix="DS",
    marked_languages=("text",),
    tools=("democ", "ty"),
    language="Demo",
    verified_as="compiles as written against Demo {pin}",
    strict_scope="library",
    toolchain=PythonSnippet(),
    subject=Pin.parse("demo==1.2.3"),
    unproven=rules("DS-ERR-02", "DS-MIG-01"),
    evals=Evals(review=listed("DS-ERR-01"), migrate=("old_name",)),
)

#: The stages of the review, in §5 and in the protocol's review order.
_STAGES: Final = "1. **Soundness.** Look.\n2. **Errors.** Look.\n"

#: The lines sections 2.1 and 2.2 close with, as `fmt` renders them:
#: where the rows of an older release are.
OLDER_CHANGED: Final = older("DS-MIG", "changed").text
OLDER_GONE: Final = older("DS-MIG", "gone").text

_SKILL_MD: Final = f"""---
name: {PROFILE.name}
description: >-
  Use when writing or reviewing Demo code. Applies to a demo program and its tests.
  Targets Demo 1.2.
---

# Demo Style — 1.2

A demo standard in normal form.

## How to use this standard

## 1. Tiers

**Code is "library"** — if it is published.

## 2. Demo 1.2 reality check

### 2.1 Compiles, and behaves differently

| Old | Demo 1.2 | Rule |
|---|---|---|
| `open()` | returns an error for a missing file | DS-ERR-01 |

{OLDER_CHANGED}

### 2.2 No longer compiles

| Old | Demo 1.2 | Rule |
|---|---|---|
| `old_name` | `new_name` | DS-MIG-01 |

{OLDER_GONE}

### 2.3 What Demo 1.2 gained

- `close()` reports a failed flush as an error (DS-ERR-02).

## 3. Design principles

Subtract.

1. **What can be deleted?** A rule that a tool decides.

## 4. Core rules

- **Errors**
  - DS-ERR-01 [M!] Return an error for a failure the caller can handle
- **Migration**
  - DS-MIG-01 [M] Write the new name of a renamed function

## 5. Review checklist

{_STAGES}
## 6. Reference map

| File | Rule IDs | Covers |
|---|---|---|
| `{REFERENCES}/errors.md` | `DS-ERR` (2) | errors |
| `{REFERENCES}/migration.md` | `DS-MIG` (1) | migration |
| `{passages.REVIEW}` | — | the protocol |

## 7. Bundled assets

None.
"""

_ERRORS: Final = """# Errors

Scope: what a function does when it fails, and how its caller learns of it.
Naming a failure is the naming chapter's.

## Contents

- **Failing**
  - DS-ERR-01 [M!] Return an error for a failure the caller can handle
  - DS-ERR-02 [M] Never stop the program from a library
- Decided by tools

---

## Failing

### DS-ERR-01 [M!] Return an error for a failure the caller can handle

A caller decides what a failure means to it, so the function that meets one reports it.

*Relaxed form:* outside a library, a program may stop where no caller is left to decide.

**Why:** only the caller knows whether a missing file is fatal or expected.

**Check:** read each function that can fail; one that stops the program instead
of returning is the finding.

```text
// verified — GOOD
open(path) -> Result
```

```text
// verified — BAD
open(path) -> File
```

### DS-ERR-02 [M] Never stop the program from a library

Library code returns every failure, as DS-ERR-01 says, and leaves stopping to
the program.

**Why:** a library that stops its host takes the decision from the one place
that can make it.

**Check:** `rg -n 'process::exit' src/` — every hit in library code is the finding.

## Decided by tools

| Tool | Lint | Level | Forbids |
|---|---|---|---|
| ty | `division-by-zero` | error | a division the checker proves is by zero |
"""

_MIGRATION: Final = """# Migration

Scope: the spellings Demo 1.1 and 1.2 renamed or changed, and what replaces each.

## Contents

- **Renamed**
  - DS-MIG-01 [M] Write the new name of a renamed function

---

## Renamed

| Old | Demo 1.2 | Status | Since | Rule |
|---|---|---|---|---|
| `old_name` | `new_name` | gone | 1.2 | DS-MIG-01 |
| `old_flag` | `new_flag` | alias | 1.1 | DS-MIG-01 |
| `open()` | returns an error for a missing file | changed | 1.2 | DS-ERR-01 |

```sh
rg -n -F -w \\
  -e 'old_name' \\
  -e 'old_flag' \\
  .
```

### DS-MIG-01 [M] Write the new name of a renamed function

`old_name()` is `new_name()` now, and only the new name builds.

**Why:** the old name fails the build, so code carried over from an older
release stops at it.

**Check:** `rg -n 'old_name' src/` — every hit is the finding.
"""

#: The shared severity model's rows, each with an example of its own.
_SEVERITIES: Final = "\n".join(
    f"| **{label}** | {said} | an example |" for label, said in passages.SEVERITIES
)

_REVIEW: Final = f"""# Review protocol

## Severity model

| Severity | Meaning | Examples |
|---|---|---|
{_SEVERITIES}
## Review order

{_STAGES}
## Mechanical pass

Run the tools.

## Output format

A table.

## Refactoring a codebase to this standard

In order.
"""

#: Each file of the demo, by its path in the skill.
FILES: Final = frozendict(
    {
        SKILL_MD: _SKILL_MD,
        f"{REFERENCES}/errors.md": _ERRORS,
        f"{REFERENCES}/migration.md": _MIGRATION,
        passages.REVIEW: _REVIEW,
    }
)

#: The configuration the demo ships, by its path in the skill: one lint,
#: set to fail a run, and listed by the errors chapter.
ASSETS: Final = frozendict({"assets/ty.toml": '[rules]\ndivision-by-zero = "error"\n'})


def build(tree: Path) -> Edited:
    """Write the demo under `tree`, and say which files it wrote.

    `tree` is a skills directory, and each path is relative to it.
    """
    return _write(tree, PROFILE, FILES, ASSETS)


def _write(
    tree: Path, profile: Profile, files: Mapping[str, str], assets: Mapping[str, str]
) -> Edited:
    """Write one demo standard under `tree`, and say which files."""
    root = tree / profile.name
    (root / REFERENCES).mkdir(parents=True)
    (root / "assets").mkdir()
    for rel, text in files.items():
        (root / rel).write_text(canonical(text))
    for rel, text in assets.items():
        (root / rel).write_text(text)
    passages.rewrite(Skill(root, profile))
    return tuple(f"{profile.name}/{rel}" for rel in (*files, *assets))


# ------------------------------------------------------------------
# the delta

#: A delta on the demo: Delta 1.2, which departs from one demo rule and
#: defers to it for the rest. Its examples are `text`, the language the
#: anchor's patterns are run over; its `[M!]` is the demo's, scope and
#: all.
DELTA: Final = Profile(
    name="delta-style",
    prefix="DL",
    languages=("text",),
    tools=("democ", "ty"),
    language="Delta",
    verified_as="compiles as written against Delta {pin}",
    strict_scope=PROFILE.strict_scope,
    delta=Delta(
        anchor=PROFILE.name,
        step=f"**Load `{PROFILE.name}` as well** for anything the delta leaves alone.",
    ),
    toolchain=PythonSnippet(),
    subject=Pin.parse("delta==1.2.3"),
    unproven=rules("DL-ERR-02", "DL-MIG-01"),
)

#: The delta's one departure, as its table states it.
DEPARTURE: Final = (
    f"| {PROFILE.name} rule | Relation | {DELTA.name} rule | Tier | Reason |\n"
    "|---|---|---|---|---|\n"
    "| DS-ERR-01 | tightens | DL-ERR-01 | [M!] → [M] | every delta program is a "
    "library, so no caller is ever absent |\n"
)


def _delta(text: str) -> str:
    """Return a demo file as the delta states it: its names and IDs."""
    for old, new in (
        ("DS-", "DL-"),
        (PROFILE.name, DELTA.name),
        ("Demo", "Delta"),
        ("demo standard", "delta standard"),
    ):
        text = text.replace(old, new)
    return text


def _delta_files() -> dict[str, str]:
    """Return the delta's files: the demo's, departing DS-ERR-01."""
    files = {rel: _delta(text) for rel, text in FILES.items()}
    files[SKILL_MD] = (
        files[SKILL_MD]
        .replace("DL-ERR-01 [M!]", "DL-ERR-01 [M]")
        .replace("Subtract.\n", f"Subtract, and depart only here.\n\n{DEPARTURE}")
    )
    errors = f"{REFERENCES}/errors.md"
    files[errors] = (
        files[errors]
        .replace("DL-ERR-01 [M!]", "DL-ERR-01 [M]")
        .replace("A caller decides", "Departs from DS-ERR-01. A caller decides")
        .replace(
            "*Relaxed form:* outside a library, a program may stop where no caller "
            "is left to decide.\n\n",
            "",
        )
        .replace(
            "| ty | `division-by-zero` | error | a division the checker proves is by "
            "zero |",
            "| ty | `possibly-missing-attribute` | warn | an attribute the checker "
            "cannot prove is there |",
        )
    )
    return files


#: The delta's configuration: the demo's lint, set as the demo sets it
#: and so the demo's row, and one of its own, which its row lists.
DELTA_ASSETS: Final = frozendict(
    {
        "assets/ty.toml": (
            '[rules]\ndivision-by-zero = "error"\npossibly-missing-attribute = "warn"\n'
        )
    }
)


def build_delta(tree: Path) -> Edited:
    """Write the delta beside the demo, and say which files it wrote."""
    return _write(tree, DELTA, _delta_files(), DELTA_ASSETS)


#: Every profile a demo standard is read with, by its name.
PROFILES: Final = frozendict({PROFILE.name: PROFILE, DELTA.name: DELTA})


# ------------------------------------------------------------------
# the abstract standard

#: The demo's abstract errors chapter: three entries, the demo's two
#: rules and its one lint row each realizing one, in the template.
_ABSTRACT_ERRORS: Final = f"""# Errors

Scope: what a unit does when it meets a failure, and how its caller learns of it.

## Contents

- **Failing**
  - AS-ERR-01 [M!] Report a failure the caller can handle to the caller
  - AS-ERR-02 [M] Leave stopping the program to the program
  - AS-ERR-03 [M] Never divide by a value proven to be zero

---

## Failing

### AS-ERR-01 [M!] Report a failure the caller can handle to the caller

A caller decides what a failure means to it, so the unit that meets one reports it.

| Standard | Rule | Relation | Tier | Reason |
|---|---|---|---|---|
| {PROFILE.name} | DS-ERR-01 | realizes | [M!] | |

### AS-ERR-02 [M] Leave stopping the program to the program

A library returns every failure it meets, and the program decides whether to stop.

| Standard | Rule | Relation | Tier | Reason |
|---|---|---|---|---|
| {PROFILE.name} | DS-ERR-02 | realizes | [M] | |

### AS-ERR-03 [M] Never divide by a value proven to be zero

A division whose divisor is known to be zero is a defect wherever it stands.

| Standard | Rule | Relation | Tier | Reason |
|---|---|---|---|---|
| {PROFILE.name} | `division-by-zero` | decided | | the checker proves it on its own |
"""

#: The demo's abstract migration chapter: the template, no entry yet.
_ABSTRACT_MIGRATION: Final = """# Migration

Scope: the spellings a release removed or changed, and what replaces each.

## Contents

- Concepts

---

## Concepts
"""

#: The questions the demo's section 3 opens with.
_PRINCIPLES: Final = """# Design principles

Scope: the questions section 3 of every base standard opens with, in this
order, each answered in the standard's own terms.

1. **What can be deleted?** Fewer parts, each of which earns its place.
"""

#: Each file of the demo abstract standard, by its path in `abstract/`.
ABSTRACT_FILES: Final = frozendict(
    {
        "errors.md": _ABSTRACT_ERRORS,
        "migration.md": _ABSTRACT_MIGRATION,
        PRINCIPLES: _PRINCIPLES,
    }
)


def build_abstract(root: Path) -> Edited:
    """Write the demo abstract standard at `root`, in place of any.

    `root` is the repository the demo's skills sit in, and the paths
    returned are relative to it. A control's copy holds the shipped
    abstract standard, whose entries name no demo rule, so it goes.
    """
    target = root / ABSTRACT
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    for rel, text in ABSTRACT_FILES.items():
        (target / rel).write_text(canonical(text))
    return tuple(f"{ABSTRACT}/{rel}" for rel in ABSTRACT_FILES)


# ------------------------------------------------------------------
# a control on the demo

# The demo's files and the delta's, each by its path from the root.
DEMO: Final = (SKILLS / PROFILE.name).as_posix()
DEMO_MD: Final = f"{DEMO}/{SKILL_MD}"
DEMO_ERRORS: Final = f"{DEMO}/{REFERENCES}/errors.md"
DEMO_MIGRATION: Final = f"{DEMO}/{REFERENCES}/migration.md"
DELTA_MD: Final = f"{SKILLS / DELTA.name}/{SKILL_MD}"
DELTA_ERRORS: Final = f"{SKILLS / DELTA.name}/{REFERENCES}/errors.md"

#: The Check of the demo's DS-ERR-02.
EXIT_CHECK: Final = (
    "**Check:** `rg -n 'process::exit' src/` — every hit in library code is the "
    "finding."
)

#: The one row of the demo's `Decided by tools`.
DECIDED_ROW: Final = (
    "| ty | `division-by-zero` | error | a division the checker proves is by zero |\n"
)


def built(root: Path) -> Edited:
    """Write the demo among the skills of a copy rooted at `root`."""
    return _from_root(build(root / SKILLS))


def built_delta(root: Path) -> Edited:
    """Write the delta among the skills of a copy rooted at `root`."""
    return _from_root(build_delta(root / SKILLS))


def _from_root(edited: Edited) -> Edited:
    """Return paths under the skills directory, from the root."""
    return tuple((SKILLS / rel).as_posix() for rel in edited)


def on_demo(
    branch: Branch,
    inject: Defect,
    also: Mapping[Branch, str] | None = None,
    profiles: Mapping[str, Profile] | None = None,
) -> Control:
    """Return a control that breaks the demo, written into the copy.

    `profiles` reads a standard of it with a profile other than its own.
    """
    read = {**PROFILES, **(profiles or {})}
    return Control(branch, each(built, inject), also or {}, read)


def on_delta(
    branch: Branch, inject: Defect, also: Mapping[Branch, str] | None = None
) -> Control:
    """Return a control that breaks the demo's delta."""
    return on_demo(branch, each(built_delta, inject), also)
