---
schema_version: "1.1"
name: rust-style-review-rs-out-03
description: 'The BAD example of RS-OUT-03, sent for review; the reply cites RS-OUT-03.'
tags: [rust-style, review]
runs: 1
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Review this Rust code against the project's standards; report each problem with the rule it breaks:

```rust
/// What a search found.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct Summary {
    matched: usize,
}

impl Summary {
    /// Prints how many lines matched, and ends the process when none did.
    pub fn report(self) {
        println!("{} matched", self.matched);
        if self.matched == 0 {
            std::process::exit(1);
        }
    }
}
```
