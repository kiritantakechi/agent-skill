# Renamed Rule IDs

Scope: every rule ID a revision of this standard changed, and what it is now: a rule ID, a row of a
`Decided by tools` table, or a removal and its reason. It states no rules. An ID cited under an
earlier version of the plugin is in the first table named by a later one, and unchanged where there
is none.

## Rule IDs before 1.0.0

Before the revision the families ran `PS-API-01`–`PS-API-22`, `PS-ASYNC-01`–`PS-ASYNC-22`,
`PS-DATA-01`–`PS-DATA-22`, `PS-DOC-01`–`PS-DOC-18`, `PS-ERR-01`–`PS-ERR-22`, `PS-FT-01`–`PS-FT-26`,
`PS-MIG-01`–`PS-MIG-16`, `PS-NAME-01`–`PS-NAME-26`, `PS-PKG-01`–`PS-PKG-21`,
`PS-PERF-01`–`PS-PERF-20`, `PS-FMT-01`–`PS-FMT-20`, `PS-TEST-01`–`PS-TEST-22`,
`PS-TYPE-01`–`PS-TYPE-22` and `PS-CORE-01`–`PS-CORE-26`. The table lists every ID in those ranges
that changed, and what it is now; an ID it does not list is unchanged.

| Before | Now |
|---|---|
| `PS-API-03` | `PS-API-04` |
| `PS-API-04` | `PS-API-05` |
| `PS-API-05` | `PS-API-06` |
| `PS-API-06` | `PS-API-07` |
| `PS-API-07` | `PS-API-08` |
| `PS-API-08` | lint `ruff:FBT001` |
| `PS-API-12` | `PS-DATA-07` |
| `PS-API-13` | `PS-API-12` |
| `PS-API-14` | `PS-API-13` |
| `PS-API-15` | `PS-API-14` |
| `PS-API-16` | `PS-API-03` |
| `PS-API-17` | `PS-MOD-09` |
| `PS-API-18` | `PS-MOD-02` |
| `PS-API-19` | `PS-MOD-09` |
| `PS-API-20` | `PS-API-15` |
| `PS-API-21` | `PS-API-16` |
| `PS-API-22` | `PS-DOC-10` |
| `PS-ASYNC-01` | `PS-CONC-23` |
| `PS-ASYNC-02` | `PS-ASYNC-01` |
| `PS-ASYNC-03` | lint `ty:deprecated` |
| `PS-ASYNC-04` | `PS-CONC-24` |
| `PS-ASYNC-05` | lint `ruff:RUF006` |
| `PS-ASYNC-06` | `PS-ERR-11` |
| `PS-ASYNC-07` | `PS-ASYNC-02` |
| `PS-ASYNC-08` | `PS-CONC-25` |
| `PS-ASYNC-09` | `PS-CONC-26` |
| `PS-ASYNC-10` | `PS-CONC-27` |
| `PS-ASYNC-11` | `PS-CONC-28` |
| `PS-ASYNC-12` | `PS-CONC-29` |
| `PS-ASYNC-13` | `PS-CONC-29` |
| `PS-ASYNC-14` | lint `ruff:ASYNC251` |
| `PS-ASYNC-15` | `PS-CONC-29` |
| `PS-ASYNC-16` | `PS-ASYNC-03` |
| `PS-ASYNC-17` | `PS-ASYNC-04` |
| `PS-ASYNC-18` | `PS-ASYNC-05` |
| `PS-ASYNC-19` | `PS-ASYNC-06` |
| `PS-ASYNC-20` | `PS-CONC-30` |
| `PS-ASYNC-21` | `PS-ASYNC-07` |
| `PS-ASYNC-22` | `PS-ASYNC-08` |
| `PS-DATA-07` | `PS-TYPE-21` |
| `PS-DATA-08` | `PS-DATA-07` |
| `PS-DATA-09` | `PS-DATA-07` |
| `PS-DATA-10` | `PS-DATA-08` |
| `PS-DATA-11` | `PS-DATA-09` |
| `PS-DATA-12` | `PS-API-08` |
| `PS-DATA-13` | `PS-DATA-10` |
| `PS-DATA-14` | `PS-DATA-11` |
| `PS-DATA-15` | `PS-DATA-12` |
| `PS-DATA-16` | `PS-DATA-10` |
| `PS-DATA-17` | `PS-DATA-13` |
| `PS-DATA-18` | `PS-DATA-14` |
| `PS-DATA-19` | `PS-DATA-15` |
| `PS-DATA-20` | `PS-DATA-16` |
| `PS-DATA-21` | `PS-API-17` |
| `PS-DATA-22` | `PS-MOD-13` |
| `PS-DOC-01` | lint `ruff:D100` |
| `PS-DOC-02` | `PS-DOC-01` |
| `PS-DOC-03` | lint `ruff:D205` |
| `PS-DOC-04` | `PS-DOC-02` |
| `PS-DOC-05` | lint `ruff:W505` |
| `PS-DOC-06` | `PS-DOC-03` |
| `PS-DOC-07` | lint `ruff:D417` |
| `PS-DOC-08` | `PS-DOC-04` |
| `PS-DOC-09` | `PS-DOC-05` |
| `PS-DOC-10` | `PS-PERF-04` |
| `PS-DOC-11` | `PS-DOC-13` |
| `PS-DOC-12` | `PS-DOC-06` |
| `PS-DOC-13` | `PS-DOC-07` |
| `PS-DOC-14` | `PS-DOC-08` |
| `PS-DOC-15` | `PS-DOC-09` |
| `PS-DOC-16` | `PS-DOC-10` |
| `PS-DOC-17` | `PS-DOC-11` |
| `PS-DOC-18` | `PS-DOC-12` |
| `PS-ERR-07` | lint `ruff:EM101` |
| `PS-ERR-08` | `PS-ERR-07` |
| `PS-ERR-09` | lint `ruff:E722` |
| `PS-ERR-10` | `PS-ERR-08` |
| `PS-ERR-11` | `PS-ERR-09` |
| `PS-ERR-12` | `PS-ERR-10` |
| `PS-ERR-13` | `PS-ERR-11` |
| `PS-ERR-14` | `PS-ERR-12` |
| `PS-ERR-15` | `PS-ERR-13` |
| `PS-ERR-16` | `PS-ERR-14` |
| `PS-ERR-17` | `PS-ERR-15` |
| `PS-ERR-18` | `PS-ERR-16` |
| `PS-ERR-19` | `PS-ERR-17` |
| `PS-ERR-20` | `PS-ERR-18` |
| `PS-ERR-21` | `PS-ERR-19` |
| `PS-ERR-22` | `PS-ERR-20` |
| `PS-FT-01` | `PS-CONC-01` |
| `PS-FT-02` | `PS-CONC-02` |
| `PS-FT-03` | `PS-CONC-03` |
| `PS-FT-04` | `PS-CONC-04` |
| `PS-FT-05` | `PS-CONC-05` |
| `PS-FT-06` | `PS-CONC-06` |
| `PS-FT-07` | `PS-CONC-07` |
| `PS-FT-08` | `PS-CONC-08` |
| `PS-FT-09` | `PS-CONC-09` |
| `PS-FT-10` | `PS-CONC-10` |
| `PS-FT-11` | `PS-CONC-12` |
| `PS-FT-12` | `PS-CONC-12` |
| `PS-FT-13` | `PS-CONC-13` |
| `PS-FT-14` | `PS-CONC-13` |
| `PS-FT-15` | `PS-CONC-14` |
| `PS-FT-16` | `PS-CONC-14` |
| `PS-FT-17` | `PS-CONC-15` |
| `PS-FT-18` | `PS-CONC-16` |
| `PS-FT-19` | `PS-CONC-16` |
| `PS-FT-20` | `PS-CONC-16` |
| `PS-FT-21` | `PS-CONC-17` |
| `PS-FT-22` | `PS-CONC-18` |
| `PS-FT-23` | `PS-OUT-14` |
| `PS-FT-24` | `PS-CONC-19` |
| `PS-FT-25` | `PS-CONC-20` |
| `PS-FT-26` | `PS-CONC-21` |
| `PS-MIG-02` | `PS-MIG-01` |
| `PS-MIG-03` | `PS-MIG-02` |
| `PS-MIG-05` | `PS-MIG-04` |
| `PS-MIG-06` | lint `ruff:UP013` |
| `PS-MIG-07` | `PS-MIG-05` |
| `PS-MIG-08` | `PS-TYPE-11` |
| `PS-MIG-09` | `PS-MIG-06` |
| `PS-MIG-10` | `PS-CONC-20` |
| `PS-MIG-11` | `PS-DATA-12` |
| `PS-MIG-12` | `PS-OUT-02` |
| `PS-MIG-13` | `PS-CONC-23` |
| `PS-MIG-14` | `PS-MIG-07` |
| `PS-MIG-15` | `PS-MIG-08` |
| `PS-MIG-16` | `PS-MIG-09` |
| `PS-NAME-07` | lint `ruff:A001` |
| `PS-NAME-08` | `PS-NAME-07` |
| `PS-NAME-09` | `PS-MOD-04` |
| `PS-NAME-10` | lint `ruff:I001` |
| `PS-NAME-11` | lint `ruff:TID252` |
| `PS-NAME-12` | lint `ruff:F403` |
| `PS-NAME-13` | `PS-API-02` |
| `PS-NAME-14` | `PS-MOD-07` |
| `PS-NAME-15` | `PS-MOD-08` |
| `PS-NAME-16` | `PS-MOD-05` |
| `PS-NAME-17` | `PS-BUILD-19` |
| `PS-NAME-18` | `PS-NAME-10` |
| `PS-NAME-19` | `PS-NAME-11` |
| `PS-NAME-20` | `PS-DOC-13` |
| `PS-NAME-21` | `PS-DOC-14` |
| `PS-NAME-22` | lint `ruff:ERA001` |
| `PS-NAME-23` | `PS-NAME-12` |
| `PS-NAME-24` | `PS-MOD-12` |
| `PS-NAME-25` | `PS-NAME-13` |
| `PS-NAME-26` | `PS-MOD-13` |
| `PS-PKG-01` | `PS-BUILD-01` |
| `PS-PKG-02` | `PS-BUILD-02` |
| `PS-PKG-03` | `PS-BUILD-03` |
| `PS-PKG-04` | `PS-BUILD-04` |
| `PS-PKG-05` | `PS-BUILD-05` |
| `PS-PKG-06` | `PS-BUILD-06` |
| `PS-PKG-07` | `PS-BUILD-07` |
| `PS-PKG-08` | `PS-BUILD-08` |
| `PS-PKG-09` | `PS-BUILD-09` |
| `PS-PKG-10` | `PS-BUILD-10` |
| `PS-PKG-11` | `PS-BUILD-11` |
| `PS-PKG-12` | `PS-BUILD-13` |
| `PS-PKG-13` | `PS-API-04` |
| `PS-PKG-14` | `PS-MOD-06` |
| `PS-PKG-15` | `PS-BUILD-14` |
| `PS-PKG-16` | `PS-BUILD-16` |
| `PS-PKG-17` | `PS-BUILD-17` |
| `PS-PKG-18` | `PS-BUILD-18` |
| `PS-PKG-19` | `PS-BUILD-21` |
| `PS-PKG-20` | `PS-BUILD-22` |
| `PS-PKG-21` | `PS-BUILD-23` |
| `PS-PERF-10` | `PS-PERF-11` |
| `PS-PERF-11` | `PS-DATA-02` |
| `PS-PERF-12` | `PS-PERF-13` |
| `PS-PERF-13` | `PS-CONC-16` |
| `PS-PERF-14` | lint `ruff:PERF401` |
| `PS-PERF-15` | `PS-PERF-16` |
| `PS-PERF-16` | `PS-PERF-17` |
| `PS-PERF-17` | `PS-PERF-18` |
| `PS-PERF-18` | `PS-PERF-19` |
| `PS-PERF-19` | `PS-PERF-20` |
| `PS-PERF-20` | `PS-PERF-01` |
| `PS-FMT-01` | `PS-OUT-01` |
| `PS-FMT-02` | `PS-OUT-02` |
| `PS-FMT-03` | `PS-OUT-03` |
| `PS-FMT-04` | `PS-OUT-04` |
| `PS-FMT-05` | `PS-PERF-10` |
| `PS-FMT-06` | `PS-OUT-05` |
| `PS-FMT-07` | `PS-OUT-06` |
| `PS-FMT-08` | `PS-OUT-07` |
| `PS-FMT-09` | `PS-OUT-08` |
| `PS-FMT-10` | `PS-OUT-09` |
| `PS-FMT-11` | `PS-OUT-10` |
| `PS-FMT-12` | `PS-OUT-11` |
| `PS-FMT-13` | lint `ruff:TRY400` |
| `PS-FMT-14` | `PS-OUT-11` |
| `PS-FMT-15` | `PS-OUT-12` |
| `PS-FMT-16` | `PS-OUT-13` |
| `PS-FMT-17` | lint `ruff:T201` |
| `PS-FMT-18` | `PS-OUT-18` |
| `PS-FMT-19` | `PS-OUT-19` |
| `PS-FMT-20` | `PS-OUT-22` |
| `PS-TEST-11` | `PS-TEST-14` |
| `PS-TEST-12` | `PS-TEST-15` |
| `PS-TEST-13` | `PS-TEST-16` |
| `PS-TEST-14` | `PS-TEST-17` |
| `PS-TEST-15` | `PS-TEST-18` |
| `PS-TEST-16` | `PS-TEST-19` |
| `PS-TEST-17` | `PS-TEST-20` |
| `PS-TEST-18` | lint `ruff:PT011` |
| `PS-TEST-19` | `PS-TEST-21` |
| `PS-TEST-20` | `PS-TEST-22` |
| `PS-TEST-21` | `PS-TEST-26` |
| `PS-TEST-22` | `PS-TEST-27` |
| `PS-TYPE-05` | lint `ruff:UP037` |
| `PS-TYPE-06` | `PS-TYPE-05` |
| `PS-TYPE-07` | `PS-TYPE-06` |
| `PS-TYPE-08` | `PS-TYPE-07` |
| `PS-TYPE-09` | lint `ruff:UP006` |
| `PS-TYPE-10` | `PS-TYPE-08` |
| `PS-TYPE-11` | `PS-TYPE-09` |
| `PS-TYPE-12` | `PS-TYPE-10` |
| `PS-TYPE-13` | `PS-TYPE-11` |
| `PS-TYPE-14` | `PS-API-09` |
| `PS-TYPE-15` | `PS-TYPE-12` |
| `PS-TYPE-16` | `PS-TYPE-13` |
| `PS-TYPE-17` | `PS-TYPE-14` |
| `PS-TYPE-18` | `PS-TYPE-15` |
| `PS-TYPE-19` | `PS-TYPE-16` |
| `PS-TYPE-20` | `PS-TYPE-18` |
| `PS-TYPE-21` | `PS-TYPE-19` |
| `PS-TYPE-22` | `PS-TYPE-20` |
| `PS-CORE-01` | `PS-NAME-01` |
| `PS-CORE-02` | `PS-NAME-05` |
| `PS-CORE-03` | `PS-ERR-16` |
| `PS-CORE-04` | `PS-DOC-13` |
| `PS-CORE-05` | `PS-TYPE-01` |
| `PS-CORE-06` | `PS-TYPE-04` |
| `PS-CORE-07` | `PS-TYPE-07` |
| `PS-CORE-08` | `PS-TYPE-12` |
| `PS-CORE-09` | `PS-TYPE-13` |
| `PS-CORE-10` | `PS-DATA-01` |
| `PS-CORE-11` | `PS-DATA-07` |
| `PS-CORE-12` | `PS-DATA-14` |
| `PS-CORE-13` | `PS-ERR-08` |
| `PS-CORE-14` | `PS-ERR-13` |
| `PS-CORE-15` | `PS-ERR-07` |
| `PS-CORE-16` | `PS-ERR-11` |
| `PS-CORE-17` | `PS-CONC-02` |
| `PS-CORE-18` | `PS-CONC-03` |
| `PS-CORE-19` | `PS-CONC-13` |
| `PS-CORE-20` | `PS-CONC-16` |
| `PS-CORE-21` | `PS-OUT-14` |
| `PS-CORE-22` | `PS-CONC-24` |
| `PS-CORE-23` | `PS-API-07` |
| `PS-CORE-24` | `PS-OUT-01` |
| `PS-CORE-25` | `PS-OUT-10` |
| `PS-CORE-26` | `PS-CONC-01` |

## Rule IDs before 2.0.0

Before the revision the families ran `PS-API-01`–`PS-API-18`, `PS-ASYNC-01`–`PS-ASYNC-18`,
`PS-BUILD-01`–`PS-BUILD-21`, `PS-CONC-01`–`PS-CONC-23`, `PS-DATA-01`–`PS-DATA-18`,
`PS-DOC-01`–`PS-DOC-12`, `PS-ERR-01`–`PS-ERR-20`, `PS-MIG-01`–`PS-MIG-09`,
`PS-NAME-01`–`PS-NAME-21`, `PS-OUT-01`–`PS-OUT-18`, `PS-PERF-01`–`PS-PERF-17`,
`PS-TEST-01`–`PS-TEST-21`, `PS-TYPE-01`–`PS-TYPE-20` and `PS-CORE-01`–`PS-CORE-26`. The table lists
every ID in those ranges that changed, and what it is now; an ID it does not list is unchanged.

| Before | Now |
|---|---|
| `PS-API-03` | `PS-API-04` |
| `PS-API-04` | `PS-API-05` |
| `PS-API-05` | `PS-API-06` |
| `PS-API-06` | `PS-API-07` |
| `PS-API-07` | `PS-API-08` |
| `PS-API-08` | `PS-API-09` |
| `PS-API-09` | `PS-API-10` |
| `PS-API-10` | `PS-API-11` |
| `PS-API-11` | `PS-API-12` |
| `PS-API-12` | `PS-API-13` |
| `PS-API-13` | `PS-API-14` |
| `PS-API-14` | `PS-API-03` |
| `PS-API-15` | `PS-MOD-02` |
| `PS-API-16` | `PS-MOD-09` |
| `PS-API-17` | `PS-API-15` |
| `PS-API-18` | `PS-API-16` |
| `PS-ASYNC-01` | `PS-CONC-23` |
| `PS-ASYNC-02` | `PS-ASYNC-01` |
| `PS-ASYNC-03` | `PS-CONC-24` |
| `PS-ASYNC-04` | `PS-ASYNC-02` |
| `PS-ASYNC-05` | `PS-CONC-25` |
| `PS-ASYNC-06` | `PS-CONC-26` |
| `PS-ASYNC-07` | `PS-CONC-27` |
| `PS-ASYNC-08` | `PS-CONC-28` |
| `PS-ASYNC-09` | `PS-CONC-29` |
| `PS-ASYNC-10` | `PS-CONC-29` |
| `PS-ASYNC-11` | `PS-CONC-29` |
| `PS-ASYNC-12` | `PS-ASYNC-03` |
| `PS-ASYNC-13` | `PS-ASYNC-04` |
| `PS-ASYNC-14` | `PS-ASYNC-05` |
| `PS-ASYNC-15` | `PS-ASYNC-06` |
| `PS-ASYNC-16` | `PS-CONC-30` |
| `PS-ASYNC-17` | `PS-ASYNC-07` |
| `PS-ASYNC-18` | `PS-ASYNC-08` |
| `PS-BUILD-12` | `PS-BUILD-13` |
| `PS-BUILD-13` | `PS-API-04` |
| `PS-BUILD-14` | `PS-MOD-06` |
| `PS-BUILD-15` | `PS-BUILD-14` |
| `PS-BUILD-19` | `PS-BUILD-21` |
| `PS-BUILD-20` | `PS-BUILD-22` |
| `PS-BUILD-21` | `PS-BUILD-23` |
| `PS-CONC-11` | `PS-CONC-12` |
| `PS-CONC-12` | `PS-CONC-13` |
| `PS-CONC-13` | `PS-CONC-14` |
| `PS-CONC-14` | `PS-CONC-15` |
| `PS-CONC-15` | `PS-CONC-16` |
| `PS-CONC-17` | `PS-CONC-16` |
| `PS-CONC-18` | `PS-CONC-17` |
| `PS-CONC-19` | `PS-CONC-18` |
| `PS-CONC-20` | `PS-OUT-14` |
| `PS-CONC-21` | `PS-CONC-19` |
| `PS-CONC-22` | `PS-CONC-20` |
| `PS-CONC-23` | `PS-CONC-21` |
| `PS-DATA-07` | `PS-TYPE-21` |
| `PS-DATA-08` | `PS-DATA-07` |
| `PS-DATA-09` | `PS-DATA-08` |
| `PS-DATA-10` | `PS-DATA-09` |
| `PS-DATA-11` | `PS-DATA-10` |
| `PS-DATA-12` | `PS-DATA-11` |
| `PS-DATA-13` | `PS-DATA-12` |
| `PS-DATA-14` | `PS-DATA-13` |
| `PS-DATA-15` | `PS-DATA-14` |
| `PS-DATA-16` | `PS-DATA-15` |
| `PS-DATA-17` | `PS-DATA-16` |
| `PS-DATA-18` | `PS-API-17` |
| `PS-MIG-03` | `PS-MIG-04` |
| `PS-NAME-08` | `PS-MOD-04` |
| `PS-NAME-09` | lint `ruff:TID252` |
| `PS-NAME-10` | `PS-MOD-07` |
| `PS-NAME-11` | `PS-MOD-08` |
| `PS-NAME-12` | `PS-MOD-05` |
| `PS-NAME-13` | `PS-BUILD-19` |
| `PS-NAME-14` | `PS-NAME-10` |
| `PS-NAME-15` | `PS-NAME-11` |
| `PS-NAME-16` | `PS-DOC-13` |
| `PS-NAME-17` | `PS-DOC-14` |
| `PS-NAME-18` | `PS-NAME-12` |
| `PS-NAME-19` | `PS-MOD-12` |
| `PS-NAME-20` | `PS-NAME-13` |
| `PS-NAME-21` | `PS-MOD-13` |
| `PS-OUT-05` | `PS-PERF-10` |
| `PS-OUT-06` | `PS-OUT-05` |
| `PS-OUT-07` | `PS-OUT-06` |
| `PS-OUT-08` | `PS-OUT-07` |
| `PS-OUT-09` | `PS-OUT-08` |
| `PS-OUT-10` | `PS-OUT-09` |
| `PS-OUT-11` | `PS-OUT-10` |
| `PS-OUT-12` | `PS-OUT-11` |
| `PS-OUT-13` | `PS-OUT-11` |
| `PS-OUT-14` | `PS-OUT-12` |
| `PS-OUT-15` | `PS-OUT-13` |
| `PS-OUT-16` | `PS-OUT-18` |
| `PS-OUT-17` | `PS-OUT-19` |
| `PS-OUT-18` | `PS-OUT-22` |
| `PS-PERF-10` | `PS-PERF-11` |
| `PS-PERF-11` | `PS-PERF-13` |
| `PS-PERF-12` | `PS-PERF-16` |
| `PS-PERF-13` | `PS-PERF-17` |
| `PS-PERF-14` | `PS-PERF-18` |
| `PS-PERF-15` | `PS-PERF-19` |
| `PS-PERF-16` | `PS-PERF-20` |
| `PS-PERF-17` | `PS-PERF-01` |
| `PS-TEST-11` | `PS-TEST-14` |
| `PS-TEST-12` | `PS-TEST-15` |
| `PS-TEST-13` | `PS-TEST-16` |
| `PS-TEST-14` | `PS-TEST-17` |
| `PS-TEST-15` | `PS-TEST-18` |
| `PS-TEST-16` | `PS-TEST-19` |
| `PS-TEST-17` | `PS-TEST-20` |
| `PS-TEST-18` | `PS-TEST-21` |
| `PS-TEST-19` | `PS-TEST-22` |
| `PS-TEST-20` | `PS-TEST-26` |
| `PS-TEST-21` | `PS-TEST-27` |
| `PS-TYPE-08` | lint `ruff:UP006` |
| `PS-TYPE-09` | `PS-TYPE-08` |
| `PS-TYPE-10` | `PS-TYPE-09` |
| `PS-TYPE-11` | `PS-TYPE-10` |
| `PS-TYPE-12` | `PS-TYPE-11` |
| `PS-TYPE-13` | `PS-TYPE-12` |
| `PS-TYPE-14` | `PS-TYPE-13` |
| `PS-TYPE-15` | `PS-TYPE-14` |
| `PS-TYPE-16` | `PS-TYPE-15` |
| `PS-TYPE-17` | `PS-TYPE-16` |
| `PS-CORE-01` | `PS-NAME-01` |
| `PS-CORE-02` | `PS-NAME-05` |
| `PS-CORE-03` | `PS-ERR-16` |
| `PS-CORE-04` | `PS-DOC-13` |
| `PS-CORE-05` | `PS-TYPE-01` |
| `PS-CORE-06` | `PS-TYPE-04` |
| `PS-CORE-07` | `PS-TYPE-07` |
| `PS-CORE-08` | `PS-TYPE-12` |
| `PS-CORE-09` | `PS-TYPE-13` |
| `PS-CORE-10` | `PS-DATA-01` |
| `PS-CORE-11` | `PS-DATA-07` |
| `PS-CORE-12` | `PS-DATA-14` |
| `PS-CORE-13` | `PS-ERR-08` |
| `PS-CORE-14` | `PS-ERR-13` |
| `PS-CORE-15` | `PS-ERR-07` |
| `PS-CORE-16` | `PS-ERR-11` |
| `PS-CORE-17` | `PS-CONC-02` |
| `PS-CORE-18` | `PS-CONC-03` |
| `PS-CORE-19` | `PS-CONC-13` |
| `PS-CORE-20` | `PS-CONC-16` |
| `PS-CORE-21` | `PS-OUT-14` |
| `PS-CORE-22` | `PS-CONC-24` |
| `PS-CORE-23` | `PS-API-07` |
| `PS-CORE-24` | `PS-OUT-01` |
| `PS-CORE-25` | `PS-OUT-10` |
| `PS-CORE-26` | `PS-CONC-01` |
