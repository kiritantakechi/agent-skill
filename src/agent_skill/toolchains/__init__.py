"""What compiles, tests and formats a skill's examples.

One module per toolchain, where everything else the harness knows about
that language lives too, so no check names one: which tools decide its
`Decided by tools` rows and at which levels, how its pins are compared,
and what it asks of a shipped asset. A check asks the toolchain the
skill's profile names, through `toolchain_for`.
"""

from agent_skill.toolchains.protocol import Toolchain
from agent_skill.toolchains.registry import TOOLCHAINS, needs, toolchain_for

__all__ = ["TOOLCHAINS", "Toolchain", "needs", "toolchain_for"]
