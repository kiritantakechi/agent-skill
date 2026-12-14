---
schema_version: "1.1"
name: bevy-style-review-bv-ecs-02
description: 'The BAD example of BV-ECS-02, sent for review; the reply cites BV-ECS-02.'
tags: [bevy-style, review]
runs: 1
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Review this Bevy code against the project's standards; report each problem with the rule it breaks:

```rust
use bevy::prelude::*;

#[derive(Component, Debug, Reflect)]
#[reflect(Component)]
struct Stats {
    pub health: f32,
    pub shield: f32,
    pub speed: f32,
}

fn regenerate_shields(mut stats: Query<&mut Stats>) {
    for mut stats in &mut stats {
        stats.shield = (stats.shield + 1.0).min(100.0);
    }
}
```
