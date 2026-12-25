"""Running one pattern over one corpus, and what a match is.

`Span` lives here rather than with the corpus because it describes a
match; the corpus is what was matched against.
"""

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
lazy from typing import Final

from agent_skill.harness import version_mismatch
from agent_skill.proc import have, run, tool_path
lazy from agent_skill.checks.corpus import Corpus
lazy from agent_skill.checks.patterns import Pattern
lazy from agent_skill.lang import language
lazy from agent_skill.proc import Ran


@dataclass(frozen=True, slots=True, order=True)
class Span:
    """The region a pattern matched: one line, or many.

    Under multi-line matching one match covers a range and the start
    line alone does not describe it, so everything that consumes a hit —
    exemptions, rendering, the tiering — reads a span. A single-line
    match is a span of one line, handled by the same path.
    """

    start: int  #: 1-based, global across the corpus
    end: int  #: 1-based and inclusive; equal to `start` for a single line

    def __len__(self) -> int:
        """Return how many lines the span covers, both ends included."""
        return self.end - self.start + 1


def searcher_problem() -> str:
    """Return why the pinned searcher cannot be trusted now, or "".

    Absent, or present at a version nobody verified against — both mean
    the patterns did not run the way this repository claims they run,
    and a check that did not run must not report success.
    """
    if not have("rg"):
        return "`rg` is not available, so no pattern was run"
    answered = run([tool_path("rg") or "rg", "--version"], timeout=30)
    if not answered.ok:
        return "`rg` did not answer `--version`, so nothing confirmed which build ran"
    return version_mismatch("rg", answered.out)


#: What every search is run with, so that the answer depends on the
#: pattern, the corpus and the pinned binary alone.
#:
#: No configuration file and no ignore file: one on the host would
#: decide what is searched, and how. One thread, since a corpus is a few
#: hundred tiny files, which a pool costs more to start than to search.
#: Multi-line but not dotall, so `^` and `$` keep to their line and a
#: pattern spans several only when it says so, with `(?s)` or a class
#: that matches a newline.
ALONE: Final = ("--no-config", "--no-ignore", "--threads", "1", "--multiline")


def _searched(pattern: Pattern, target: Path, output: str) -> Ran | None:
    """Return `rg`'s run of `pattern` over `target`, if it answered.

    `rg` exits 0 for a match and 1 for none, and anything else is no
    answer: 2 for a pattern it rejects, 127 for a missing binary, and no
    code at all for a run that timed out. Each leaves the output empty,
    so read as zero hits it would report a Check as clean on the
    strength of a search that never happened.

    A rejected pattern is not retried as a fixed string: turning a
    broken regex into a literal is how a check stops being able to fire
    while still reporting.
    """
    fixed = ("--fixed-strings",) if pattern.mode == "-F" else ()
    rg = tool_path("rg") or "rg"
    ran = run(
        [rg, *ALONE, output, *fixed, "--regexp", pattern.text, str(target)], timeout=30
    )
    return ran if not ran.timed_out and ran.rc in (0, 1) else None


def find(corpus: Corpus, pattern: Pattern) -> list[Span] | None:
    """Return the spans this pattern matched, or None for no answer."""
    target = corpus.raw_dir if pattern.over_comments(corpus.lang) else corpus.code_dir
    ran = _searched(pattern, target, "--json")
    if ran is None:
        return None
    found: list[Span] = []
    for event in map(json.loads, ran.out.splitlines()):
        if event["type"] != "match":
            continue
        data = event["data"]
        # The file is named by its unit's place in the corpus. A match
        # may cover several lines, and `line_number` is where it began.
        unit = int(Path(data["path"]["text"]).stem)
        start = corpus.starts[unit] + data["line_number"]
        covered = data["lines"]["text"].removesuffix("\n").count("\n")
        found.append(Span(start, start + covered))
    return sorted(found)


def matches(snippet: str, pattern: Pattern, lang: str) -> bool | None:
    """Return whether `pattern` fires on `snippet`; None for no answer.

    The other half of `find`: that asks what a pattern hits in the
    corpus of compliant examples, where the answer must be nothing, and
    this whether it hits a snippet holding the defect, where it must be
    something. A pattern that fails either is not a check.

    The snippet is prepared as the corpus is, its comments stripped
    unless the pattern names one: as written, a fixture whose match
    depends on its comment would certify a pattern the corpus can never
    fire on.
    """
    if not pattern.over_comments(lang):
        snippet = language(lang).code(snippet)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        target = Path(work) / "fixture.txt"
        target.write_text(snippet if snippet.endswith("\n") else f"{snippet}\n")
        ran = _searched(pattern, target, "--quiet")
    return None if ran is None else ran.rc == 0
