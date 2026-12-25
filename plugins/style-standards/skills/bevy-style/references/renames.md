# Renamed Rule IDs

Scope: every rule ID a revision of this standard changed, and what it is now: a rule ID, a row of a
`Decided by tools` table, or a removal and its reason. It states no rules. An ID cited under an
earlier version of the plugin is in the first table named by a later one, and unchanged where there
is none.

## Rule IDs before 1.0.0

Before the revision the families ran `BV-ARC-01`–`BV-ARC-19`, `BV-ASS-01`–`BV-ASS-14`,
`BV-CAR-01`–`BV-CAR-21`, `BV-ECS-01`–`BV-ECS-32`, `BV-ERR-01`–`BV-ERR-17`, `BV-EVT-01`–`BV-EVT-20`,
`BV-MIG-01`–`BV-MIG-18`, `BV-SCH-01`–`BV-SCH-26`, `BV-STA-01`–`BV-STA-22`, `BV-TST-01`–`BV-TST-15`,
`BV-UI-01`–`BV-UI-21` and `BV-CORE-01`–`BV-CORE-24`. The table lists every ID in those ranges that
changed, and what it is now; an ID it does not list is unchanged.

| Before | Now |
|---|---|
| `BV-ARC-01` | `BV-ARCH-01` |
| `BV-ARC-02` | `BV-ARCH-02` |
| `BV-ARC-03` | `BV-ARCH-03` |
| `BV-ARC-04` | `BV-ARCH-04` |
| `BV-ARC-05` | `BV-ARCH-05` |
| `BV-ARC-06` | `BV-ARCH-06` |
| `BV-ARC-07` | `BV-ARCH-07` |
| `BV-ARC-08` | `BV-ARCH-08` |
| `BV-ARC-09` | `BV-ARCH-09` |
| `BV-ARC-10` | `BV-ARCH-10` |
| `BV-ARC-11` | `BV-ARCH-11` |
| `BV-ARC-12` | `BV-ARCH-12` |
| `BV-ARC-13` | `BV-ARCH-13` |
| `BV-ARC-14` | `BV-ARCH-11` |
| `BV-ARC-15` | `BV-ARCH-14` |
| `BV-ARC-16` | `BV-ARCH-15` |
| `BV-ARC-17` | `BV-ARCH-16` |
| `BV-ARC-18` | `BV-ARCH-17` |
| `BV-ARC-19` | `BV-ARCH-15` |
| `BV-ASS-01` | `BV-ASSET-01` |
| `BV-ASS-02` | `BV-ASSET-02` |
| `BV-ASS-03` | `BV-ASSET-02` |
| `BV-ASS-04` | `BV-ECS-13` |
| `BV-ASS-05` | `BV-ASSET-03` |
| `BV-ASS-06` | `BV-ASSET-04` |
| `BV-ASS-07` | `BV-ASSET-05` |
| `BV-ASS-08` | `BV-ASSET-06` |
| `BV-ASS-09` | `BV-ASSET-07` |
| `BV-ASS-10` | `BV-ASSET-08` |
| `BV-ASS-11` | `BV-ASSET-09` |
| `BV-ASS-12` | `BV-ECS-15` |
| `BV-ASS-13` | `BV-ASSET-10` |
| `BV-ASS-14` | `BV-ASSET-01` |
| `BV-CAR-01` | `BV-BUILD-01` |
| `BV-CAR-02` | `BV-BUILD-02` |
| `BV-CAR-03` | `BV-BUILD-03` |
| `BV-CAR-04` | `BV-BUILD-04` |
| `BV-CAR-05` | `BV-BUILD-05` |
| `BV-CAR-06` | `BV-BUILD-06` |
| `BV-CAR-07` | `BV-BUILD-07` |
| `BV-CAR-08` | `BV-BUILD-08` |
| `BV-CAR-09` | `BV-BUILD-09` |
| `BV-CAR-10` | `BV-BUILD-10` |
| `BV-CAR-11` | `BV-BUILD-11` |
| `BV-CAR-12` | `BV-BUILD-12` |
| `BV-CAR-13` | `BV-BUILD-12` |
| `BV-CAR-14` | `BV-BUILD-12` |
| `BV-CAR-15` | `BV-BUILD-12` |
| `BV-CAR-16` | removed — RS-BUILD-22 states it, and assets/Cargo.toml does it |
| `BV-CAR-17` | removed — `bevy_lint` is a community linter the Bevy project does not maintain, and it has stalled; every rule it backed keeps its own Check |
| `BV-CAR-18` | `BV-BUILD-13` |
| `BV-CAR-19` | `BV-BUILD-14` |
| `BV-CAR-20` | removed — RS-BUILD-06 and RS-BUILD-33 state it |
| `BV-CAR-21` | removed — RS-BUILD-39 states it |
| `BV-ECS-08` | `BV-ECS-06` |
| `BV-ECS-09` | `BV-ECS-08` |
| `BV-ECS-10` | `BV-ECS-09` |
| `BV-ECS-11` | `BV-ECS-10` |
| `BV-ECS-12` | `BV-ECS-11` |
| `BV-ECS-13` | `BV-ECS-12` |
| `BV-ECS-14` | `BV-ECS-13` |
| `BV-ECS-15` | `BV-ECS-14` |
| `BV-ECS-16` | `BV-ECS-15` |
| `BV-ECS-17` | `BV-ECS-16` |
| `BV-ECS-18` | `BV-ECS-17` |
| `BV-ECS-19` | lint `clippy:unwrap_used` |
| `BV-ECS-20` | `BV-ECS-18` |
| `BV-ECS-21` | `BV-ECS-19` |
| `BV-ECS-22` | `BV-ECS-20` |
| `BV-ECS-23` | `BV-ECS-21` |
| `BV-ECS-24` | `BV-ECS-22` |
| `BV-ECS-25` | `BV-ECS-23` |
| `BV-ECS-26` | `BV-ECS-24` |
| `BV-ECS-27` | `BV-ECS-25` |
| `BV-ECS-28` | `BV-ECS-26` |
| `BV-ECS-29` | `BV-SCHED-08` |
| `BV-ECS-30` | `BV-ECS-27` |
| `BV-ECS-31` | `BV-ECS-28` |
| `BV-ECS-32` | `BV-ECS-29` |
| `BV-ERR-07` | lint `clippy:unwrap_used` |
| `BV-ERR-08` | lint `clippy:indexing_slicing` |
| `BV-ERR-09` | `BV-ERR-07` |
| `BV-ERR-10` | `BV-ERR-08` |
| `BV-ERR-11` | removed — RS-ERR-02 states it |
| `BV-ERR-12` | `BV-MIG-02` |
| `BV-ERR-13` | `BV-ERR-01` |
| `BV-ERR-14` | removed — RS-OUT-06 states it: the errors chapter cites it, with LogPlugin as the subscriber |
| `BV-ERR-15` | `BV-ERR-05` |
| `BV-ERR-16` | `BV-ERR-09` |
| `BV-ERR-17` | `BV-ERR-10` |
| `BV-EVT-01` | `BV-EVENT-01` |
| `BV-EVT-02` | `BV-EVENT-02` |
| `BV-EVT-03` | `BV-EVENT-03` |
| `BV-EVT-04` | `BV-EVENT-04` |
| `BV-EVT-05` | `BV-EVENT-05` |
| `BV-EVT-06` | `BV-EVENT-06` |
| `BV-EVT-07` | `BV-SCHED-08` |
| `BV-EVT-08` | `BV-EVENT-07` |
| `BV-EVT-09` | `BV-EVENT-08` |
| `BV-EVT-10` | `BV-EVENT-09` |
| `BV-EVT-11` | `BV-EVENT-10` |
| `BV-EVT-12` | `BV-EVENT-11` |
| `BV-EVT-13` | `BV-EVENT-12` |
| `BV-EVT-14` | `BV-EVENT-13` |
| `BV-EVT-15` | `BV-EVENT-14` |
| `BV-EVT-16` | `BV-EVENT-15` |
| `BV-EVT-17` | `BV-SCHED-16` |
| `BV-EVT-18` | `BV-EVENT-16` |
| `BV-EVT-19` | `BV-EVENT-17` |
| `BV-EVT-20` | `BV-EVENT-18` |
| `BV-MIG-02` | lint `rustc:deprecated` |
| `BV-MIG-03` | `BV-MIG-02` |
| `BV-MIG-04` | `BV-ECS-06` |
| `BV-MIG-05` | `BV-VIEW-04` |
| `BV-MIG-06` | `BV-VIEW-03` |
| `BV-MIG-07` | `BV-ECS-11` |
| `BV-MIG-08` | `BV-ERR-01` |
| `BV-MIG-09` | `BV-ECS-13` |
| `BV-MIG-10` | `BV-EVENT-01` |
| `BV-MIG-11` | `BV-EVENT-13` |
| `BV-MIG-12` | `BV-ARCH-10` |
| `BV-MIG-13` | `BV-MIG-02` |
| `BV-MIG-14` | `BV-MIG-02` |
| `BV-MIG-15` | `BV-STATE-01` |
| `BV-MIG-16` | `BV-MIG-02` |
| `BV-MIG-17` | `BV-MIG-02` |
| `BV-MIG-18` | `BV-MIG-03` |
| `BV-SCH-01` | `BV-SCHED-01` |
| `BV-SCH-02` | `BV-SCHED-02` |
| `BV-SCH-03` | `BV-SCHED-03` |
| `BV-SCH-04` | `BV-SCHED-01` |
| `BV-SCH-05` | `BV-SCHED-04` |
| `BV-SCH-06` | `BV-SCHED-05` |
| `BV-SCH-07` | `BV-SCHED-06` |
| `BV-SCH-08` | `BV-SCHED-07` |
| `BV-SCH-09` | `BV-SCHED-09` |
| `BV-SCH-10` | `BV-SCHED-10` |
| `BV-SCH-11` | `BV-SCHED-11` |
| `BV-SCH-12` | `BV-SCHED-12` |
| `BV-SCH-13` | `BV-SCHED-13` |
| `BV-SCH-14` | `BV-SCHED-12` |
| `BV-SCH-15` | `BV-SCHED-14` |
| `BV-SCH-16` | `BV-SCHED-15` |
| `BV-SCH-17` | `BV-SCHED-16` |
| `BV-SCH-18` | `BV-SCHED-17` |
| `BV-SCH-19` | `BV-SCHED-18` |
| `BV-SCH-20` | `BV-SCHED-19` |
| `BV-SCH-21` | `BV-SCHED-16` |
| `BV-SCH-22` | `BV-SCHED-20` |
| `BV-SCH-23` | `BV-SCHED-21` |
| `BV-SCH-24` | `BV-SCHED-22` |
| `BV-SCH-25` | `BV-SCHED-23` |
| `BV-SCH-26` | `BV-SCHED-24` |
| `BV-STA-01` | `BV-STATE-01` |
| `BV-STA-02` | `BV-STATE-03` |
| `BV-STA-03` | `BV-ARCH-11` |
| `BV-STA-04` | `BV-STATE-04` |
| `BV-STA-05` | `BV-STATE-05` |
| `BV-STA-06` | `BV-STATE-06` |
| `BV-STA-07` | `BV-ECS-15` |
| `BV-STA-08` | `BV-STATE-07` |
| `BV-STA-09` | `BV-STATE-08` |
| `BV-STA-10` | `BV-STATE-09` |
| `BV-STA-11` | `BV-STATE-10` |
| `BV-STA-12` | `BV-STATE-11` |
| `BV-STA-13` | `BV-STATE-10` |
| `BV-STA-14` | `BV-STATE-12` |
| `BV-STA-15` | `BV-STATE-13` |
| `BV-STA-16` | `BV-SCHED-16` |
| `BV-STA-17` | `BV-STATE-14` |
| `BV-STA-18` | `BV-STATE-15` |
| `BV-STA-19` | `BV-STATE-16` |
| `BV-STA-20` | `BV-STATE-17` |
| `BV-STA-21` | `BV-STATE-18` |
| `BV-STA-22` | `BV-STATE-19` |
| `BV-TST-01` | `BV-ARCH-01` |
| `BV-TST-02` | `BV-TEST-02` |
| `BV-TST-03` | `BV-TEST-01` |
| `BV-TST-04` | `BV-TEST-02` |
| `BV-TST-05` | `BV-TEST-03` |
| `BV-TST-06` | `BV-TEST-04` |
| `BV-TST-07` | `BV-TEST-05` |
| `BV-TST-08` | `BV-ECS-28` |
| `BV-TST-09` | `BV-TEST-05` |
| `BV-TST-10` | `BV-TEST-06` |
| `BV-TST-11` | `BV-TEST-07` |
| `BV-TST-12` | removed — RS-TEST-02 states it: the testing chapter cites it, with what a Bevy test asserts |
| `BV-TST-13` | `BV-TEST-08` |
| `BV-TST-14` | `BV-TEST-09` |
| `BV-TST-15` | `BV-SCHED-21` |
| `BV-UI-01` | `BV-VIEW-01` |
| `BV-UI-02` | `BV-VIEW-02` |
| `BV-UI-03` | `BV-VIEW-03` |
| `BV-UI-04` | `BV-VIEW-04` |
| `BV-UI-05` | `BV-VIEW-05` |
| `BV-UI-06` | `BV-VIEW-06` |
| `BV-UI-07` | `BV-VIEW-07` |
| `BV-UI-08` | `BV-VIEW-08` |
| `BV-UI-09` | `BV-VIEW-09` |
| `BV-UI-10` | `BV-VIEW-10` |
| `BV-UI-11` | `BV-VIEW-11` |
| `BV-UI-12` | `BV-VIEW-12` |
| `BV-UI-13` | `BV-VIEW-13` |
| `BV-UI-14` | `BV-VIEW-14` |
| `BV-UI-15` | `BV-VIEW-15` |
| `BV-UI-16` | `BV-VIEW-16` |
| `BV-UI-17` | `BV-VIEW-17` |
| `BV-UI-18` | `BV-VIEW-18` |
| `BV-UI-19` | `BV-VIEW-19` |
| `BV-UI-20` | `BV-VIEW-20` |
| `BV-UI-21` | `BV-VIEW-19` |
| `BV-CORE-01` | `BV-ARCH-01` |
| `BV-CORE-02` | `BV-ARCH-02` |
| `BV-CORE-03` | `BV-ARCH-04` |
| `BV-CORE-04` | `BV-ARCH-09` |
| `BV-CORE-05` | `BV-ECS-02` |
| `BV-CORE-06` | `BV-ECS-06` |
| `BV-CORE-07` | `BV-ECS-16` |
| `BV-CORE-08` | `BV-ECS-24` |
| `BV-CORE-09` | `BV-ECS-19` |
| `BV-CORE-10` | `BV-ECS-03` |
| `BV-CORE-11` | `BV-SCHED-01` |
| `BV-CORE-12` | `BV-SCHED-12` |
| `BV-CORE-13` | `BV-SCHED-16` |
| `BV-CORE-14` | `BV-SCHED-05` |
| `BV-CORE-15` | `BV-EVENT-01` |
| `BV-CORE-16` | `BV-EVENT-08` |
| `BV-CORE-17` | `BV-EVENT-04` |
| `BV-CORE-18` | `BV-ERR-01` |
| `BV-CORE-19` | `BV-ERR-05` |
| `BV-CORE-20` | `BV-ERR-07` |
| `BV-CORE-21` | `BV-ARCH-16` |
| `BV-CORE-22` | `BV-BUILD-04` |
| `BV-CORE-23` | `BV-BUILD-02` |
| `BV-CORE-24` | `BV-BUILD-12` |

## Rule IDs before 2.0.0

Before the revision the families ran `BV-ARCH-01`–`BV-ARCH-17`, `BV-ASSET-01`–`BV-ASSET-11`,
`BV-BUILD-01`–`BV-BUILD-16`, `BV-ECS-01`–`BV-ECS-30`, `BV-ERR-01`–`BV-ERR-11`,
`BV-EVENT-01`–`BV-EVENT-19`, `BV-MIG-01`–`BV-MIG-18`, `BV-SCHED-01`–`BV-SCHED-23`,
`BV-STATE-01`–`BV-STATE-18`, `BV-TEST-01`–`BV-TEST-10`, `BV-VIEW-01`–`BV-VIEW-21` and
`BV-CORE-01`–`BV-CORE-24`. The table lists every ID in those ranges that changed, and what it is
now; an ID it does not list is unchanged.

| Before | Now |
|---|---|
| `BV-ASSET-11` | `BV-ASSET-01` |
| `BV-BUILD-13` | `BV-BUILD-12` |
| `BV-BUILD-14` | `BV-BUILD-12` |
| `BV-BUILD-15` | `BV-BUILD-13` |
| `BV-BUILD-16` | `BV-BUILD-14` |
| `BV-ECS-27` | `BV-SCHED-08` |
| `BV-ECS-28` | `BV-ECS-27` |
| `BV-ECS-29` | `BV-ECS-28` |
| `BV-ECS-30` | `BV-ECS-29` |
| `BV-ERR-09` | removed — RS-OUT-06 states it: the errors chapter cites it, with LogPlugin as the subscriber |
| `BV-ERR-10` | `BV-ERR-09` |
| `BV-ERR-11` | `BV-ERR-10` |
| `BV-EVENT-07` | `BV-SCHED-08` |
| `BV-EVENT-08` | `BV-EVENT-07` |
| `BV-EVENT-09` | `BV-EVENT-08` |
| `BV-EVENT-10` | `BV-EVENT-09` |
| `BV-EVENT-11` | `BV-EVENT-10` |
| `BV-EVENT-12` | `BV-EVENT-11` |
| `BV-EVENT-13` | `BV-EVENT-12` |
| `BV-EVENT-14` | `BV-EVENT-13` |
| `BV-EVENT-15` | `BV-EVENT-14` |
| `BV-EVENT-16` | `BV-EVENT-15` |
| `BV-EVENT-17` | `BV-EVENT-16` |
| `BV-EVENT-18` | `BV-EVENT-17` |
| `BV-EVENT-19` | `BV-EVENT-18` |
| `BV-MIG-03` | `BV-ECS-06` |
| `BV-MIG-04` | `BV-VIEW-04` |
| `BV-MIG-05` | `BV-VIEW-03` |
| `BV-MIG-06` | `BV-ECS-11` |
| `BV-MIG-07` | `BV-ERR-01` |
| `BV-MIG-08` | `BV-EVENT-01` |
| `BV-MIG-09` | `BV-ARCH-10` |
| `BV-MIG-10` | `BV-MIG-02` |
| `BV-MIG-11` | `BV-MIG-02` |
| `BV-MIG-12` | `BV-MIG-02` |
| `BV-MIG-13` | `BV-MIG-02` |
| `BV-MIG-14` | `BV-EVENT-13` |
| `BV-MIG-15` | `BV-MIG-02` |
| `BV-MIG-16` | lint `rustc:deprecated` |
| `BV-MIG-17` | `BV-MIG-02` |
| `BV-MIG-18` | `BV-MIG-03` |
| `BV-SCHED-08` | `BV-SCHED-09` |
| `BV-SCHED-09` | `BV-SCHED-10` |
| `BV-SCHED-10` | `BV-SCHED-11` |
| `BV-SCHED-11` | `BV-SCHED-12` |
| `BV-SCHED-12` | `BV-SCHED-13` |
| `BV-SCHED-13` | `BV-SCHED-14` |
| `BV-SCHED-14` | `BV-SCHED-15` |
| `BV-SCHED-15` | `BV-SCHED-16` |
| `BV-SCHED-16` | `BV-SCHED-17` |
| `BV-SCHED-17` | `BV-SCHED-18` |
| `BV-SCHED-18` | `BV-SCHED-19` |
| `BV-SCHED-19` | `BV-SCHED-20` |
| `BV-SCHED-20` | `BV-SCHED-21` |
| `BV-SCHED-21` | `BV-SCHED-22` |
| `BV-SCHED-22` | `BV-SCHED-23` |
| `BV-SCHED-23` | `BV-SCHED-24` |
| `BV-STATE-02` | `BV-STATE-03` |
| `BV-STATE-03` | `BV-STATE-04` |
| `BV-STATE-04` | `BV-STATE-05` |
| `BV-STATE-05` | `BV-STATE-06` |
| `BV-STATE-06` | `BV-STATE-07` |
| `BV-STATE-07` | `BV-STATE-08` |
| `BV-STATE-08` | `BV-STATE-09` |
| `BV-STATE-09` | `BV-STATE-10` |
| `BV-STATE-10` | `BV-STATE-11` |
| `BV-STATE-11` | `BV-STATE-12` |
| `BV-STATE-12` | `BV-STATE-13` |
| `BV-STATE-13` | `BV-STATE-14` |
| `BV-STATE-14` | `BV-STATE-15` |
| `BV-STATE-15` | `BV-STATE-16` |
| `BV-STATE-16` | `BV-STATE-17` |
| `BV-STATE-17` | `BV-STATE-18` |
| `BV-STATE-18` | `BV-STATE-19` |
| `BV-TEST-08` | removed — RS-TEST-02 states it: the testing chapter cites it, with what a Bevy test asserts |
| `BV-TEST-09` | `BV-TEST-08` |
| `BV-TEST-10` | `BV-TEST-09` |
| `BV-VIEW-21` | `BV-VIEW-19` |
| `BV-CORE-01` | `BV-ARCH-01` |
| `BV-CORE-02` | `BV-ARCH-02` |
| `BV-CORE-03` | `BV-ARCH-04` |
| `BV-CORE-04` | `BV-ARCH-09` |
| `BV-CORE-05` | `BV-ECS-02` |
| `BV-CORE-06` | `BV-ECS-06` |
| `BV-CORE-07` | `BV-ECS-16` |
| `BV-CORE-08` | `BV-ECS-24` |
| `BV-CORE-09` | `BV-ECS-19` |
| `BV-CORE-10` | `BV-ECS-03` |
| `BV-CORE-11` | `BV-SCHED-01` |
| `BV-CORE-12` | `BV-SCHED-12` |
| `BV-CORE-13` | `BV-SCHED-16` |
| `BV-CORE-14` | `BV-SCHED-05` |
| `BV-CORE-15` | `BV-EVENT-01` |
| `BV-CORE-16` | `BV-EVENT-08` |
| `BV-CORE-17` | `BV-EVENT-04` |
| `BV-CORE-18` | `BV-ERR-01` |
| `BV-CORE-19` | `BV-ERR-05` |
| `BV-CORE-20` | `BV-ERR-07` |
| `BV-CORE-21` | `BV-ARCH-16` |
| `BV-CORE-22` | `BV-BUILD-04` |
| `BV-CORE-23` | `BV-BUILD-02` |
| `BV-CORE-24` | `BV-BUILD-12` |
