"""Rule anatomy: what a rule is made of, and that the map still fits."""

import itertools
import re
from collections import Counter, defaultdict
lazy from collections.abc import Iterable, Iterator, Mapping
lazy from typing import Final

from agent_skill import passages, vocabulary
from agent_skill.checks.record import check, per_skill
from agent_skill.doc import (
    CODE_SPAN,
    Divider,
    Fence,
    Heading,
    ListBlock,
    Paragraph,
    Quote,
    Table,
    printed,
    text_of,
)
from agent_skill.doc.chapter import LABEL, ORDER, RELAXED, WHY, Element, citing
from agent_skill.doc.normal import qualified, quoted, runs
from agent_skill.examples import Marker, marker_line
from agent_skill.ids import (
    DASH,
    FAMILY,
    NUMBER,
    RuleId,
    Tier,
    cited,
    releases,
    rule_id,
)
from agent_skill.report import Branch, Finding, Level
lazy from agent_skill.doc import Block
lazy from agent_skill.doc.chapter import Entry, Rule
lazy from agent_skill.ids import Location
lazy from agent_skill.model import Chapter, Skill

#: Words that carry no signal when comparing two rationales.
STOP: Final = frozenset(
    [
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "to",
        "in",
        "is",
        "it",
        "for",
        "that",
        "this",
        "be",
        "are",
        "as",
        "with",
        "on",
        "not",
        "you",
        "your",
        "which",
        "what",
        "when",
        "its",
        "than",
        "then",
        "so",
        "but",
        "if",
        "by",
        "at",
        "from",
        "can",
        "cannot",
    ]
)

#: Above this overlap with its own statement, a Why says the rule again
#: rather than giving a reason for it.
RESTATES: Final = 0.42

#: A Why or Check this short or shorter is not compared for
#: near-duplicates.
SHORT_SECTION: Final = 60

#: Above this overlap, two Whys or two Checks are one text kept twice.
NEAR_DUPLICATE: Final = 0.45

# The branches a finding of this check comes from.
BOLD_DEFINITIONS: Final = Branch("anatomy", "bold_definitions", Level.FAIL)
DUPLICATE: Final = Branch("anatomy", "duplicate", Level.FAIL)
CONTENTS_MISSING: Final = Branch("anatomy", "contents_missing", Level.FAIL)
CONTENTS_TIER: Final = Branch("anatomy", "contents_tier", Level.FAIL)
CONTENTS_TITLE: Final = Branch("anatomy", "contents_title", Level.FAIL)
NO_RELAXED: Final = Branch("anatomy", "no_relaxed", Level.FAIL)
RELAXED_LABEL: Final = Branch("anatomy", "relaxed_label", Level.FAIL)
RELAXED_ORDER: Final = Branch("anatomy", "relaxed_order", Level.FAIL)
RESTATES_RULE: Final = Branch("anatomy", "restates", Level.FAIL)
CONTENTS_ORDER: Final = Branch("anatomy", "contents_order", Level.FAIL)
SHARED_TITLE: Final = Branch("anatomy", "shared_title", Level.FAIL)
UNSTATED: Final = Branch("anatomy", "unstated", Level.FAIL)
ABBREVIATED: Final = Branch("anatomy", "abbreviated", Level.FAIL)
DANGLING: Final = Branch("anatomy", "dangling", Level.FAIL)
MISSING_FILE: Final = Branch("anatomy", "missing_file", Level.FAIL)
WRONG_CHAPTER: Final = Branch("anatomy", "wrong_chapter", Level.FAIL)
MAP_TOTAL: Final = Branch("anatomy", "map_total", Level.FAIL)
MAP_FAMILY: Final = Branch("anatomy", "map_family", Level.FAIL)
NEAR_DUPLICATE_TEXT: Final = Branch("anatomy", "near_duplicate", Level.FAIL)
JUNK: Final = Branch("anatomy", "junk", Level.NOTE)
BELOW_TARGET: Final = Branch("anatomy", "below_target", Level.FAIL)
WHY_LENGTH: Final = Branch("anatomy", "why_length", Level.FAIL)
NUMBERING: Final = Branch("anatomy", "numbering", Level.FAIL)

# The branches of the normal form (`_normal_form`).
RESTATED_TITLE: Final = Branch("anatomy", "restated_title", Level.FAIL)
ELEMENT_ORDER: Final = Branch("anatomy", "element_order", Level.FAIL)
STRAY: Final = Branch("anatomy", "stray", Level.FAIL)
POLARITY: Final = Branch("anatomy", "polarity", Level.FAIL)
RELAXED_TIER: Final = Branch("anatomy", "relaxed_tier", Level.FAIL)
QUOTED_CITATION: Final = Branch("anatomy", "quoted_citation", Level.FAIL)
PATH_CITATION: Final = Branch("anatomy", "path_citation", Level.FAIL)
PROSE_GREP: Final = Branch("anatomy", "prose_grep", Level.FAIL)
LOCAL_SCOPE: Final = Branch("anatomy", "local_scope", Level.FAIL)
ADVICE_TITLE: Final = Branch("anatomy", "advice_title", Level.FAIL)


def shingles(s: str, n: int = 4) -> set[tuple[str, ...]]:
    """Return each run of `n` words in `s`, minus stop words."""
    words = [w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP]
    return {tuple(words[i : i + n]) for i in range(max(0, len(words) - n + 1))}


def overlap[T](a: set[T], b: set[T]) -> float:
    """Return `a` and `b`'s Jaccard index; 0.0 when either is empty."""
    return len(a & b) / len(a | b) if a and b else 0.0


@check("anatomy", "rule anatomy, ToC agreement, cross-references")
@per_skill
def anatomy(skill: Skill) -> Iterator[Finding]:
    """Check each rule's shape, and every map and citation of rules."""
    seen: dict[RuleId, str] = {}
    titles: dict[str, list[RuleId]] = defaultdict(list)
    parts: dict[tuple[RuleId, str], str] = {}

    for chapter in skill.chapters:
        if _bold_definitions(chapter, skill.prefix):
            yield Finding(
                "bold-inline rule definitions", chapter.where(), BOLD_DEFINITIONS
            )
        toc = _toc(chapter)
        for rule in chapter.typed.rules:
            if rule.id in seen:
                yield Finding(
                    f"duplicate {rule.id}, also in {seen[rule.id]}",
                    chapter.where(rule.line),
                    DUPLICATE,
                )
            seen[rule.id] = chapter.name
            titles[rule.title].append(rule.id)
            yield from _rule(chapter, rule, toc)
            for label, part in (("Why", rule.why), ("Check", rule.check)):
                if part:
                    parts[rule.id, label] = _said(part)

    yield from structural(skill)
    yield from _contents_order(skill)
    yield from _unique_titles(skill, titles)
    yield from _dangling(skill)
    yield from _paths(skill, seen)
    yield from _abbreviated(skill)
    yield from _counts(skill)
    yield from _near_duplicates(skill, parts)
    yield from _normal_form(skill)


def _toc(chapter: Chapter) -> dict[RuleId, Entry]:
    """Return the chapter's contents entries, by the ID each lists."""
    contents = chapter.typed.contents
    return {e.id: e for e in contents.entries} if contents is not None else {}


def _said(part: Iterable[Block]) -> str:
    """Return a labeled part's words on one line, less its label."""
    return " ".join(text_of(part).split()[1:])


def _bold_definitions(chapter: Chapter, prefix: str) -> bool:
    """Return whether a paragraph defines a rule: a bold ID first.

    A bold ID inside a paragraph is a citation, wherever filling happens
    to break its line.
    """
    return any(
        isinstance(block, Paragraph) and _opens_bold_id(block.text, prefix)
        for block in chapter.doc.blocks
    )


def _opens_bold_id(text: str, prefix: str) -> bool:
    """Return whether `text` opens with a bold ID of this standard."""
    inner, bold, _ = text.removeprefix("**").partition("**")
    rid = RuleId.try_parse(inner) if text.startswith("**") and bold else None
    return rid is not None and rid.standard == prefix


#: How a rule states what an `[M!]` relaxes to, in any spelling. The one
#: right is `RELAXED`, in the statement, so a reader meets the relaxed
#: reading before the reason. It may open a paragraph or sit inside one,
#: so it is looked for in the text of each block.
_RELAXED: Final = re.compile(r"\*{1,2}Relaxed\s+form:?\*{1,2}:?")


def _rule(
    chapter: Chapter, rule: Rule, toc: Mapping[RuleId, Entry]
) -> Iterator[Finding]:
    """Check a rule against its contents line, tier and parts."""
    where = chapter.where(rule.line)
    entry = toc.get(rule.id)
    if entry is None:
        yield Finding(
            f"{rule.id} missing from the chapter contents", where, CONTENTS_MISSING
        )
    elif entry.tier != rule.tier:
        yield Finding(f"{rule.id} contents tier != heading tier", where, CONTENTS_TIER)
    elif entry.title != rule.title:
        yield Finding(
            f"{rule.id} contents title != heading title", where, CONTENTS_TITLE
        )

    yield from _relaxed(rule, where)
    yield from _shape(rule, where)

    if rule.why and rule.check:
        a, c = shingles(text_of(rule.statement)), shingles(_said(rule.why))
        if overlap(a, c) > RESTATES:
            yield Finding(
                f"{rule.id} Why merely restates the rule", where, RESTATES_RULE
            )


def _relaxed(rule: Rule, where: Location) -> Iterator[Finding]:
    """Check an `[M!]` rule's relaxed form: stated, labeled, first."""
    found = next(
        (
            (i, m)
            for i, block in enumerate(rule.body)
            if (m := _RELAXED.search(text_of((block,))))
        ),
        None,
    )
    why = next(
        (
            i
            for i, b in enumerate(rule.body)
            if isinstance(b, Paragraph) and b.text.startswith(WHY)
        ),
        None,
    )
    if found is None:
        if rule.tier is Tier.M_BANG:
            yield Finding(f"{rule.id} is [M!] with no relaxed form", where, NO_RELAXED)
    elif (label := " ".join(found[1].group(0).split())) != RELAXED:
        yield Finding(
            f"{rule.id} labels its relaxed form `{label}`; the label is `{RELAXED}`",
            where,
            RELAXED_LABEL,
        )
    elif why is not None and found[0] >= why:
        yield Finding(
            f"{rule.id}'s relaxed form follows its Why; it is part of the "
            "statement, so it comes first",
            where,
            RELAXED_ORDER,
        )


def _contents_order(skill: Skill) -> Iterator[Finding]:
    """Check that the contents list keeps the chapter's order."""
    for chapter in skill.chapters:
        listed = list(_toc(chapter))
        if listed and listed != [r.id for r in chapter.typed.rules]:
            yield Finding(
                "contents order != heading order", chapter.where(), CONTENTS_ORDER
            )


def _unique_titles(
    skill: Skill, titles: Mapping[str, list[RuleId]]
) -> Iterator[Finding]:
    """Check that each title is unique: a title is an anchor."""
    for title, ids in sorted(titles.items()):
        if len(ids) > 1:
            named = ", ".join(str(rid) for rid in ids)
            yield Finding(
                f"{len(ids)} rules share the title {title!r} ({named}); "
                f"a title is an anchor and must be unique",
                skill.at(),
                SHARED_TITLE,
            )


def _shape(rule: Rule, where: Location) -> Iterator[Finding]:
    """Check that a rule states its own Why and Check.

    A rule that only names the rule owning its topic is a second place
    to read and keep in step, and whatever it copies from its owner is
    stated twice. Such a rule merges into its owner.
    """
    if not (rule.why and rule.check):
        which = "Why" if not rule.why else "Check"
        yield Finding(f"{rule.id} states no {which}", where, UNSTATED)


#: A rule ID followed by a bare number that leans on it: `ZS-ASSERT-03,
#: -07 and -20`, or the range `ZS-PERF-09..23`. `revise` rewrites whole
#: IDs only, so a bare one would keep its old number and name another
#: rule. Matched in a block's text, which the document model keeps
#: whole.
_ABBREVIATED: Final = re.compile(
    rf"\b{rule_id()}"
    rf"(?:(?:,\s*|\s+(?:and|or)\s+|\s*/\s*)-{NUMBER}\b|(?:\.\.|{DASH}){NUMBER}\b)+"
)


def _abbreviated(skill: Skill) -> Iterator[Finding]:
    """Check that cited IDs are whole, for a renumbering to follow.

    A line is counted in its block as printed, which is the file's own
    line in every file `layout` passes.
    """
    for path, doc in skill.docs.items():
        for block in citing(doc):
            text = text_of((block,))
            for m in _ABBREVIATED.finditer(text):
                yield Finding(
                    f"`{m.group(0)}` abbreviates rule IDs, which a renumbering "
                    "cannot follow; write each in full",
                    skill.at(path, block.line + text.count("\n", 0, m.start())),
                    ABBREVIATED,
                )


def _dangling(skill: Skill) -> Iterator[Finding]:
    """Check that an id cited in the skill names a rule it defines."""
    named = {
        rid
        for doc in skill.docs.values()
        for block in citing(doc)
        for rid in cited(text_of((block,)), skill.prefix)
    }
    for rid in sorted(named - skill.ids):
        yield Finding(f"dangling reference {rid}", skill.at(), DANGLING)


def _paths(skill: Skill, home: Mapping[RuleId, str]) -> Iterator[Finding]:
    """Check that a named file exists and holds the id it is cited for.

    A citation may break across lines, as filling breaks any paragraph,
    but never across a blank line, which ends the paragraph. Its line is
    counted as `_abbreviated` counts one.
    """
    near = re.compile(
        rf"`references/([a-z0-9-]+\.md)`(?:[^`\n]|\n(?![ \t]*\n)){{0,40}}?"
        rf"({rule_id(skill.prefix)})"
    )
    for path, doc in skill.docs.items():
        texts = [(block.line, text_of((block,))) for block in doc.blocks]
        for _, text in texts:
            for ref in re.findall(r"`((?:references|assets)/[A-Za-z0-9._-]+)`", text):
                if not skill.asset(ref).exists():
                    yield Finding(f"missing file {ref}", skill.at(path), MISSING_FILE)
        for line, text in texts:
            for m in near.finditer(text):
                actual = home.get(RuleId.parse(m.group(2)))
                if actual is not None and actual != m.group(1):
                    yield Finding(
                        f"says {m.group(1)} for {m.group(2)}, which lives in {actual}",
                        skill.at(path, line + text.count("\n", 0, m.start())),
                        WRONG_CHAPTER,
                    )


def _counts(skill: Skill) -> Iterator[Finding]:
    """Check the reference map's counts, per family and in total.

    A count is written after its family, `` `RS-ERR` (12) ``.
    """
    pre = skill.prefix
    total = len(skill.chapter_rules)
    section = skill.typed.section(passages.MAP)
    text = "\n".join(_prose(section.lead)) if section is not None else ""
    found = re.findall(rf"`{re.escape(pre)}-({FAMILY})` \((\d+)\)", text)
    per = [int(n) for _, n in found]
    if sum(per) != total:
        yield Finding(
            f"reference-map counts sum to {sum(per)}, actual {total}",
            skill.at(),
            MAP_TOTAL,
        )

    stated = dict(found)
    actual = Counter(r.id.family for r in skill.chapter_rules)
    for family in sorted(set(stated) | set(actual)):
        want = int(stated[family]) if family in stated else None
        got = actual.get(family)
        if want != got:
            yield Finding(
                f"{pre}-{family} stated {want}, actual {got}", skill.at(), MAP_FAMILY
            )


def _near_duplicates(
    skill: Skill, parts: Mapping[tuple[RuleId, str], str]
) -> Iterator[Finding]:
    """Refuse two rules sharing a Why or a Check, and shipped junk."""
    shingled = {k: shingles(v) for k, v in parts.items() if len(v) > SHORT_SECTION}
    for (k1, a), (k2, b) in itertools.combinations(shingled.items(), 2):
        if k1[1] == k2[1] and overlap(a, b) > NEAR_DUPLICATE:
            yield Finding(
                f"near-duplicate {k1[1]} in {k1[0]} / {k2[0]}",
                skill.at(),
                NEAR_DUPLICATE_TEXT,
            )

    for junk in (".git", ".DS_Store", "*.pyc", "__pycache__"):
        if list(skill.root.rglob(junk)):
            yield Finding(f"{junk} present in the skill tree", skill.at(), JUNK)


#: A Why is a reason, not an essay. Longer than this, and the excess
#: belongs in the rule's statement, in an example, or in a second rule.
WHY_LINES: Final = 3


def _prose(blocks: Iterable[Block]) -> Iterator[str]:
    """Yield the running text of `blocks`, every example left out.

    A fenced example is content rather than prose, wherever it sits: a
    manifest's `rust-version`, a reproduction on an older release.
    """
    for block in blocks:
        match block:
            case Paragraph() | Heading():
                yield block.text
            case Table(header, _, rows):
                yield from (cell for row in (header, *rows) for cell in row)
            case ListBlock(items):
                yield from (s for item in items for s in _prose(item.blocks))
            case Quote(inner):
                yield from _prose(inner)
            case Fence() | Divider():
                pass


def _below_target(skill: Skill) -> Iterator[Finding]:
    """Yield each rule whose prose names an older release.

    The subject's own versions only, read from the pin: `3.13` in a
    Python 3.15 standard, `0.19` in a Bevy 0.20 one. Code, fenced or
    inline, is content rather than prose. The migration chapter is where
    a standard's history lives, so it is not read.
    """
    pin = skill.profile.pin
    if pin is None:
        return
    target = pin.version.series
    major = target.release[0]
    rules = [
        (rule, chapter.where(rule.line))
        for chapter in skill.chapters
        if chapter.path.stem != vocabulary.MIGRATION
        for rule in chapter.typed.rules
    ]
    for rule, where in rules:
        prose = "\n".join([rule.title, *_prose(rule.body)])
        older = sorted(
            {v for v in releases(CODE_SPAN.sub(" ", prose), major) if v < target}
        )
        if older:
            yield Finding(
                f"{rule.id} names {', '.join(map(str, older))}, below its target "
                f"{target}: a rule speaks of its target, and the "
                "migration chapter keeps the history",
                where,
                BELOW_TARGET,
            )


def structural(skill: Skill) -> Iterator[Finding]:
    """Check the rule-shape half of standard-structure.

    Dense numbering, a short Why, and no release older than the target
    in a rule's prose.
    """
    yield from _below_target(skill)
    for chapter in skill.chapters:
        numbers: dict[str, list[Rule]] = defaultdict(list)
        for rule in chapter.typed.rules:
            numbers[rule.id.family].append(rule)
            lines = [ln for b in rule.why for ln in printed(b) if ln.strip()]
            if len(lines) > WHY_LINES:
                yield Finding(
                    f"{rule.id}'s Why runs {len(lines)} lines; "
                    f"the limit is {WHY_LINES}",
                    chapter.where(rule.line),
                    WHY_LENGTH,
                )
        for rules in numbers.values():
            for i, rule in enumerate(rules, 1):
                rid = rule.id
                if (rid.number, rid.suffix) != (i, ""):
                    yield Finding(
                        f"{rid} should be {RuleId(rid.standard, rid.family, i)}: "
                        "numbers run 01, 02, … with no gap and no suffix",
                        chapter.where(rule.line),
                        NUMBERING,
                    )
                    break


# ------------------------------------------------------------------
# the normal form


def _normal_form(skill: Skill) -> Iterator[Finding]:
    """Hold each rule to one shape, and every citation to a bare ID."""
    for chapter in skill.chapters:
        for rule in chapter.typed.rules:
            where = chapter.where(rule.line)
            yield from _shaped(rule, where)
            yield from _checked(rule, where)
            yield from _one_predicate(rule, where)
    yield from _cited_bare(skill)


def plain(text: str) -> list[str]:
    """Return `text`'s words in lowercase, ticks and emphasis dropped.

    What a title and a statement are compared as: a statement that
    quotes its title's code, or sets a word of it in bold, still says it
    again.
    """
    return [m.group() for m in re.finditer(r"[a-z0-9]+", text.lower())]


def restates(rule: Rule) -> bool:
    """Return whether the rule's statement opens by restating its title.

    The title is the statement's first words, however the sentence goes
    on: "Never use features for mutually exclusive choices." after the
    title of that name, or the same words followed by a colon and a
    list. A statement says what the title cannot fit, or is left out.
    """
    first = rule.parts[0] if rule.parts else None
    if first is None or first.element is not Element.STATEMENT:
        return False
    match first.blocks:
        case (Paragraph() as opening, *_):
            title = plain(rule.title)
            return bool(title) and plain(opening.text)[: len(title)] == title
        case _:
            return False


def disorder(rule: Rule) -> tuple[Element, Element] | None:
    """Return the first element stated after one that should follow it.

    The element out of place, and the one it comes after. A stray block
    has no place to be out of, and the relaxed form's place beside the
    Why is `relaxed_order`'s to judge, so neither is compared.
    """
    furthest: Element | None = None
    for part in rule.parts:
        if part.element in {Element.STRAY, Element.RELAXED}:
            continue
        if furthest is not None and ORDER.index(part.element) < ORDER.index(furthest):
            return part.element, furthest
        if furthest is None or ORDER.index(part.element) > ORDER.index(furthest):
            furthest = part.element
    return None


def _stray(rule: Rule) -> str | None:
    """Describe the rule's first stray block for a reader, or None."""
    part = next((p for p in rule.parts if p.element is Element.STRAY), None)
    if part is None:
        return None
    match part.blocks[0]:
        case Heading(text=text):
            return f"the heading `{text}`"
        case Paragraph(text=text) if (label := LABEL.match(text)) is not None:
            return f"the label `{label.group(0)}`, which the shape has no place for"
        case _:
            return "prose after an example"


def _shaped(rule: Rule, where: Location) -> Iterator[Finding]:
    """Check that a rule's parts come in order, and each comes once.

    Out of order is `fmt`'s to fix and reported until it has; a stray
    block, a restated title and a second example of one side are a
    person's.
    """
    if restates(rule):
        yield Finding(
            f"{rule.id}'s statement opens with its title again; a statement says "
            "what the title cannot, or is left out",
            where,
            RESTATED_TITLE,
        )
    if (found := disorder(rule)) is not None:
        late, early = found
        yield Finding(
            f"{rule.id} states its {late.value} after its {early.value}; a rule "
            "states statement, relaxed form, Why, Check, then examples — "
            "`agent-skill fmt` puts them in order",
            where,
            ELEMENT_ORDER,
        )
    if (what := _stray(rule)) is not None:
        yield Finding(
            f"{rule.id} holds {what}; no element of a rule holds it, so it "
            "belongs in the statement, in another rule, or nowhere",
            where,
            STRAY,
        )
    sides = Counter(Marker(marker_line(f.body)).verdict for f in rule.examples)
    if over := [side for side in ("GOOD", "BAD") if sides[side] > 1]:
        yield Finding(
            f"{rule.id} carries {sides[over[0]]} {over[0]} examples; a second "
            "defect is a second rule or a tool row",
            where,
            POLARITY,
        )
    relaxed = any(
        _RELAXED.search(text_of((b,))) for b in rule.body if not isinstance(b, Fence)
    )
    if relaxed and rule.tier is not Tier.M_BANG:
        yield Finding(
            f"{rule.id} is {rule.tier} and states a relaxed form; only an [M!] "
            "rule relaxes, outside section 1's scope",
            where,
            RELAXED_TIER,
        )


#: A Check that names a search in prose: `grep for X`, `search for X`.
#: Read with every code span taken out, so an `rg` command is not one.
_SEARCH: Final = re.compile(
    r"\b(?:grep\w*|rg|ripgrep)\b|\bsearch(?:es|ing)?\s+(?:for|over|through)\b",
    re.IGNORECASE,
)


def _checked(rule: Rule, where: Location) -> Iterator[Finding]:
    """Hold a Check that names a pattern to running it.

    A Check is judgment in prose, or `rg` commands and the finding each
    reports. "grep for `X`" is neither: it reads like a command, and no
    one runs it, `self-application` included.
    """
    said = CODE_SPAN.sub(" ", text_of(rule.check))
    if (m := _SEARCH.search(said)) is not None:
        yield Finding(
            f"{rule.id}'s Check says `{m.group(0)}` and runs nothing; give the "
            "`rg` command and the finding it reports, or state the judgment",
            where,
            PROSE_GREP,
        )


#: Titles that advise rather than command: a mandatory rule's title in
#: the mood of a suggestion.
ADVICE: Final = (
    "Prefer",
    "Consider",
    "Know",
    "Remember",
    "Understand",
    "Treat",
    "Expect",
    "Assume",
    "Budget",
)


def _one_predicate(rule: Rule, where: Location) -> Iterator[Finding]:
    """Check `[M!]`'s scope and that each mandatory title commands.

    A rule that says where `[M!]` applies redefines the tier for itself;
    a condition on its subject belongs in its statement.
    """
    prose = text_of(b for b in rule.body if not isinstance(b, Fence))
    if str(Tier.M_BANG) in prose:
        yield Finding(
            f"{rule.id} restates the {Tier.M_BANG} scope; section 1 states it once, "
            "and a condition on the subject belongs in the statement",
            where,
            LOCAL_SCOPE,
        )
    first = rule.title.split(maxsplit=1)[0] if rule.title else ""
    if rule.tier is not Tier.S and first in ADVICE:
        yield Finding(
            f"{rule.id} is {rule.tier} and its title opens `{first}`; a mandatory "
            "rule commands or prohibits, and only an [S] rule advises",
            where,
            ADVICE_TITLE,
        )


def _cited_bare(skill: Skill) -> Iterator[Finding]:
    """Check that every rule is cited by its bare ID.

    Never quoted, never behind its chapter's path: section 6 maps each
    family to its file. An example's words are code, and a rename
    table's are history; neither is read.
    """
    for path, doc in skill.docs.items():
        for block in citing(doc):
            text = text_of((block,))
            for _, run in runs(block):
                for word in run:
                    for rid in quoted(word):
                        yield Finding(
                            f"`{rid}` is quoted; a rule is cited by its bare ID — "
                            "`agent-skill fmt` unquotes it",
                            skill.at(path, _line(block, text, f"`{rid}`")),
                            QUOTED_CITATION,
                        )
                for _, chapter, rid in qualified(run):
                    yield Finding(
                        f"`{chapter}` {rid} names the chapter; a rule is cited by its "
                        "bare ID, and section 6 maps it to its file — "
                        "`agent-skill fmt` drops the path",
                        skill.at(path, _line(block, text, f"`{chapter}`")),
                        PATH_CITATION,
                    )


def _line(block: Block, text: str, said: str) -> int:
    """Return the line of `block` where `said` first appears in `text`.

    `text` is the block as printed, which is the file's own in every
    file `layout` passes.
    """
    return block.line + text.count("\n", 0, max(text.find(said), 0))
