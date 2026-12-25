"""rust-style's structural reading of a public surface (RS-API-04).

`public_modules` and `public_crates` read a whole example rather than a
line, so each case here is a crate root written out in full.
"""

from agent_skill.examples import Block, Marker
from agent_skill.profiles.rust_style import public_crates, public_modules


def _root(body: str) -> Block:
    """Return `body` as a verified example in the API chapter."""
    return Block("references/api.md", None, 1, body, "rust", Marker("// verified"))


def test_a_crate_published_whole_is_a_second_path() -> None:
    found = [f.message for f in public_crates(_root("pub use regex as re;\n"))]
    assert found == [
        (
            "`pub use regex as re` publishes a whole crate as a module, "
            "a second path to its items (RS-API-04)"
        )
    ]


def test_an_item_published_from_a_crate_is_not_the_crate() -> None:
    assert list(public_crates(_root("pub use regex::Regex;\n"))) == []


def test_a_crate_reexported_inside_a_namespace_is_the_namespace_s_business() -> None:
    body = "pub mod text {\n    pub use regex;\n}\n"
    assert list(public_crates(_root(body))) == []


def test_a_namespace_may_clash_with_a_type_the_root_defines() -> None:
    body = "pub struct Error;\n\npub mod io {\n    pub use crate::reader::Error;\n}\n"
    assert list(public_modules(_root(body))) == []


def test_a_namespace_that_clashes_with_nothing_is_lonely() -> None:
    body = "pub struct Reader;\n\npub mod io {\n    pub use crate::reader::Error;\n}\n"
    found = [f.message for f in public_modules(_root(body))]
    assert found == [
        "`pub mod io` re-exports `Error`, which the root can publish itself (RS-API-04)"
    ]
