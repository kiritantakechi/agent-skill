"""Which block of a copy stands for which block of its template."""

import difflib
from dataclasses import dataclass
from operator import itemgetter
lazy from typing import Final

from agent_skill.doc import printed
from agent_skill.passages.templates import FREE
lazy from agent_skill.doc import Block

#: The `difflib` ratio at or above which an edited block still counts as
#: the copy of a template block.
_ALIKE: Final = 0.6


@dataclass(frozen=True, slots=True)
class Alignment:
    """Which actual block each fixed template block corresponds to."""

    template: tuple[Block, ...]
    actual: tuple[Block, ...]
    #: template index -> actual index, for fixed blocks that have a
    #: counterpart
    pairs: dict[int, int]

    def gaps(self) -> list[tuple[int, list[int]]]:
        """Return the unpaired actual blocks at each template position.

        A gap is keyed by the template index of the block that follows
        it, or by `len(template)` for the tail.
        """
        out: list[tuple[int, list[int]]] = []
        prev = -1
        anchors = sorted(self.pairs.items(), key=itemgetter(1))
        for t, a in [*anchors, (len(self.template), len(self.actual))]:
            between = list(range(prev + 1, a))
            if between:
                out.append((t, between))
            prev = a
        return out

    def free_before(self, t: int) -> bool:
        """Return whether a free region ends right before index `t`.

        In the template, with only unpaired blocks between the two.
        """
        k = t - 1
        while k >= 0 and k not in self.pairs and self.template[k] != FREE:
            k -= 1
        return k >= 0 and self.template[k] == FREE


def align(template: tuple[Block, ...], actual: tuple[Block, ...]) -> Alignment:
    """Pair each fixed template block with its copy in `actual`.

    Equal trees first, in order. A block that was edited still has a
    counterpart — the closest unpaired block between its neighbors' — so
    a drifted sentence is reported as drifted rather than as missing
    beside some unexplained text, and `fmt` can put the template's
    version in its place.
    """
    pairs: dict[int, int] = {}
    cursor = 0
    for t, block in enumerate(template):
        if block == FREE:
            continue
        for a in range(cursor, len(actual)):
            if actual[a] == block:
                pairs[t] = a
                cursor = a + 1
                break
    for t, block in enumerate(template):
        if block == FREE or t in pairs:
            continue
        lo = max((a for k, a in pairs.items() if k < t), default=-1) + 1
        hi = min((a for k, a in pairs.items() if k > t), default=len(actual))
        scored = [
            (difflib.SequenceMatcher(None, flat(block), flat(actual[a])).ratio(), a)
            for a in range(lo, hi)
        ]
        best = max(scored, default=(0.0, -1))
        if best[0] >= _ALIKE:
            pairs[t] = best[1]
    return Alignment(template, actual, pairs)


def first_difference(want: Block, got: Block) -> str:
    """Return the first word where two blocks part, with context."""
    a, b = flat(want).split(), flat(got).split()
    i = next(
        (k for k, (x, y) in enumerate(zip(a, b, strict=False)) if x != y),
        min(len(a), len(b)),
    )
    return f"template has `{' '.join(a[i : i + 6])}`, found `{' '.join(b[i : i + 6])}`"


def flat(block: Block) -> str:
    """Print `block` on one line, to quote it or measure a likeness.

    Never to compare: two blocks are the same when their trees are.
    """
    return " ".join("\n".join(printed(block)).split())
