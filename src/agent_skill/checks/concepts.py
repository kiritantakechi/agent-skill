"""The standards held to the abstract standard, and to one another.

A concept two or more standards state is one entry of the abstract
standard, and each base standard answers it in a row: the rule that
realizes it, the relation, the tier and why. This reads the entries and
their rows against the standards, and the standards against each other
where no entry holds them yet.

A pair is derived, never written: two rules that realize one entry,
keyed by rule ID, which `revise` rewrites in `abstract/` with every
other citation. A pair that looks alike and that no entry holds is
noted, for every pair of base standards and for a delta with its anchor.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
lazy from collections.abc import Iterator, Mapping
lazy from typing import Final

from agent_skill import vocabulary
from agent_skill.abstract import PRINCIPLES, Concept, abstract_of, questions, tier_cell
from agent_skill.checks.anatomy import overlap
from agent_skill.checks.record import check
from agent_skill.doc import Table, canonical, walk
from agent_skill.doc.chapter import SCOPE, departures, departures_header, is_scope
from agent_skill.ids import Breach, Location, Relation, RuleId, breaches, cited_lines
from agent_skill.layout import SKILL_MD
from agent_skill.report import Branch, Finding, Level
from agent_skill.sections import numbered
lazy from agent_skill.abstract import Abstract, Realization
lazy from agent_skill.doc.chapter import Rule
lazy from agent_skill.model import Chapter, Skill, Tree

# The branches of the abstract standard's own form.
UNREAD: Final = Branch("concepts", "unread", Level.FAIL)
TEMPLATE: Final = Branch("concepts", "template", Level.FAIL)
CANONICAL: Final = Branch("concepts", "canonical", Level.FAIL)
NUMBERING: Final = Branch("concepts", "numbering", Level.FAIL)
WRONG_FAMILY: Final = Branch("concepts", "wrong_family", Level.FAIL)
ENTRY_SHAPE: Final = Branch("concepts", "entry_shape", Level.FAIL)
INLINE_CODE: Final = Branch("concepts", "inline_code", Level.FAIL)

# The branches of the realization map.
MISSING_ROW: Final = Branch("concepts", "missing_row", Level.FAIL)
DELTA_ROW: Final = Branch("concepts", "delta_row", Level.FAIL)
UNKNOWN_STANDARD: Final = Branch("concepts", "unknown_standard", Level.FAIL)
TWO_RULES_ONE_ENTRY: Final = Branch("concepts", "two_rules_one_entry", Level.FAIL)
TWO_ROWS_ONE_RULE: Final = Branch("concepts", "two_rows_one_rule", Level.FAIL)
NOT_A_RULE: Final = Branch("concepts", "not_a_rule", Level.FAIL)
RELATION: Final = Branch("concepts", "relation", Level.FAIL)
NO_REASON: Final = Branch("concepts", "no_reason", Level.FAIL)
STALE_TIER: Final = Branch("concepts", "stale_tier", Level.FAIL)
WRONG_CHAPTER: Final = Branch("concepts", "wrong_chapter", Level.FAIL)

# The branches of what a skill may say about the abstract standard.
ABSTRACT_CITED: Final = Branch("concepts", "abstract_cited", Level.FAIL)

# The branches of a standard's chapters: abstract, or declared domain.
UNDECLARED_DOMAIN: Final = Branch("concepts", "undeclared_domain", Level.FAIL)
DOMAIN_REALIZES: Final = Branch("concepts", "domain_realizes", Level.FAIL)
DOMAIN_MISSING: Final = Branch("concepts", "domain_missing", Level.FAIL)
DOMAIN_ABSTRACT: Final = Branch("concepts", "domain_abstract", Level.FAIL)

# The branch of the design questions every section 3 opens with.
QUESTIONS: Final = Branch("concepts", "principles", Level.FAIL)

# The detector.
LOOK_ALIKE: Final = Branch("concepts", "look_alike", Level.NOTE)

#: Above this overlap between two titles' three-word runs, the rules
#: look like one concept.
LOOKS_ALIKE: Final = 0.5


@check(
    "concepts",
    "every shared concept stated once, and each standard's realization of it",
)
def concepts(tree: Tree) -> Iterator[Finding]:
    """Check the abstract standard's form, rows, and look-alikes."""
    abstract = abstract_of(tree)
    yield from _form(abstract)
    yield from _rows(abstract, tree)
    yield from _domains(abstract, tree)
    yield from _principles(abstract, tree)
    yield from _cited(abstract, tree)
    yield from _look_alike(abstract, tree)


# ------------------------------------------------------------------
# the abstract standard's form


def _form(abstract: Abstract) -> Iterator[Finding]:
    """Check files are as `fmt` prints them, chapters as templated."""
    for chapter in [*abstract.chapters, *filter(None, (abstract.principles,))]:
        if chapter.text != canonical(chapter.text):
            yield Finding(
                f"`{chapter.name}` is not as `agent-skill fmt` prints it",
                abstract.at(chapter.path),
                CANONICAL,
            )
    for chapter in abstract.chapters:
        where = abstract.at(chapter.path)
        code = vocabulary.code_for(chapter.path.stem)
        if not code:
            yield Finding(
                f"`{chapter.name}` is no chapter the vocabulary names; an abstract "
                "chapter is a vocabulary word's, as a standard's is",
                where,
                UNREAD,
            )
            continue
        if chapter.refused is not None:
            yield Finding(
                f"`{chapter.name}` does not read as a chapter: {chapter.refused}",
                where,
                UNREAD,
            )
            continue
        yield from _template(abstract, chapter)
        for k, rule in enumerate(chapter.typed.rules, 1):
            yield from _entry(abstract, chapter, code, k, rule)


def _template(abstract: Abstract, chapter: Chapter) -> Iterator[Finding]:
    """Check for a title naming the concept, a scope, agreeing contents.

    The template every standard's chapter is in: a title with no family
    code, a `Scope:` paragraph, then a contents list that lists each
    entry by its ID, tier and title, in order.
    """
    typed = chapter.typed
    where = abstract.at(chapter.path)
    said: list[str] = []
    if not typed.title or vocabulary.coded(typed.title, abstract.prefix):
        said.append("a title naming the concept, with no family code")
    if not (typed.scope and is_scope(typed.scope[0])):
        said.append(f"a `{SCOPE}` paragraph saying what it owns")
    listed = (
        None
        if typed.contents is None
        else [(e.id, e.tier, e.title) for e in typed.contents.entries]
    )
    if listed != [(r.id, r.tier, r.title) for r in typed.rules]:
        said.append("contents listing each entry's ID, tier and title, in order")
    if said:
        yield Finding(
            f"`{chapter.name}` is not in the chapter template: it lacks "
            + "; ".join(said),
            where,
            TEMPLATE,
        )


#: A code span: what names a construct of one language.
_CODE: Final = re.compile(r"`[^`]+`")


def _entry(
    abstract: Abstract, chapter: Chapter, code: str, k: int, rule: Rule
) -> Iterator[Finding]:
    """Check an entry's ID, shape, and language-neutral statement."""
    where = abstract.at(chapter.path, rule.line, rule.id)
    if rule.id.standard != abstract.prefix or rule.id.family != code:
        yield Finding(
            f"{rule.id} stands in `{chapter.name}`, whose entries are "
            f"`{abstract.prefix}-{code}`",
            where,
            WRONG_FAMILY,
        )
    if rule.id.number != k or rule.id.suffix:
        yield Finding(
            f"{rule.id} is entry {k} of `{chapter.name}`; an abstract chapter's IDs "
            "are dense, in order",
            where,
            NUMBERING,
        )
    concept = Concept(rule)
    if not concept.shaped:
        yield Finding(
            f"{rule.id} is not a statement and then one realization table; an entry "
            "has no Why, Check or example, which are each realization's own",
            where,
            ENTRY_SHAPE,
        )
    stated = [rule.title, *(p.text for p in concept.statement)]
    if spans := [m.group() for text in stated for m in _CODE.finditer(text)]:
        yield Finding(
            f"{rule.id} states {spans[0]}, a construct of one language; the "
            "construct is a realizing rule's, and the concept all of theirs",
            where,
            INLINE_CODE,
        )


# ------------------------------------------------------------------
# the realization map


def _rows(abstract: Abstract, tree: Tree) -> Iterator[Finding]:
    """Check each entry for one row per base standard, each holding.

    A delta realizes a concept through its anchor, so it has none. A
    rule realizes one concept, so no two entries name it.
    """
    base = {s.name: s for s in tree if not s.profile.anchor}
    deltas = {s.name for s in tree if s.profile.anchor}
    held = {name: _Standard(skill, _home(skill)) for name, skill in base.items()}
    holders: dict[tuple[str, str], list[RuleId]] = defaultdict(list)
    for chapter, concept in abstract.concepts:
        found: dict[str, list[Realization]] = defaultdict(list)
        for row in concept.rows:
            where = abstract.at(chapter.path, row.line, concept.id)
            if row.standard in deltas:
                yield Finding(
                    f"{concept.id} has a row for {row.standard}, a delta, which "
                    "realizes a concept through its anchor's row",
                    where,
                    DELTA_ROW,
                )
            elif (skill := base.get(row.standard)) is None:
                yield Finding(
                    f"{concept.id} has a row for {row.standard!r}, which is no "
                    "standard here",
                    where,
                    UNKNOWN_STANDARD,
                )
            else:
                found[row.standard].append(row)
                yield from _row(abstract, chapter, concept, row, held[skill.name])
                if (named := _named(row, skill, chapter)) is not None:
                    holders[row.standard, named].append(concept.id)
        yield from _answered(abstract, chapter, concept, base, found)
    for (standard, named), entries in holders.items():
        if len(set(entries)) > 1:
            listed = ", ".join(str(e) for e in dict.fromkeys(entries))
            yield Finding(
                f"{standard}'s {named} is the row of {listed}; a rule realizes one "
                "concept, so the entries are one, or the rule states two",
                abstract.at(rule=entries[1]),
                TWO_ROWS_ONE_RULE,
            )


def _answered(
    abstract: Abstract,
    chapter: Chapter,
    concept: Concept,
    base: Mapping[str, Skill],
    found: Mapping[str, list[Realization]],
) -> Iterator[Finding]:
    """Check for exactly one row of the entry per base standard."""
    where = abstract.at(chapter.path, concept.rule.line, concept.id)
    for name in base:
        rows = found.get(name, [])
        if not rows:
            yield Finding(
                f"{concept.id} has no row for {name}; every base standard realizes "
                "a concept, departs from it, or says why its domain has none",
                where,
                MISSING_ROW,
            )
        elif len(rows) > 1:
            yield Finding(
                f"{concept.id} has {len(rows)} rows for {name}; two rules stating one "
                "concept are merged with `revise` before either is its row",
                where,
                TWO_RULES_ONE_ENTRY,
            )


def _home(skill: Skill) -> dict[RuleId, tuple[Rule, Chapter]]:
    """Return each chapter rule of `skill`, and its chapter."""
    return {r.id: (r, c) for c in skill.chapters for r in c.typed.rules}


@dataclass(frozen=True, slots=True)
class _Standard:
    """A base standard, read for its rows: each rule and its chapter."""

    skill: Skill
    home: Mapping[RuleId, tuple[Rule, Chapter]]


def _named(row: Realization, skill: Skill, chapter: Chapter) -> str | None:
    """Return what a row names that no other entry may: rule or lint."""
    relation = row.related
    if relation is None or relation is Relation.ABSENT:
        return None
    if relation.ruled:
        rid = row.rid
        return str(rid) if rid is not None and rid in skill.ids else None
    lint = row.lint
    return f"`{lint}`" if lint in _lints(skill, chapter.path.stem) else None


def _lints(skill: Skill, stem: str) -> set[str]:
    """Return the lints chapter `stem` of `skill` leaves to tools."""
    return {
        row.lint for c in skill.chapters if c.path.stem == stem for row in c.typed.tools
    }


def _row(
    abstract: Abstract,
    chapter: Chapter,
    concept: Concept,
    row: Realization,
    standard: _Standard,
) -> Iterator[Finding]:
    """Check a row: what it names, where that stands, its relation."""
    skill, home = standard.skill, standard.home
    where = abstract.at(chapter.path, row.line, concept.id)
    relation = row.related
    if relation is None:
        yield Finding(
            f"{concept.id}'s row for {row.standard} says `{row.relation}`; a row "
            f"{', '.join(str(r) for r in list(Relation)[:-1])} or "
            f"{list(Relation)[-1]}",
            where,
            RELATION,
        )
        return
    stem = chapter.path.stem
    tier = None
    if relation.ruled:
        found = home.get(row.rid) if row.rid is not None else None
        if found is None:
            yield Finding(
                f"{concept.id}'s row for {row.standard} names {row.rule or 'nothing'}, "
                f"which is no rule of {skill.name}",
                where,
                NOT_A_RULE,
            )
        else:
            rule, held = found
            tier = rule.tier
            if held.path.stem != stem:
                yield _misplaced(skill, concept, rule, held, stem)
    elif relation is Relation.DECIDED and row.lint not in _lints(skill, stem):
        yield Finding(
            f"{concept.id}'s row for {row.standard} is decided by "
            f"{row.rule or 'nothing'}, which no `Decided by tools` row of its "
            f"`{stem}.md` lists",
            where,
            NOT_A_RULE,
        )
    elif relation is Relation.ABSENT and row.rule.strip():
        yield Finding(
            f"{concept.id}'s row for {row.standard} is absent and names {row.rule}; "
            "a domain with no instance has no rule",
            where,
            NOT_A_RULE,
        )
    tiers = {rid: rule.tier for rid, (rule, _) in home.items()}
    if (cell := tier_cell(row, tiers)) is not None and cell != row.tier:
        yield Finding(
            f"{concept.id}'s row for {row.standard} shows `{row.tier}`, and what it "
            f"names is `{cell}` — `agent-skill fmt` renders the cell from the rule",
            where,
            STALE_TIER,
        )
    for breach in breaches(relation, concept.tier, tier, row.reason):
        if breach is Breach.TIER:
            yield Finding(
                f"{concept.id} is {concept.tier}, and {row.standard} {relation} it by "
                f"{row.rule} at {tier}; a rule that {relation} a concept takes "
                f"{relation.asks}, or departs from it with its reason",
                where,
                RELATION,
            )
        else:
            yield Finding(
                f"{concept.id}'s row for {row.standard} says {relation} and gives no "
                "reason; every relation but `realizes` says why",
                where,
                NO_REASON,
            )


def _misplaced(
    skill: Skill, concept: Concept, rule: Rule, held: Chapter, stem: str
) -> Finding:
    """Return a rule that realizes an entry from outside its chapter.

    Its own domain's chapter, or another concept's: either way the
    entry's chapter is the concept's address, and `revise` moves it.
    """
    feature = skill.profile.domain.get(held.path.stem)
    if feature is not None:
        return Finding(
            f"{rule.id} realizes {concept.id} from `{held.name}`, a domain chapter "
            f"{feature} owns; a domain chapter realizes no concept, and the rule "
            f"belongs in `{stem}.md`",
            held.where(rule.line, rule.id),
            DOMAIN_REALIZES,
        )
    return Finding(
        f"{rule.id} realizes {concept.id} from `{held.name}`; a concept lives in one "
        f"chapter in every standard, `{stem}.md`, and `revise` moves it there",
        held.where(rule.line, rule.id),
        WRONG_CHAPTER,
    )


# ------------------------------------------------------------------
# a standard's chapters


def _domains(abstract: Abstract, tree: Tree) -> Iterator[Finding]:
    """Check that each chapter is an abstract one's or a domain's.

    A chapter whose word names a chapter of the abstract standard holds
    the standard's realizations of its concepts; any other is declared
    in the profile with the domain feature that owns it, and a declared
    one exists and is no abstract chapter's.
    """
    words = abstract.words
    for skill in tree:
        declared = skill.profile.domain
        shipped = {}
        for chapter in skill.chapters:
            stem = chapter.path.stem
            if not vocabulary.code_for(stem):
                continue
            shipped[stem] = chapter
            if stem not in words and stem not in declared:
                yield Finding(
                    f"`{chapter.name}` is no chapter of the abstract standard, and "
                    "the profile declares no domain feature that owns it",
                    chapter.where(),
                    UNDECLARED_DOMAIN,
                )
        for stem, feature in declared.items():
            if stem in words:
                yield Finding(
                    f"the profile declares `{stem}.md` a domain chapter, owned by "
                    f"{feature}, and it is a chapter of the abstract standard; it is "
                    "one or the other",
                    skill.at(shipped[stem].path if stem in shipped else ""),
                    DOMAIN_ABSTRACT,
                )
            elif stem not in shipped:
                yield Finding(
                    f"the profile declares `{stem}.md` a domain chapter, owned by "
                    f"{feature}, and {skill.name} ships no such chapter",
                    skill.at(),
                    DOMAIN_MISSING,
                )


# ------------------------------------------------------------------
# the design questions


def _principles(abstract: Abstract, tree: Tree) -> Iterator[Finding]:
    """Check each base standard's section 3 opens with the questions.

    In their order, each question's bold wording the abstract
    standard's, and its answer the standard's own; a standard's own
    questions follow them. A delta's section 3 is its departures table,
    and its reader loads the questions with its anchor.
    """
    asked = abstract.questions
    if not asked:
        yield Finding(
            f"the abstract standard states no design questions: `{PRINCIPLES}` holds "
            "them, a numbered list, each item opening with its question in bold",
            abstract.at(PRINCIPLES),
            QUESTIONS,
        )
        return
    for skill in tree:
        if skill.profile.anchor:
            continue
        section = numbered(skill.typed, skill, 3)
        if section is None:
            continue  # `skeleton.section` reports a missing section 3
        own = questions(section.lead)
        for k, shared_question in enumerate(asked):
            said = own[k] if k < len(own) else None
            if said is not None and said.question == shared_question.question:
                continue
            found = f"asks {said.question!r}" if said else "asks nothing"
            yield Finding(
                f"section 3's question {k + 1} {found} where the abstract standard "
                f"asks {shared_question.question!r}; the shared questions come first, "
                "in order and word for word, and a standard's own follow them",
                skill.at(SKILL_MD, said.line if said else section.line),
                QUESTIONS,
            )
            break


# ------------------------------------------------------------------
# what a skill says


#: The suffixes of a skill's files a citation can be in, and none.
_TEXT: Final = frozenset(
    {".md", ".toml", ".yml", ".yaml", ".zig", ".zon", ".py", ".rs", ".json", ""}
)


def _cited(abstract: Abstract, tree: Tree) -> Iterator[Finding]:
    """Check that no file of a skill cites the abstract standard.

    A skill reads completely when it is installed alone, and the reader
    of an installed skill has no abstract standard to look in.
    """
    for skill in tree:
        for path in sorted(skill.root.rglob("*")):
            if not path.is_file() or path.suffix not in _TEXT:
                continue
            for rid, line in cited_lines(path.read_text(), abstract.prefix):
                yield Finding(
                    f"cites {rid}, of the abstract standard, which an installed skill "
                    "does not have; a skill cites only rules it ships or loads",
                    skill.at(path, line),
                    ABSTRACT_CITED,
                )


# ------------------------------------------------------------------
# the detector


def _shingles(title: str, n: int = 3) -> frozenset[tuple[str, ...]]:
    """Return a title's runs of `n` words, lowercased, letters only."""
    words = re.findall(r"[a-z]+", title.lower())
    return frozenset(tuple(words[i : i + n]) for i in range(len(words) - n + 1))


def _held(abstract: Abstract, tree: Tree) -> set[frozenset[RuleId]]:
    """Return each pair of rules an entry, or a departure, relates.

    Two rules of one entry's rows realize one concept; a delta rule and
    the anchor rule its departures table names are one departure.
    """
    pairs: set[frozenset[RuleId]] = set()
    for _, concept in abstract.concepts:
        named = [r.rid for r in concept.rows if r.rid is not None]
        pairs |= {frozenset((a, b)) for a in named for b in named if a != b}
    for skill in tree:
        for theirs, (_, ours) in departed(skill).items():
            pairs.add(frozenset((ours, theirs)))
    return pairs


def departed(skill: Skill) -> dict[RuleId, tuple[Relation, RuleId]]:
    """Return each anchor rule a delta departs from: how, by which rule.

    Empty for a base standard. A row whose relation or rules do not read
    is `crossref`'s to report, and departs from nothing here.
    """
    if not skill.profile.anchor:
        return {}
    header = departures_header(skill.profile.anchor, skill.name)
    tables = (
        b for b in walk(skill.doc.blocks) if isinstance(b, Table) and b.header == header
    )
    out: dict[RuleId, tuple[Relation, RuleId]] = {}
    for row in (d for t in tables for d in departures(t)):
        ours, theirs = RuleId.try_parse(row.ours), RuleId.try_parse(row.theirs)
        if ours is not None and theirs is not None and row.related is not None:
            out[theirs] = (row.related, ours)
    return out


def realized(
    abstract: Abstract, tree: Tree
) -> dict[str, list[tuple[Concept, Relation, RuleId | None]]]:
    """Return each standard's realization of each entry, by its name.

    A base standard's is its row: the relation, and the rule it names,
    if it names one. A delta's is its anchor's, unless its departures
    table departs from the anchor's realizing rule, when it is the
    departing rule, by the departure's relation. A row that does not
    read, or is for no base standard, realizes nothing.
    """
    base = {s.name for s in tree if not s.profile.anchor}
    out: dict[str, list[tuple[Concept, Relation, RuleId | None]]] = {
        s.name: [] for s in tree
    }
    for _, concept in abstract.concepts:
        for row in concept.rows:
            if row.standard in base and (relation := row.related) is not None:
                out[row.standard].append((concept, relation, row.rid))
    for skill in tree:
        departs = departed(skill)
        for concept, relation, rid in out.get(skill.profile.anchor, []):
            how = departs.get(rid) if rid is not None else None
            out[skill.name].append((concept, *(how or (relation, rid))))
    return out


def compared(tree: Tree) -> Iterator[tuple[Skill, Skill]]:
    """Yield each pair of standards the detector compares.

    Every pair of base standards, not only rust-style with each other: a
    concept python-style and zig-style share is as much a pair. And each
    delta with its anchor, which it does not restate.
    """
    skills = list(tree)
    base = [s for s in skills if not s.profile.anchor]
    for i, a in enumerate(base):
        for b in base[i + 1 :]:
            yield a, b
    by_name = {s.name: s for s in skills}
    for skill in skills:
        if (anchor := by_name.get(skill.profile.anchor)) is not None:
            yield skill, anchor


def look_alikes(
    abstract: Abstract, tree: Tree
) -> Iterator[tuple[Skill, Rule, Skill, Rule]]:
    """Yield each pair of rules whose titles look alike, in no entry.

    Two titles look alike when their three-word runs overlap above
    `LOOKS_ALIKE`, which needs a run in common: each rule is compared
    only with the rules it shares one with.
    """
    held = _held(abstract, tree)
    for a, b in compared(tree):
        index: dict[tuple[str, ...], list[Rule]] = defaultdict(list)
        runs = {r.id: _shingles(r.title) for r in b.chapter_rules}
        for rule in b.chapter_rules:
            for run in runs[rule.id]:
                index[run].append(rule)
        for rule in a.chapter_rules:
            mine = _shingles(rule.title)
            near = dict.fromkeys(other for run in mine for other in index[run])
            for other in near:
                if overlap(set(mine), set(runs[other.id])) <= LOOKS_ALIKE:
                    continue
                if frozenset((rule.id, other.id)) not in held:
                    yield a, rule, b, other


def _look_alike(abstract: Abstract, tree: Tree) -> Iterator[Finding]:
    """Note each pair of rules that look alike, held by no entry."""
    for a, rule, b, other in look_alikes(abstract, tree):
        yield Finding(
            f"{rule.id} and {other.id} look alike ({rule.title!r}), and no entry "
            f"holds them; one concept of {a.name} and {b.name}, or two questions",
            Location(a.name, rule=rule.id),
            LOOK_ALIKE,
        )
