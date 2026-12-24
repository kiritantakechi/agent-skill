"""The skeleton check, on a conforming standard.

The standard is the demo (`checks.controls.demo`), built to conform and
then broken one way at a time.
"""

lazy from pathlib import Path

import pytest

from agent_skill.checks.anatomy import anatomy, structural
from agent_skill.checks.skeleton import skeleton
from structure_fixture import build, edit, reparse
lazy from agent_skill.model import Skill


@pytest.fixture
def demo(tmp_path: Path) -> Skill:
    return build(tmp_path)


def messages(skill: Skill) -> list[str]:
    return [f.message for f in skeleton.each(skill)]


def test_the_demo_conforms(demo: Skill) -> None:
    assert messages(demo) == []
    assert list(structural(demo)) == []


def test_a_title_naming_another_version(demo: Skill) -> None:
    broken = edit(demo, "SKILL.md", "# Demo Style — 1.2", "# Demo Style — 1.1")
    assert any("the title is" in m for m in messages(broken))


def test_a_renamed_section(demo: Skill) -> None:
    broken = edit(
        demo, "SKILL.md", "## 3. Design principles", "## 3. Design principles — less"
    )
    assert any("section 4 of 8" in m for m in messages(broken))


def test_a_section_out_of_order(demo: Skill) -> None:
    broken = edit(demo, "SKILL.md", "## 4. Core rules", "## 4. Rules")
    assert any("`## 4. Core rules`" in m for m in messages(broken))


def test_a_chapter_named_outside_the_vocabulary(demo: Skill) -> None:
    path = demo.root / "references" / "errors.md"
    path.rename(path.with_name("errors-and-control-flow.md"))
    assert any("not a chapter name" in m for m in messages(reparse(demo)))


def test_a_rule_carrying_another_chapters_code(demo: Skill) -> None:
    broken = edit(demo, "references/errors.md", "### DS-ERR-02", "### DS-TEST-02")
    assert any("whose family is `ERR`" in m for m in messages(broken))


def test_a_chapter_that_does_not_read_as_one(demo: Skill) -> None:
    broken = edit(
        demo,
        "references/errors.md",
        "---\n\n## Failing",
        "---\n\nStray.\n\n## Failing",
    )
    (errors,) = (c for c in broken.chapters if c.name == "errors.md")
    assert errors.refused is not None
    assert errors.typed.rules == ()
    refused = "line 16: a block before the first `##` section"
    assert [m for m in messages(broken) if "does not read" in m] == [
        f"`errors.md` does not read as a chapter: {refused}"
    ]
    assert list(anatomy.each(broken))


def test_a_missing_migration_chapter(demo: Skill) -> None:
    (demo.root / "references" / "migration.md").unlink()
    assert any("references/migration.md" in m for m in messages(reparse(demo)))


def test_an_invented_severity(demo: Skill) -> None:
    broken = edit(
        demo, "references/review-checklist.md", "| **Style** |", "| **Nit** |"
    )
    assert any("severity model" in m for m in messages(broken))


def test_a_review_protocol_missing_a_section(demo: Skill) -> None:
    broken = edit(
        demo,
        "references/review-checklist.md",
        "## Refactoring a codebase to this standard",
        "## Refactoring",
    )
    assert any("protocol's sections" in m for m in messages(broken))


def test_section_five_drifting_from_the_review_order(demo: Skill) -> None:
    broken = edit(demo, "SKILL.md", "2. **Errors.** Look.", "2. **Panics.** Look.")
    assert any("section 5 lists" in m for m in messages(broken))


def test_reference_map_columns_out_of_order(demo: Skill) -> None:
    broken = edit(
        demo, "SKILL.md", "| File | Rule IDs | Covers |", "| File | Covers | Rule IDs |"
    )
    assert any("reference map's columns" in m for m in messages(broken))
