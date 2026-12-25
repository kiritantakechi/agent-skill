"""What compiles, tests and formats a skill's examples.

One module per toolchain, where everything else the harness knows about
that language lives too, so no check names one: which tools decide its
`Decided by tools` rows and at which levels, how its pins are compared,
and what it asks of a shipped asset. A check asks the toolchain the
skill's profile names, through `toolchain_for`.

A toolchain is a pair of maps and the commands between them. `extract`
writes each `verified` block to a file of its own, and `restore` reads
every block back, so `restore ∘ extract` is the identity on block
bodies. `steps` verifies an extraction, `tests` runs one block's own
tests, or is None where there is nothing to run, and `formatter`
rewrites each file as formatted. What runs in between, and with what
policy, is the driver's (`checks.toolchain`), and `fmt` is
`restore ∘ format ∘ extract`: no toolchain verifies, mutates or formats
with code of its own.

`probe` gives the step that looks a spelling up in the release a skill
pins: it exits 0 when the release still provides the spelling and 1 when
it does not, writes any file it needs under `out`, and is compiled under
the edition a row's `since` names, where the language has them. It is
None for a spelling the toolchain cannot look up.

The rest reads what a skill ships. `cite` finds each row and citation
the assets miss, `pins` each pin that has fallen behind, and `asset`
what is wrong with an asset whose suffix is in `asset_suffixes`.
`excused` names each lint of the shipped configuration a lone example
cannot satisfy, with the reason. `configured` names each lint that
configuration sets one by one, and its level: never a group, since a row
is owed for each lint set at a level that fails a run, and nothing for a
compiler, which ships no configuration.

What each needs installed it declares: `needs` for the examples,
`cites_with`, `pins_with` and `assets_with` for those three. `missing`
answers for the first itself, because looking a name up on PATH does
not: Python needs an exact interpreter build, which no PATH names.
"""

from agent_skill.toolchains.registry import TOOLCHAINS, Toolchain, needs, toolchain_for

__all__ = ["TOOLCHAINS", "Toolchain", "needs", "toolchain_for"]
