"""Rust as the harness reads it, and the crate a skill's examples make.

Every block of a skill is a module of one crate, compiled under one lint
table: the one the skill ships, which `lint_table` reads.
"""

import re
from dataclasses import dataclass
lazy from collections.abc import Iterator, Mapping
lazy from pathlib import Path
lazy from typing import Final

from agent_skill.ids import Op, Pin
from agent_skill.lang.record import Language
from agent_skill.layout import CHECKOUT
from agent_skill.text import group, unquoted

#: An attribute that makes the item under it a test.
_TEST: Final = re.compile(r"^\s*#\[(?:cfg\(test\)|test)\]")


def inside_tests(body: str) -> set[int]:
    """Return body-line indices inside a test, by brace depth.

    From a `#[cfg(test)]` or `#[test]` to the brace that closes the item
    it marks: a test module, or a test function outside one.
    """
    inside: set[int] = set()
    depth, active, opened = 0, False, False
    for i, line in enumerate(body.split("\n")):
        code = unquoted(LANGUAGE.uncommented(line), LANGUAGE.quotes)
        if not active and _TEST.match(code):
            active, depth, opened = True, 0, False
        if active:
            inside.add(i)
            depth += code.count("{") - code.count("}")
            opened = opened or "{" in code
            if opened and depth <= 0:
                active = False
    return inside


#: A mutant deletes no binding or item declaration: removing one stops
#: the build, so it could only be killed, at the cost of a build.
LANGUAGE: Final = Language(
    "rust",
    suffix=".rs",
    tests=inside_tests,
    kept=(
        *("use ", "let ", "pub ", "const ", "static ", "type ", "fn ", "mod "),
        *("struct ", "enum ", "trait ", "impl ", "extern ", "}"),
        *("assert!", "assert_eq!", "assert_ne!", "debug_assert"),
    ),
)

#: The edition the examples are written in, and the one before it.
EDITION: Final = "2024"
PREVIOUS_EDITION: Final = "2021"

#: The asset whose `[workspace.lints]` is compared.
CARGO: Final = "assets/Cargo.toml"

#: The asset holding clippy's own configuration.
CLIPPY: Final = "assets/clippy.toml"

#: Shared, gitignored, and safe to delete: cargo rebuilds it.
CACHE: Final = CHECKOUT / ".cache" / "target"

#: The lock Cargo takes, with `flock`, on each profile directory of a
#: build directory while it builds there (`debug/.cargo-lock`). Older
#: Cargo took it exclusively; Cargo 1.99 takes it shared, beside an
#: exclusive `.cargo-build-lock`. An exclusive hold on it therefore
#: waits for a build by either to finish, and a build that starts while
#: it is held waits ("Blocking waiting for file lock").
CARGO_LOCK: Final = ".cargo-lock"


#: The Rust release a crate is compiled under unless it says otherwise.
RUST_RELEASE: Final = Pin.parse("rust==1.101")

#: What no extracted crate can carry: a lint about the author's
#: attributes, where the extractor puts one of its own (`INJECTED`) at
#: the crate's root.
ATTRIBUTE_LINTS: Final = frozenset(
    {"clippy.allow_attributes", "clippy.allow_attributes_without_reason"}
)


@dataclass(frozen=True, slots=True)
class Library:
    """The crate a standard is about, pinned exactly, with its features.

    No default features: a standard talks about the API surface, and the
    backends cost minutes of build time to compile examples that never
    run.
    """

    #: As Cargo pins exactly, `bevy=0.20.1`: a caret requirement lets
    #: the resolver pick a release the examples were never compiled
    #: against.
    pin: Pin
    features: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a pin Cargo would not read as one release."""
        if self.pin.op is not Op.CARGO:
            msg = f"a library is pinned as Cargo pins one release: {self.pin}"
            raise ValueError(msg)

    @property
    def family(self) -> str:
        """What each crate it is split into is named from: `bevy_`."""
        return f"{self.pin.tool}_"

    def dependency(self) -> str:
        """Return the library's line under `[dependencies]`."""
        features = ", ".join(f'"{f}"' for f in self.features)
        return (
            f'{self.pin.tool} = {{ version = "{self.pin.op.value}{self.pin.version}", '
            f"default-features = false, features = [{features}] }}"
        )


@dataclass(frozen=True, slots=True)
class RustCrate:
    """The crate one skill's `// verified` blocks are compiled as.

    One per skill rather than one for the language: `bevy-style`'s
    examples need Bevy on the dependency line, and a lint table two
    entries looser than `rust-style`'s.
    """

    name: str
    #: the table the extracted crate is compiled under;
    #: `checks/lints.py` compares it against the one the skill ships in
    #: `assets/Cargo.toml`
    lints: Mapping[str, Mapping[str, str]]
    #: shipped entries the extracted crate legitimately cannot carry
    unverifiable: frozenset[str] = frozenset()
    #: Each lint of `unverifiable` an example visibly breaks, with the
    #: reason, for the reader: `SKILL.md` names them beside the marker
    #: legend. The `allow_attributes` pair is the extractor's own
    #: attribute's, not an example's, so it is not one.
    excused: Mapping[str, str] = frozendict()
    dependencies: tuple[str, ...] = ()
    #: `clippy.toml` beside the manifest; `checks/lints.py` compares it
    #: with the one the skill ships, the same way it compares the lint
    #: table
    clippy: Mapping[str, object] = frozendict()
    #: The Rust release the examples are verified against, at the
    #: precision `rust-version` takes. `pins` compares it with `rustc
    #: -V` and with the newest stable release, at that same precision: a
    #: patch release is not a new target, a minor release is.
    rust: Pin = RUST_RELEASE
    #: the crate the examples are written against, for a standard whose
    #: subject is a library rather than the language
    library: Library | None = None
    #: Each `gone` spelling of a function the edition made `unsafe`, and
    #: a call of it: the spelling names the function, and a call needs
    #: arguments it does not give. The probe compiles the call outside
    #: `unsafe`, under each edition, and only `UNSAFE_CALL` from the
    #: target's verifies the row.
    unsafe_calls: Mapping[str, str] = frozendict()

    @property
    def pin(self) -> Pin:
        """The language release the crate is compiled under."""
        return self.rust

    @property
    def ident(self) -> str:
        """The crate's name as a Rust path spells it."""
        return self.name.replace("-", "_")

    @property
    def target(self) -> Path:
        """Its build directory, which outlives the extraction."""
        return CACHE / self.name

    @property
    def env(self) -> dict[str, str]:
        """A build directory that outlives the extraction, and no more.

        Extraction goes to a fresh temporary directory every run, so
        without this one every run would build the dependency tree from
        scratch, which takes Bevy the better part of a minute a step.
        Keyed by crate name, so two skills with different dependency
        sets do not evict each other.

        Incremental compilation is off: it keeps a session per build of
        this crate, and each run builds it afresh at a new path, so the
        sessions are never read again, gigabytes of them for Bevy. The
        dependencies, which the registry holds, are never incremental.
        """
        return {"CARGO_TARGET_DIR": str(self.target), "CARGO_INCREMENTAL": "0"}

    def profiles(self) -> list[Path]:
        """Return the profile directories Cargo builds in, sorted.

        A directory Cargo builds in is one it locks: `debug`, not `doc`.
        """
        return sorted(lock.parent for lock in self.target.glob(f"*/{CARGO_LOCK}"))

    def superseded(self) -> Iterator[Path]:
        """Yield what earlier builds left in the crate's build folder.

        Each run extracts the crate to a new temporary directory, so
        Cargo hashes it afresh and keeps every earlier build beside the
        new one, until they fill the disk. Its own files only: the
        dependencies' are the build worth keeping, and the next run
        reuses them as they are.
        """
        ident, name = self.ident, self.name
        for profile in self.profiles():
            yield from profile.glob(f"deps/{ident}-*")
            yield from profile.glob(f"deps/lib{ident}-*")
            yield from profile.glob(f"lib{ident}.*")
            yield from profile.glob(f".fingerprint/{name}-*")
            yield from profile.glob(f"incremental/{ident}-*")

    def clippy_toml(self) -> str:
        """Return the `clippy.toml` written beside the manifest."""

        def value(v: object) -> str:
            return (
                str(v).lower()
                if isinstance(v, bool)
                else f'"{v}"'
                if isinstance(v, str)
                else str(v)
            )

        return "".join(f"{k} = {value(v)}\n" for k, v in self.clippy.items())

    def manifest(self) -> str:
        """Return the `Cargo.toml` the extracted crate is built from."""
        lints = "\n".join(
            f"[lints.{section}]\n" + "\n".join(f"{k} = {v}" for k, v in table.items())
            for section, table in self.lints.items()
        )
        library = (self.library.dependency(),) if self.library else ()
        deps = "\n".join((*self.dependencies, *library))
        return (
            f'[package]\nname = "{self.name}"\nversion = "0.1.0"\n'
            f'edition = "{EDITION}"\n'
            f'rust-version = "{self.rust.version}"\n\n[dependencies]\n{deps}\n'
            "\n[workspace]\n\n" + lints + "\n"
        )


def lint_table(text: str, prefix: str = "") -> dict[str, str]:
    """Return a manifest's lint table: `section.lint` -> raw value."""
    out: dict[str, str] = {}
    section: str | None = None
    for line in text.split("\n"):
        if m := re.match(rf"^\[{prefix}lints\.(\w+)\]", line.strip()):
            section = group(m)
            continue
        if line.strip().startswith("["):
            section = None
            continue
        # Never empty when set: `\w+` matched at least one character.
        if section is not None and "=" in line and not line.strip().startswith("#"):
            key, value = line.split("=", 1)
            out[f"{section}.{key.strip()}"] = value.split("#")[0].strip()
    return out
