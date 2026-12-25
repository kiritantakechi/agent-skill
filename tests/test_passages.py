"""The shared templates render for every standard."""

import re

import pytest

from agent_skill import passages
from agent_skill.doc import Doc, ListBlock
from agent_skill.ids import cited
from agent_skill.profiles import bevy_style, rust_style
from agent_skill.toolchains import toolchain_for
lazy from agent_skill.lang.rust import RustCrate
lazy from agent_skill.model import Skill


@pytest.mark.parametrize("passage", passages.PASSAGES, ids=lambda p: p.template)
def test_every_template_fills_every_slot_for_every_standard(
    passage: passages.Passage, skills: list[Skill]
) -> None:
    for skill in skills:
        rendered = str(Doc(None, passages.render(passage, passages.slots(skill))))
        assert not re.search(r"\{[a-z_]+\}", rendered), (skill.name, passage.template)


def test_an_optional_list_item_leaves_no_gap(skills: list[Skill]) -> None:
    how_to = next(p for p in passages.PASSAGES if p.template == "how-to-use.md")
    for skill in skills:
        steps = passages.render(how_to, passages.slots(skill))[0]
        assert isinstance(steps, ListBlock), skill.name
        printed = str(Doc(None, (steps,)))
        numbers = [int(n) for n in re.findall(r"^(\d+)\. ", printed, re.MULTILINE)]
        assert numbers == list(range(1, len(numbers) + 1)), skill.name
        assert len(numbers) == (5 if skill.profile.delta_step else 4), skill.name


def test_the_title_rendered_is_the_one_each_standard_ships(
    skills: list[Skill],
) -> None:
    """Named by its pin's series: a patch release moves the pin only."""
    for skill in skills:
        assert passages.title(skill).text == skill.typed.title, skill.name


def test_no_template_cites_a_rule() -> None:
    """A rule a shared passage cites is cited in every standard.

    `revise` refuses to take away a cited rule, and `fmt` puts the
    passage back, so nobody could resolve the citation. A renaming of
    the chapter it names would leave it citing no rule.
    """
    for passage in passages.PASSAGES:
        rendered = passage.text().replace("{prefix}", "XS")
        assert list(cited(rendered)) == [], passage.template


def test_the_legend_names_what_each_standards_examples_are_excused_from(
    skills: list[Skill],
) -> None:
    """Read from the toolchain, so the legend cannot drift from the run.

    A standard whose examples are held to all of it says nothing.
    """
    for skill in skills:
        sentence = passages.slots(skill)["excused"]
        toolchain = toolchain_for(skill.profile.toolchain)
        codes = toolchain.excused(skill) if toolchain is not None else {}
        assert bool(sentence) == bool(codes), skill.name
        for code in codes:
            assert f"`{code}`" in sentence, (skill.name, code)


@pytest.mark.parametrize(
    "crate", [rust_style.CRATE, bevy_style.CRATE], ids=["rust", "bevy"]
)
def test_a_rust_example_is_excused_only_from_a_lint_it_is_built_without(
    crate: RustCrate,
) -> None:
    """The legend excuses nothing the examples are still built under."""
    assert {f"rust.{lint}" for lint in crate.excused} <= crate.unverifiable
