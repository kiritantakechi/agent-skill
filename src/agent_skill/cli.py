"""The `agent-skill` command line.

One function per subcommand, and the parser that names each. What a
command does is its module's; here is what it prints, and the status it
exits with.
"""

import argparse
import json
import os
import sys
from functools import partial
from pathlib import Path
lazy from collections.abc import Callable, Iterable, Sequence
lazy from typing import Final

from agent_skill import build
from agent_skill.abstract import abstract_of
from agent_skill.changelog import notes
from agent_skill.checks import CHECKS
from agent_skill.doc.chapter import print_becomes
from agent_skill.evals import generate, write
from agent_skill.fmt import format_abstract, format_skill
from agent_skill.ids import RuleId
from agent_skill.layout import (
    CHANGELOG,
    CHECKOUT,
    EVALS,
    SKILLS,
    in_repository,
    root_of,
)
from agent_skill.model import Skill, Tree, discover
from agent_skill.report import Level, Result
from agent_skill.toolchains import toolchain_for
lazy from agent_skill import revise
lazy from agent_skill.measure import entries, table
lazy from agent_skill.report import Finding

DEFAULT_SKILLS: Final = CHECKOUT / SKILLS

#: What `--help` says the command is for, above the list of what each
#: subcommand does.
DESCRIPTION: Final = (
    "Check, format and revise the standards in this repository, and package and "
    "install them."
)

#: What each command that revises a standard does besides.
_RECORDED: Final = "rewrite every citation, and record each old ID"

#: The commands that revise a standard: `revise`, and the two that are
#: it under another name. Each with what it does, and the plan it takes:
#: one or none, none, or one.
_REVISING: Final = (
    ("revise", "Merge, demote, remove or move rules, renumber densely", "optional"),
    ("renumber", "Rename chapters, renumber rules densely", None),
    ("demote", "Turn rules into lint-table rows, merges or removals", "needed"),
)


class _Parsed(argparse.Namespace):
    """The parsed command line, typed where `main` reads it."""

    #: the subcommand's handler, which `set_defaults` puts here
    func: Callable[[argparse.Namespace], int]


def _emit(result: Result, *, verbose: bool, limit: int = 25) -> None:
    """Print one check's verdict, and its findings by level."""
    label = "ok  " if result.ok else ("FAIL" if result.fails else "????")
    print(f"  {label}  {result.name}")
    for level, items in (
        (Level.FAIL, result.fails),
        (Level.UNRUN, result.unrun),
        (Level.NOTE, result.notes),
    ):
        shown = items if verbose else items[:limit]
        for finding in shown:
            head, *rest = str(finding).split("\n")
            print(f"          {level.value}  {head}")
            for line in rest:
                print(f"          {line}")
        if len(items) > len(shown):
            print(
                f"          …     {len(items) - len(shown)} more "
                f"{level.value} (--verbose)"
            )


def _unknown(flag: str, asked: Sequence[str] | None, known: Iterable[str]) -> str:
    """Return the complaint about each name in `asked` not in `known`.

    "" when every name is known. A name that matches nothing would
    select nothing, and nothing selected passes: `--only no-such-check`
    would print ALL CHECKS PASSED.
    """
    missing = sorted(set(asked or ()) - set(known))
    if not missing:
        return ""
    return (
        f"{flag}: nothing is called {', '.join(missing)}; "
        f"the names are {', '.join(sorted(known))}"
    )


def cmd_check(args: argparse.Namespace) -> int:
    """Run the checks, print their findings, and say whether all passed.

    Exit 1 when any check failed or could not run, and 2 when there is
    nothing to check or a name asked for matches nothing.

    `--skill` chooses findings, not what a check reads: every check runs
    over the whole tree, and what is shown is what lies in a chosen
    skill or in none. Narrowing the input instead would leave a
    cross-skill check without its siblings: given one skill, `crossref`
    would have no anchor to check a delta against and pass, and `plugin`
    would fail because the plugin ships four.
    """
    tree = Tree.of(discover(args.skills))
    complaint = _unknown("--skill", args.skill, [s.name for s in tree]) or _unknown(
        "--only", args.only, CHECKS
    )
    if complaint:
        print(complaint, file=sys.stderr)
        return 2
    if not tree.skills:
        print(f"no skills under {args.skills}", file=sys.stderr)
        return 2
    chosen = args.skill or [s.name for s in tree]

    print(f"== {', '.join(s.name for s in tree.only(chosen))} ==")
    failed = False
    results: list[Result] = []
    for c in CHECKS.values():
        if args.only and c.name not in args.only:
            continue
        if args.fast and c.slow:
            continue
        result = c.run(tree, CHECKS, about=chosen, fast=args.fast).within(chosen)
        results.append(result)
        _emit(result, verbose=args.verbose)
        failed |= not result.ok
    print()
    print("SOME CHECKS FAILED" if failed else "ALL CHECKS PASSED")
    if failed and not any(r.fails for r in results):
        print("(nothing failed; something could not be run)")
    return 1 if failed else 0


def cmd_build(args: argparse.Namespace) -> int:
    """Write each skill as `<name>.skill` and `<name>.zip`; print both.

    Exit 1 when any skill could not be packaged.
    """
    failed = False
    for skill in discover(args.skills):
        try:
            targets = build.package(skill, args.out)
        except OSError as e:
            print(f"  {skill.name}: not packaged — {e}", file=sys.stderr)
            failed = True
            continue
        for target in targets:
            shown = (
                target.relative_to(CHECKOUT)
                if args.out.is_relative_to(CHECKOUT)
                else target
            )
            print(f"  {shown}")
    return 1 if failed else 0


def cmd_notes(args: argparse.Namespace) -> int:
    """Print what the changelog says of a version, as its release does.

    Exit 1 when it says nothing of that version.
    """
    said = notes((CHECKOUT / CHANGELOG).read_text(), args.version)
    if said is None:
        print(f"notes: {CHANGELOG} has nothing of {args.version}", file=sys.stderr)
        return 1
    print(said, end="")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    """Link every skill into each agent this machine has installed.

    Exit 1 when a copy differing from its skill was left where a link
    belongs: that agent still reads the copy.
    """
    targets = [t for t in build.TARGETS if not args.target or t.name in args.target]
    skills = discover(args.skills)
    failed = False
    for target in targets:
        if not target.present:
            print(f"  {target.name:<12} not installed on this machine; skipped")
            continue
        print(f"  {target.name}")
        for skill in skills:
            done = build.install(skill, target)
            label = "" if done.ok else "FAIL  "
            print(f"      {label}{done.link}  ({done.how})")
            failed |= not done.ok
    return 1 if failed else 0


def cmd_fmt(args: argparse.Namespace) -> int:
    """Format each skill in place, and print what changed.

    The abstract standard beside them is formatted too, unless the run
    names the skills it formats: its tier cells are its standards'. Exit
    1 when anything could not be rewritten — a formatter failed, or a
    block or passage was skipped — and 2 when a `--skill` asked for is
    not there.
    """
    skills = discover(args.skills)
    if complaint := _unknown("--skill", args.skill, [s.name for s in skills]):
        print(complaint, file=sys.stderr)
        return 2
    failed = False
    formatted: list[tuple[str, Callable[[], list[Finding]]]] = [
        (skill.name, partial(format_skill, skill))
        for skill in skills
        if not args.skill or skill.name in args.skill
    ]
    abstract = abstract_of(Tree.of(skills))
    if not args.skill and abstract.root is not None and abstract.root.is_dir():
        formatted.append(
            (abstract.profile.name, partial(format_abstract, abstract, skills))
        )
    for name, formatting in formatted:
        findings = formatting()
        print(f"  {name}")
        for finding in findings:
            label = "FAIL  " if finding.level is Level.FAIL else ""
            print(f"      {label}{finding}")
        if not findings:
            print("      already formatted")
        failed |= any(f.level is Level.FAIL for f in findings)
    return 1 if failed else 0


def _chapter_rename(pair: str) -> tuple[str, str]:
    """Read `OLD=NEW` as the pair it names.

    Anything else is a usage error, which argparse reports.
    """
    old, sep, new = pair.partition("=")
    if not (old and sep and new):
        msg = f"{pair!r} is not OLD=NEW"
        raise argparse.ArgumentTypeError(msg)
    return old, new


def _repo_for(command: str, args: argparse.Namespace) -> Path | None:
    """Return the repository whose skill `args.skill` names, or None.

    None, having said why, when `--skills` is not a repository's skills
    directory or holds no such skill. A rewrite reaches the repository's
    `src/`, `tests/` and documents as well as its skills, so it works in
    the root `--skills` sits in, not in this checkout.
    """
    if not in_repository(args.skills):
        print(
            f"{command}: {args.skills} is not a repository's `{SKILLS}`, "
            "so there is no repository to rewrite citations in",
            file=sys.stderr,
        )
        return None
    known = [skill.name for skill in discover(args.skills)]
    if complaint := _unknown("skill", [args.skill], known):
        print(f"{command}: {complaint}", file=sys.stderr)
        return None
    return root_of(args.skills)


def _plan(command: str, args: argparse.Namespace, skill: Skill) -> revise.Plan | None:
    """Return the plan `args.plan` states, empty if there is none.

    None, having said why, when the file is not there or is not a plan.
    """
    if args.plan is None:
        return dict[RuleId, revise.Becomes]()
    try:
        return revise.read_plan(json.loads(args.plan.read_text()), skill)
    except (OSError, ValueError) as e:
        print(f"{command}: {args.plan}: {e}", file=sys.stderr)
        return None


def _show(repo: Path, plan: revise.Plan, revision: revise.Revision) -> None:
    """Show a person what a revision moves, renames, writes, leaves."""
    for old, new in revision.moves.items():
        print(f"  move    {old.relative_to(repo)} -> {new.name}")
    for rid in plan:
        print(f"  revise  {rid} -> {print_becomes(revision.renamed[rid])}")
    print(f"  ids     {len(revision.renamed)} of {revision.rules} changed")
    for path in sorted(revision.writes):
        print(f"  write   {path.relative_to(repo)}")
    for path in revision.deleted:
        print(f"  delete  {path.relative_to(repo)}")
    for line in revision.leftovers:
        print(f"  look    {line}")


def cmd_revise(args: argparse.Namespace) -> int:
    """Print what the revision does, and do it unless `--dry-run`.

    `renumber` is this with no plan, and `demote` this with one: a plan
    closes its own gaps, so neither leaves the other a step to do. Exit
    1, having written nothing, when the revision cannot be done, and 2
    when there is no such skill or the plan file is not a plan.
    """
    command = str(args.command)
    repo = _repo_for(command, args)
    if repo is None:
        return 2
    skill = Skill(repo / SKILLS / args.skill)
    plan = _plan(command, args, skill)
    if plan is None:
        return 2
    try:
        revision = revise.revise(Tree.of([skill]), plan, dict(args.chapters or []))
    except revise.ReviseError as e:
        print(f"{command}: {e}", file=sys.stderr)
        print("nothing was written", file=sys.stderr)
        return 1
    if revision.empty:
        print("nothing to revise: the plan is empty and every family is dense")
        return 0
    _show(repo, plan, revision)
    if args.dry_run:
        print("dry run: nothing was written")
        return 0
    revision.apply()
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """Print each skill's prefix, counts, and toolchain."""
    for skill in discover(args.skills):
        rules = len(skill.chapter_rules)
        blocks = len(skill.blocks(verified=True))
        toolchain = toolchain_for(skill.profile.toolchain)
        print(
            f"  {skill.name:<12} prefix={skill.prefix}  {rules} rules  "
            f"{blocks} verified blocks  toolchain={toolchain.name if toolchain else ''}"
        )
    return 0


def cmd_evals(args: argparse.Namespace) -> int:
    """Write the eval suite the standards generate; print what changed.

    Each file written and each removed, under the plugin's eval
    directory; a run's results there are left alone. Exit 1, having
    written nothing, when a selection names nothing a case can be built
    from, and 2 when `--skills` is not a repository's.
    """
    if not in_repository(args.skills):
        print(
            f"evals: {args.skills} is not a repository's `{SKILLS}`, so there is no "
            f"`{EVALS}` to write",
            file=sys.stderr,
        )
        return 2
    suite = generate(Tree.of(discover(args.skills)))
    if suite.refused:
        for refused in suite.refused:
            print(f"  FAIL  {refused}")
        print("nothing was written", file=sys.stderr)
        return 1
    written, removed = write(root_of(args.skills), suite)
    for rel in written:
        print(f"  write   {EVALS / rel}")
    for rel in removed:
        print(f"  remove  {EVALS / rel}")
    if not written and not removed:
        print(f"  {len(suite.cases)} cases, already as generated")
    return 0


def cmd_measure(args: argparse.Namespace) -> int:
    """Print how far each standard is from the normal form.

    Then the abstract standard's entries, a row per abstract chapter.
    """
    skills = discover(args.skills)
    print(table(skills))
    print()
    print(entries(skills))
    return 0


def _parser() -> argparse.ArgumentParser:
    """Return the parser of the command line."""
    parser = argparse.ArgumentParser(prog="agent-skill", description=DESCRIPTION)
    parser.add_argument(
        "--skills",
        type=Path,
        default=DEFAULT_SKILLS,
        help="directory holding the skills",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    def command(
        name: str, does: str, func: Callable[[argparse.Namespace], int]
    ) -> argparse.ArgumentParser:
        """Add the subcommand `name`, which does `does` by `func`."""
        added = commands.add_parser(name, help=does, description=f"{does}.")
        added.set_defaults(func=func)
        return added

    check = command("check", "Run every check", cmd_check)
    check.add_argument(
        "--skill", action="append", help="limit to one skill (repeatable)"
    )
    check.add_argument(
        "--only", action="append", help="limit to one check (repeatable)"
    )
    check.add_argument(
        "--fast", action="store_true", help="skip the checks that need a compiler"
    )
    check.add_argument(
        "--verbose", "-v", action="store_true", help="do not truncate findings"
    )

    fmt = command(
        "fmt",
        "Rewrite each verified example as its formatter would have it, each shared "
        "passage from its template, and prose to the line limit",
        cmd_fmt,
    )
    fmt.add_argument("--skill", action="append", help="limit to one skill (repeatable)")

    for name, does, plan in _REVISING:
        revising = command(name, f"{does}, {_RECORDED}", cmd_revise)
        revising.set_defaults(plan=None)
        revising.add_argument("skill", help="the skill to revise")
        if plan is not None:
            revising.add_argument(
                "plan",
                type=Path,
                nargs="?" if plan == "optional" else None,
                help="JSON: rule ID -> rows, lint, merge, remove or move",
            )
        revising.add_argument(
            "--chapters",
            action="append",
            type=_chapter_rename,
            metavar="OLD=NEW",
            help="rename a chapter (repeatable)",
        )
        revising.add_argument(
            "--dry-run", action="store_true", help="show the plan and write nothing"
        )

    command("list", "Print each skill's prefix, counts and toolchain", cmd_list)
    command(
        "measure",
        "Count, per standard, how far it is from the normal form and how it realizes "
        "the abstract standard",
        cmd_measure,
    )
    command(
        "evals",
        "Write the plugin's eval suite as the standards and their profiles' "
        "selections generate it, and remove any other case; run nothing",
        cmd_evals,
    )

    package = command(
        "build", "Package each skill as <name>.skill and <name>.zip", cmd_build
    )
    package.add_argument(
        "--out",
        type=Path,
        default=CHECKOUT / "dist",
        help="directory the packages are written to (default: dist/)",
    )

    changed = command("notes", "Print what the changelog says of a version", cmd_notes)
    changed.add_argument("version", help="the version, such as 3.0.0")

    install = command(
        "install", "Symlink each skill into every agent that reads skills", cmd_install
    )
    install.add_argument(
        "--target",
        action="append",
        choices=[t.name for t in build.TARGETS],
        help="limit to one agent (repeatable); default is every one present",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the subcommand `argv` names and return its exit status.

    `argv` defaults to the process's own arguments.
    """
    args = _parser().parse_args(argv, namespace=_Parsed())
    if not args.skills.is_dir():
        print(f"--skills: {args.skills} is not a directory", file=sys.stderr)
        return 2
    # Absolute, since a tool is run from a directory of its own, and the
    # repository is found by the directories above this one.
    args.skills = args.skills.resolve()
    try:
        status = args.func(args)
        sys.stdout.flush()
    except BrokenPipeError:
        # Nothing reads the rest, so the flush at shutdown goes nowhere.
        # The run did not finish, so it claims no pass.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
