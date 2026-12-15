# Migration: What 3.14 and 3.15 Removed, Changed, and Deprecated

Scope: every name 3.14 or 3.15 removed, from Python or from its C API (a struct member aside), and
every call shape either rejects that the release before accepted; every Python name, call shape and
command-line form 3.15 deprecates with a release set for its removal; each name 3.15 keeps only as
an alias of its replacement; and each change of behavior a rule of this standard depends on. Each is
keyed by the old spelling, with the release since which it is and the rule that owns it; then how to
read a row, and what to write now so that 3.16 does not break it. Why a spelling is wrong is its
owning rule's to say; this chapter is the table and the command it generates.

Every rule ID a revision of this standard changed, and what it became, is in
`references/renames.md`.

## Contents

- Old spellings
- **Reading the table**
  - PS-MIG-01 [M] Read each row by its status, and give a discouraged name no row
  - PS-MIG-02 [M] Run the dead-API command over the whole tree, before reading a diff
  - PS-MIG-03 [M!] Fail the build on a hit of the dead-API command
- **Removed and rejected**
  - PS-MIG-04 [M] Do not use a name 3.14 or 3.15 removed
  - PS-MIG-05 [M] Never call a live name in a shape 3.14 or 3.15 rejects
- **Deprecated**
  - PS-MIG-06 [M] Stop reading a standard-library module's own version
  - PS-MIG-07 [S] Move off a deprecated spelling now, and onto nothing 3.16 adds
- **Tool migrations**
  - PS-MIG-08 [M] Follow pytest's own removal ladder
  - PS-MIG-09 [M] Re-verify this table on every interpreter bump
- Decided by tools

---

## Old spellings

| Old | Python 3.15 | Status | Since | Rule |
|---|---|---|---|---|
| `__cached__` | `__spec__.cached`; a module's `__cached__` is no longer set or read | gone | 3.15 | PS-MIG-04 |
| `ast.Bytes` | `ast.Constant` | gone | 3.14 | PS-MIG-04 |
| `ast.Constant.n` | `.value` | gone | 3.14 | PS-MIG-04 |
| `ast.Constant.s` | `.value` | gone | 3.14 | PS-MIG-04 |
| `ast.Ellipsis` | `ast.Constant` | gone | 3.14 | PS-MIG-04 |
| `ast.NameConstant` | `ast.Constant` | gone | 3.14 | PS-MIG-04 |
| `ast.Num` | `ast.Constant` | gone | 3.14 | PS-MIG-04 |
| `ast.Str` | `ast.Constant` | gone | 3.14 | PS-MIG-04 |
| `asyncio.AbstractChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.FastChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.MultiLoopChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.PidfdChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.SafeChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.ThreadedChildWatcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.get_child_watcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `asyncio.set_child_watcher` | nothing; the loop watches its child processes itself | gone | 3.14 | PS-MIG-04 |
| `ctypes.SetPointerType` | nothing; it was undocumented | gone | 3.15 | PS-MIG-04 |
| `glob.glob0` | `glob.glob()` with `root_dir=` | gone | 3.15 | PS-MIG-04 |
| `glob.glob1` | `glob.glob()` with `root_dir=` | gone | 3.15 | PS-MIG-04 |
| `http.server.CGIHTTPRequestHandler` | nothing | gone | 3.15 | PS-MIG-04 |
| `python -m http.server --cgi` | nothing | gone | 3.15 | PS-MIG-04 |
| `importlib.abc.Loader.load_module` | `exec_module()`; the import system no longer calls it | gone | 3.15 | PS-MIG-04 |
| `importlib.abc.ResourceReader` | `importlib.resources.abc.ResourceReader` | gone | 3.14 | PS-MIG-04 |
| `importlib.abc.Traversable` | `importlib.resources.abc.Traversable` | gone | 3.14 | PS-MIG-04 |
| `importlib.abc.TraversableResources` | `importlib.resources.abc.TraversableResources` | gone | 3.14 | PS-MIG-04 |
| `pathlib.PurePath.is_reserved` | `os.path.isreserved()` | gone | 3.15 | PS-MIG-04 |
| `pkgutil.find_loader` | `importlib.util.find_spec()` | gone | 3.14 | PS-MIG-04 |
| `pkgutil.get_loader` | `importlib.util.find_spec()` | gone | 3.14 | PS-MIG-04 |
| `platform.java_ver` | nothing | gone | 3.15 | PS-MIG-04 |
| `pty.master_open` | `pty.openpty()` | gone | 3.14 | PS-MIG-04 |
| `pty.slave_open` | `pty.openpty()` | gone | 3.14 | PS-MIG-04 |
| `sqlite3.version` | `sqlite3.sqlite_version`, the library's own; the module's was never meaningful | gone | 3.14 | PS-MIG-04 |
| `sqlite3.version_info` | `sqlite3.sqlite_version_info` | gone | 3.14 | PS-MIG-04 |
| `sre_compile` | `re` | gone | 3.15 | PS-MIG-04 |
| `sre_constants` | `re` | gone | 3.15 | PS-MIG-04 |
| `sre_parse` | `re` | gone | 3.15 | PS-MIG-04 |
| `types.CodeType.co_lnotab` | `co_lines()` | gone | 3.15 | PS-MIG-04 |
| `typing.no_type_check_decorator` | nothing | gone | 3.15 | PS-TYPE-11 |
| `urllib.parse.Quoter` | `urllib.parse.quote()` | gone | 3.14 | PS-MIG-04 |
| `urllib.request.FancyURLopener` | `urllib.request.urlopen()` | gone | 3.14 | PS-MIG-04 |
| `urllib.request.URLopener` | `urllib.request.urlopen()` | gone | 3.14 | PS-MIG-04 |
| `wave.Wave_read.getmark` | nothing | gone | 3.15 | PS-MIG-04 |
| `wave.Wave_read.getmarkers` | nothing | gone | 3.15 | PS-MIG-04 |
| `wave.Wave_write.getmark` | nothing | gone | 3.15 | PS-MIG-04 |
| `wave.Wave_write.getmarkers` | nothing | gone | 3.15 | PS-MIG-04 |
| `wave.Wave_write.setmark` | nothing | gone | 3.15 | PS-MIG-04 |
| `zipimport.zipimporter.load_module` | `exec_module()` | gone | 3.15 | PS-MIG-04 |
| `PyImport_ImportModuleNoBlock` | `PyImport_ImportModule` | gone | 3.15 | PS-MIG-04 |
| `PyMonitoring_FireBranchEvent` | `PyMonitoring_FireBranchLeftEvent` or `PyMonitoring_FireBranchRightEvent`, by the branch taken | gone | 3.14 | PS-MIG-04 |
| `PySys_ResetWarnOptions` | nothing | gone | 3.15 | PS-MIG-04 |
| `PyUnicode_AsDecodedObject` | `PyCodec_Decode` | gone | 3.15 | PS-MIG-04 |
| `PyUnicode_AsDecodedUnicode` | `PyCodec_Decode` | gone | 3.15 | PS-MIG-04 |
| `PyUnicode_AsEncodedObject` | `PyCodec_Encode` | gone | 3.15 | PS-MIG-04 |
| `PyUnicode_AsEncodedUnicode` | `PyCodec_Encode` | gone | 3.15 | PS-MIG-04 |
| `PyUnstable_InterpreterState_GetMainModule` | `PyImport_AddModuleRef("__main__")`, called in that interpreter | gone | 3.14 | PS-MIG-04 |
| `PyWeakref_GET_OBJECT` | `PyWeakref_GetRef` | gone | 3.15 | PS-MIG-04 |
| `PyWeakref_GetObject` | `PyWeakref_GetRef` | gone | 3.15 | PS-MIG-04 |
| `Py_C_RECURSION_LIMIT` | `Py_EnterRecursiveCall()`, which guards C recursion itself | gone | 3.14 | PS-MIG-04 |
| `Py_GetExecPrefix` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `Py_GetPath` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `Py_GetPrefix` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `Py_GetProgramFullPath` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `Py_GetProgramName` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `Py_GetPythonHome` | `PyConfig_Get()` | gone | 3.15 | PS-MIG-04 |
| `add_argument(…, action=BooleanOptionalAction, type=…)` | raises `TypeError` given `type=`, `choices=` or `metavar=`; drop them, a flag takes no value | gone | 3.14 | PS-MIG-05 |
| `ast.<Node>(…)` | raises `TypeError` for a field missing or a keyword no field has; give each of the node's `_fields`, and only those | gone | 3.15 | PS-MIG-05 |
| `bool(…)` | raises `TypeError` for `NotImplemented`, as does any other truth test of it; `result is NotImplemented` | gone | 3.14 | PS-MIG-05 |
| `connection.execute("… :name …", (…,))` | raises `sqlite3.ProgrammingError` for a named placeholder given a sequence; pass a mapping, `{"name": …}` | gone | 3.14 | PS-MIG-05 |
| `copy.copy(itertools.…(…))` | raises `TypeError` for an `itertools` iterator, as do `copy.deepcopy` and `pickle.dumps`; `itertools.tee()`, or a `list` of what it yields | gone | 3.14 | PS-MIG-05 |
| `datetime.strptime(…, "%d/%m")` | raises `ValueError` for a day with no year; give the format a year directive | gone | 3.15 | PS-MIG-05 |
| `email.utils.localtime(…, isdst=…)` | raises `TypeError`; drop it, the offset comes from the time zone database | gone | 3.14 | PS-MIG-05 |
| `importlib.resources.files(package=…)` | raises `TypeError`; pass the package positionally | gone | 3.15 | PS-MIG-05 |
| `int(…)` | raises `TypeError` for an object with `__trunc__` and neither `__int__` nor `__index__`; give it one of those | gone | 3.14 | PS-MIG-05 |
| `pathlib.Path(…, key=…)` | raises `TypeError` for any keyword; a subclass takes its own arguments in `__init__` | gone | 3.14 | PS-MIG-05 |
| `pathlib.PurePath.relative_to(…, …)` | raises `TypeError` given more than one path, as does `is_relative_to`; join them first, `p.relative_to(a / b)` | gone | 3.14 | PS-MIG-05 |
| `sysconfig.is_python_build(check_home=…)` | raises `TypeError`; call it with no argument | gone | 3.15 | PS-MIG-05 |
| `threading.RLock(…)` | raises `TypeError` given any argument; `threading.RLock()`, which never used them | gone | 3.15 | PS-MIG-05 |
| `typing.NamedTuple(…, x=…)` | raises `TypeError` for a field given as a keyword; `class P(NamedTuple)` | gone | 3.15 | PS-MIG-05 |
| `typing.TypedDict("…")` | raises `TypeError` given a name and no fields; `class TD(TypedDict)` | gone | 3.15 | PS-MIG-05 |
| `asyncio.get_event_loop` | raises `RuntimeError` with no running loop; `asyncio.get_running_loop()` | changed | 3.14 | PS-ASYNC-01 |
| `contextlib.contextmanager` | a decorator built from one, on a generator function, holds until the generator is exhausted | changed | 3.15 | PS-CONC-20 |
| `from __future__ import annotations` | stringifies every annotation, so `annotationlib`'s `VALUE` and `FORWARDREF` return bare strings | changed | 3.14 | PS-TYPE-04 |
| `functools.singledispatchmethod` | called through its class, dispatches on the argument after the instance | changed | 3.15 | PS-TYPE-17 |
| `isinstance(x, dict)` | `False` for a `frozendict`; `isinstance(x, collections.abc.Mapping)` | changed | 3.15 | PS-DATA-12 |
| `locale.getpreferredencoding` | `'utf-8'` under UTF-8 mode, whatever the locale; `locale.getencoding()` | changed | 3.15 | PS-OUT-03 |
| `obj.n += 1` | on `3.15t`, loses updates when two threads run it | changed | 3.13 | PS-CONC-02 |
| `open(path)` | UTF-8 whatever the locale, while UTF-8 mode is on | changed | 3.15 | PS-OUT-02 |
| `sys.getfilesystemencoding` | `'utf-8'` under UTF-8 mode, so argv, environment variables and filenames decode as UTF-8 whatever the locale | changed | 3.15 | PS-OUT-02 |
| `sys.stdout` | writes with the `surrogateescape` error handler under UTF-8 mode, as `sys.stdin` reads, where an unencodable character raised | changed | 3.15 | PS-OUT-02 |
| `cProfile` | `profiling.tracing` | alias | 3.15 | PS-PERF-02 |
| `typing.Text` | `str` | alias | 3.11 | PS-TYPE-11 |
| `<module>.__version__` | `sys.version_info`, or `importlib.metadata.version()`; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |
| `__loader__` | `__spec__.loader`; 3.16 no longer sets or reads `__loader__` | deprecated | 3.12 | PS-MIG-07 |
| `~flag` | `not flag`, for a `bool`; removed in 3.16 | deprecated | 3.12 | PS-MIG-07 |
| `array.array("u")` | `array.array("w")`; removed in 3.16 | deprecated | 3.13 | PS-MIG-07 |
| `ast.expr()` | a concrete node class: calling `ast.AST` or any other abstract one is an error in 3.20 | deprecated | 3.15 | PS-MIG-07 |
| `asyncio.AbstractEventLoopPolicy` | `asyncio.Runner`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `asyncio.DefaultEventLoopPolicy` | `asyncio.Runner`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `asyncio.WindowsProactorEventLoopPolicy` | `loop_factory=`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `asyncio.WindowsSelectorEventLoopPolicy` | `loop_factory=`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `asyncio.get_event_loop_policy` | `asyncio.run(main(), loop_factory=...)`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `asyncio.iscoroutinefunction` | `inspect.iscoroutinefunction`; removed in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `asyncio.set_event_loop_policy` | `asyncio.run(main(), loop_factory=...)`; removed in 3.16 | deprecated | 3.14 | PS-ASYNC-01 |
| `collections.abc.ByteString` | `collections.abc.Buffer`; removed in 3.17 | deprecated | 3.12 | PS-TYPE-11 |
| `ctypes.POINTER("…")` | `ctypes.POINTER(cls)` of the class itself; removed in 3.19 | deprecated | 3.14 | PS-MIG-07 |
| `_pack_ = …` | with no `_layout_`, `_layout_ = "ms"` beside it, the layout `_pack_` implies; an error in 3.19 | deprecated | 3.14 | PS-MIG-07 |
| `datetime.strptime(…, "%e/%m")` | a format with a year directive; a `%e` day with no year is an error in 3.17 | deprecated | 3.15 | PS-MIG-07 |
| `format(decimal.Decimal(…), "N")` | `"n"`; removed in 3.18 | deprecated | 3.13 | PS-MIG-07 |
| `encodings.normalize_encoding("…")` | an ASCII name; support for a non-ASCII one is removed in 3.17 | deprecated | 3.15 | PS-MIG-07 |
| `hashlib.<algorithm>(string=…)` | the data positionally, or `data=`; removed in 3.19 | deprecated | 3.15 | PS-MIG-07 |
| `http.cookies.BaseCookie.js_output` | `output()`; removed in 3.19 | deprecated | 3.15 | PS-MIG-07 |
| `http.cookies.Morsel.js_output` | `output()`; removed in 3.19 | deprecated | 3.15 | PS-MIG-07 |
| `imaplib.IMAP4.file` | nothing; `IMAP4` reads its socket itself; removed in 3.19 | deprecated | 3.15 | PS-MIG-07 |
| `logging.__date__` | nothing; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |
| `strm=` | `stream=`, in a handler class `logging.config` builds; removed in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `mimetypes.add_type(…, "txt")` | `".txt"`, the extension with its dot; a `ValueError` in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `nturl2path` | `urllib.request.pathname2url()` and `url2pathname()`; removed in 3.19 | deprecated | 3.14 | PS-MIG-07 |
| `pathlib.PurePath.as_uri` | `pathlib.Path.as_uri()`; removed in 3.19 | deprecated | 3.14 | PS-MIG-07 |
| `profile` | `profiling.tracing`; removed in 3.17 | deprecated | 3.15 | PS-PERF-02 |
| `python -b` | nothing; a no-op in 3.17 | deprecated | 3.15 | PS-MIG-07 |
| `shutil.ExecError` | nothing; no `shutil` function raises it; removed in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `symtable.Class.get_methods` | each of `get_children()` whose `get_type()` is `SymbolTableType.FUNCTION`; removed in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `sysconfig.expand_makefile_vars` | `sysconfig.get_paths(vars=…)`; removed in 3.16 | deprecated | 3.14 | PS-MIG-07 |
| `tarfile.TarInfo.tarfile` | nothing; removed in 3.16 | deprecated | 3.13 | PS-MIG-07 |
| `tarfile.version` | nothing; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |
| `tkinter.Variable.trace` | `trace_add()`; removed in 3.17 | deprecated | 3.14 | PS-MIG-07 |
| `tkinter.Variable.trace_variable` | `trace_add()`; removed in 3.17 | deprecated | 3.14 | PS-MIG-07 |
| `tkinter.Variable.trace_vdelete` | `trace_remove()`; removed in 3.17 | deprecated | 3.14 | PS-MIG-07 |
| `tkinter.Variable.trace_vinfo` | `trace_info()`; removed in 3.17 | deprecated | 3.14 | PS-MIG-07 |
| `typing.AnyStr` | a constrained type parameter, `def f[S: (str, bytes)](s: S) -> S`; removed in 3.18 | deprecated | 3.13 | PS-TYPE-11 |
| `typing.ByteString` | `collections.abc.Buffer`; removed in 3.17 | deprecated | 3.9 | PS-TYPE-11 |
| `webbrowser.MacOSXOSAScript` | `webbrowser.MacOS`; removed in 3.17 | deprecated | 3.15 | PS-MIG-07 |
| `xml.etree.ElementTree.VERSION` | nothing; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |
| `xml.sax.expatreader.version` | nothing; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |
| `xml.sax.handler.version` | nothing; removed in 3.20 | deprecated | 3.15 | PS-MIG-06 |

```sh
rg -n -F -w \
  -e '__cached__' \
  -e 'ast.Bytes' \
  -e 'ast.Constant.n' \
  -e 'ast.Constant.s' \
  -e 'ast.Ellipsis' \
  -e 'ast.NameConstant' \
  -e 'ast.Num' \
  -e 'ast.Str' \
  -e 'asyncio.AbstractChildWatcher' \
  -e 'asyncio.FastChildWatcher' \
  -e 'asyncio.MultiLoopChildWatcher' \
  -e 'asyncio.PidfdChildWatcher' \
  -e 'asyncio.SafeChildWatcher' \
  -e 'asyncio.ThreadedChildWatcher' \
  -e 'asyncio.get_child_watcher' \
  -e 'asyncio.set_child_watcher' \
  -e 'ctypes.SetPointerType' \
  -e 'glob.glob0' \
  -e 'glob.glob1' \
  -e 'http.server.CGIHTTPRequestHandler' \
  -e 'python -m http.server --cgi' \
  -e 'importlib.abc.Loader.load_module' \
  -e 'importlib.abc.ResourceReader' \
  -e 'importlib.abc.Traversable' \
  -e 'importlib.abc.TraversableResources' \
  -e 'pathlib.PurePath.is_reserved' \
  -e 'pkgutil.find_loader' \
  -e 'pkgutil.get_loader' \
  -e 'platform.java_ver' \
  -e 'pty.master_open' \
  -e 'pty.slave_open' \
  -e 'sqlite3.version' \
  -e 'sqlite3.version_info' \
  -e 'sre_compile' \
  -e 'sre_constants' \
  -e 'sre_parse' \
  -e 'types.CodeType.co_lnotab' \
  -e 'typing.no_type_check_decorator' \
  -e 'urllib.parse.Quoter' \
  -e 'urllib.request.FancyURLopener' \
  -e 'urllib.request.URLopener' \
  -e 'wave.Wave_read.getmark' \
  -e 'wave.Wave_read.getmarkers' \
  -e 'wave.Wave_write.getmark' \
  -e 'wave.Wave_write.getmarkers' \
  -e 'wave.Wave_write.setmark' \
  -e 'zipimport.zipimporter.load_module' \
  -e 'PyImport_ImportModuleNoBlock' \
  -e 'PyMonitoring_FireBranchEvent' \
  -e 'PySys_ResetWarnOptions' \
  -e 'PyUnicode_AsDecodedObject' \
  -e 'PyUnicode_AsDecodedUnicode' \
  -e 'PyUnicode_AsEncodedObject' \
  -e 'PyUnicode_AsEncodedUnicode' \
  -e 'PyUnstable_InterpreterState_GetMainModule' \
  -e 'PyWeakref_GET_OBJECT' \
  -e 'PyWeakref_GetObject' \
  -e 'Py_C_RECURSION_LIMIT' \
  -e 'Py_GetExecPrefix' \
  -e 'Py_GetPath' \
  -e 'Py_GetPrefix' \
  -e 'Py_GetProgramFullPath' \
  -e 'Py_GetProgramName' \
  -e 'Py_GetPythonHome' \
  -e 'cProfile' \
  -e 'typing.Text' \
  .
```

## Reading the table

### PS-MIG-01 [M] Read each row by its status, and give a discouraged name no row

A row's status says what 3.15 does with the old spelling, and so how to find it:

- `gone` — 3.15 rejects it: the name is absent, an `AttributeError`, an `ImportError` or a failed
  build where it is reached, or the call shape raises a `TypeError` or `ValueError` where it was
  accepted. The command after the table finds every one the code spells out but a shape, and `ty`
  every removed method or attribute the code reaches through a value.
- `changed` — 3.15 accepts it, and it does something else. Its owning rule's Check finds it.
- `alias` — 3.15 accepts it and resolves it to its replacement, keeping it for compatibility with no
  promise to keep it. The command finds it; rewrite it.
- `deprecated` — 3.15 accepts it, and it works as it did; most warn on use, and a release removes
  it, which the row names.

A spelling with `…` in it is a shape: code left out where the `…` stands, which no fixed string
finds, so the command leaves it to its owning rule's Check.

Its Since is the release from which it does so: the one that removed, aliased, changed or deprecated
it. Section 2.1 lists the `changed` rows of 3.15 and section 2.2 the `gone` ones; code written for
an older release reads the rows since that one.

A *discouraged* name has no row, even one that resolves to its replacement as an alias does: its
documentation promises to keep it. `re.match` is the canonical one: on 3.15 the same function as
`re.prefixmatch`, soft-deprecated in its favor, and the documentation says outright, *"We do not
plan to remove the older `match()` name, as it has been used in code for over 30 years."* The same
holds for `struct`'s `'F'` and `'D'` codes and for the `PyGILState` C APIs: all soft-deprecated, all
staying.

**Why:** conflating them produces a check that cries wolf, and a check people learn to route around
is worse than no check. A discouraged name is where it goes wrong: a soft deprecation is never
removed, so treating one as an error discredits the whole table.

**Check:** run the command after the table against a codebase you know is current: any hit is a real
finding or a row whose status is wrong. A row naming a soft-deprecated name is the finding.

### PS-MIG-02 [M] Run the dead-API command over the whole tree, before reading a diff

First, before anything else in the review: the command after the table, over the whole tree and not
only the files the diff touches, then the Check of each rule that owns a `changed` row or a shape.

**Why:** a superseded spelling means the author's model of the language is out of date, which makes
every other judgment in the diff suspect; and a removed name raises only where it is reached, so a
module no test imports keeps one. One command, generated from the table, finds both.

**Check:** the review's order. One that ran the command after reading the diff, over the diff alone,
or not at all, is the finding.

### PS-MIG-03 [M!] Fail the build on a hit of the dead-API command

Add a CI step that runs the command after the table over the whole tree and fails on a hit, and
treat the hits of the day it is added as its first commit. A row with `alias` status never fails a
build or warns, so only this step stops the next one from arriving.

*Relaxed form:* no CI gate; the same command runs by hand before each release, and a hit in a file
you are already editing is fixed in that diff.

**Why:** an alias works, so on a long-lived codebase they accumulate until an interpreter bump
removes them all at once and the diff is too large to review. A gate makes the migration a cost of
each change.

**Check:** the CI workflow runs the command after the table and fails on a hit — its exit status
checked, not swallowed by `|| true`. Run it once by hand when adding it: a hit means the gate is
being added to a tree that already fails it.

## Removed and rejected

### PS-MIG-04 [M] Do not use a name 3.14 or 3.15 removed

Every `gone` row the rule column gives to PS-MIG-04 is a name 3.14 or 3.15 removed, from Python or
from its C API, and names its replacement or says there is none. A row keyed by its class,
`pathlib.PurePath.is_reserved`, is a method or attribute the code reaches through an instance,
`p.is_reserved()`, which names no class a fixed string can see; `ty` reports that call as a
`missing-attribute`.

**Why:** a Python name raises where it is reached, usually not where the module is imported, so the
failure appears in production on a path the tests did not take; a C API name fails the build, but
only of an extension built against the release that removed it. Both are found statically.

**Check:** the command after the table, and `ty check` under the shipped `ty.toml`; every hit, and
every `missing-attribute` on a name a row removes, is the finding.

### PS-MIG-05 [M] Never call a live name in a shape 3.14 or 3.15 rejects

Every `gone` row the rule column gives to PS-MIG-05 is a call the release before accepted and 3.14
or 3.15 raises on: a keyword it removed, arguments it never used, a field an `ast` node needs, a
functional form with no fields, a day without a year, a sequence for named placeholders, a copy of
an `itertools` iterator, or the truth of `NotImplemented`. Each is a shape, which the command after
the table does not find; this Check does.

**Why:** each was accepted silently — ignoring what it was given, or filling a default as `strptime`
filled the year 1900, a wrong date rather than an error. Now each raises, and like a removed name it
raises where the call is reached, not where the module is imported.

**Check:**
`rg -n 'files\(package=|is_python_build\(check_home=|RLock\([^)]|isdst=|BooleanOptionalAction.*\b(type|choices|metavar)=' src/`
— every hit is the finding. `rg -n 'strptime\(' src/`, `rg -n '\bast\.[A-Z][A-Za-z]*\(' src/`,
`rg -n '(TypedDict|NamedTuple)\("' src/`,
`rg -n 'relative_to\([^)]*,|copy\.(deep)?copy\(|pickle\.dumps?\(|def __trunc__|NotImplemented' src/`
and `rg -n 'execute(many)?\(.*[^:]:[a-z_]' src/` — read each hit: a format with `%d` and no `%Y` or
`%y`, a node missing a field or given one it lacks, a functional form with no fields or with
keywords, `relative_to` given two paths, a copy of an `itertools` iterator, a class with `__trunc__`
and no `__int__` that `int()` is called on, `NotImplemented` tested for truth rather than with `is`,
or a named placeholder bound to a sequence, is the finding. A format with `%e` and no year is found
by the same `strptime` search: it still parses, with a `DeprecationWarning`, and is PS-MIG-07's row
until 3.17 rejects it.

## Deprecated

### PS-MIG-06 [M] Stop reading a standard-library module's own version

The `<module>.__version__` row: `argparse`, `csv`, `ctypes`, `decimal`, `http.server`, `imaplib`,
`ipaddress`, `json`, `logging`, `optparse`, `platform`, `re`, `socketserver`, `tabnanny`,
`wsgiref.simple_server` and `zlib` among the modules, each warning on access; and the rows PS-MIG-06
owns beside it, the same deprecation under another name: `tarfile.version`,
`xml.etree.ElementTree.VERSION`, the two `xml.sax` `version`s and `logging.__date__`. Each is
deprecated, not a name a module ever listed: none was in its module's `__all__`.

**Why:** the attribute was never meaningful — it recorded the module's own historical version, not
the interpreter's — and code reading it was almost always answering the wrong question. Use
`sys.version_info` for the interpreter, `importlib.metadata.version()` for a distribution.

**Check:**
`rg -n '\b(argparse|csv|ctypes|decimal|http\.server|imaplib|ipaddress|json|logging|optparse|platform|re|socketserver|tabnanny|simple_server|zlib)\.__version__|\b(tarfile|expatreader)\.version\b|sax\.handler\.version\b|ElementTree\.VERSION\b|logging\.__date__' src/`
— every hit is the finding.

### PS-MIG-07 [S] Move off a deprecated spelling now, and onto nothing 3.16 adds

Every `deprecated` row the rule column gives to PS-MIG-07 names the release that removes it — 3.16
for most — and a replacement that already works on 3.15: write the replacement now. Anything 3.16
adds can still be reverted before its first beta, so nothing written for 3.15 relies on one.

**Why:** each replacement already runs on 3.15, and a removal raises where it is reached, as a
`gone` row's does. Anything that requires a 3.16 *addition* is a bet on unreleased behavior, and
this standard's examples must run on the interpreter they target.

**Check:** run the suite with `-W error::DeprecationWarning`: a warning a row names is the finding,
and so is any code path guarded on `sys.version_info >= (3, 16)`.

## Tool migrations

### PS-MIG-08 [M] Follow pytest's own removal ladder

pytest runs the same tiered process the interpreter does:

| Tier | What |
|---|---|
| **Removed in 9.1** | Everything that warned `PytestRemovedIn9Warning`, which 9.0 had already turned into an error |
| **Rejected since 9.2** | `parametrize`'s `indirect`, `ids` and `scope` given positionally, now a `TypeError`; `-c` naming a path that is missing, is a directory, or has a format pytest cannot load, now a usage error |
| **Deprecated in 9.1 or 9.2, removal in 10** | A fixture of class, module, package or session scope defined as an instance method; `request.getfixturevalue()` during teardown; a generator or iterator as `parametrize` argvalues; `config.inicfg`; `--pastebin`; `pytest.console_main()`; a hook configured by markers; a value other than a string for a string option in `[tool.pytest.ini_options]` |
| **Removal in 10 or 11, scheduled in 9.2** | `@pytest.yield_fixture`, deprecated since 6.2: `@pytest.fixture` with a `yield` |
| **Changed, not removed** | `pytest a/ a/b` now means `pytest a` — restore the old behavior with `--keep-duplicates`; CI mode now needs `$CI` or `$BUILD_NUMBER` defined **and non-empty**; a plugin that fails at startup exits `4` when it cannot be found and `3` when it raises, where both exited `1` |

**Why:** the same discipline as PS-MIG-01 applies to tools, and pytest's ladder is the one this
standard's own configuration sits on. The CI-detection change is the quiet one: a shell that exports
`CI=` with an empty value used to enable CI mode and now does not.

**Check:** run the suite with `-W error::DeprecationWarning` and read what fires.

### PS-MIG-09 [M] Re-verify this table on every interpreter bump

Not on every release of your own project — on every change to the interpreter you target.

**Why:** a migration table is a snapshot, and its failure mode is silence: entries that became wrong
do not announce themselves, and the command goes on passing while missing things. "What's New" keeps
moving after the first candidate: 3.15's gained four removals between rc1 and the final release.

**Check:** diff the target version's "What's New" removals and pending-removal sections against this
table, and search its standard library for a deprecation warning that names a release.

## Decided by tools

A tool settles these on its own; the shipped configuration enables each at the level shown.

| Tool | Lint | Level | Forbids |
|---|---|---|---|
| ruff | `UP013` | error | the functional `TypedDict("TD", …)` form — listed because its fix is the class form, which PS-MIG-05's row asks for |
| ruff | `UP014` | error | the functional `NamedTuple("P", …)` form — listed because its fix is the class form, which PS-MIG-05's row asks for |
