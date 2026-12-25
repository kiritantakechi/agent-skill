"""The languages the standards write their examples in.

One module each, and each says two things: `LANGUAGE`, how the harness
reads the language, and a record of how one skill's examples in it are
built, which that skill's profile fills in. Neither knows of a skill:
what runs a compiler over one is `agent_skill.toolchains`.
"""

from agent_skill.lang.record import Language
from agent_skill.lang.registry import LANGUAGES, Config, comments, language

__all__ = ["LANGUAGES", "Config", "Language", "comments", "language"]
