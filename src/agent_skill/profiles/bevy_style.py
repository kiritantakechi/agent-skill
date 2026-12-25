"""bevy-style: its own `[M]` rules, applied to its own examples.

Most of its mechanical rules are `rg` commands in their own
`**Check:**`, which the self-application check runs. What is here is
what a line-oriented pattern cannot decide: whether a derive list
contains a name, and whether a type's name matches the trait it
implements.
"""

import re
lazy from collections.abc import Iterator
lazy from typing import Final

from agent_skill.ids import Pin
from agent_skill.lang.rust import ATTRIBUTE_LINTS, Library, RustCrate
from agent_skill.profiles import rust_style
from agent_skill.profiles.record import (
    Delta,
    Evals,
    NotDecisive,
    Profile,
    keyed,
    listed,
    rules,
)
from agent_skill.report import Branch, Finding, Level
from agent_skill.text import group
lazy from agent_skill.examples import Block

#: `#[derive(Component, Debug, …)]`, possibly wrapped across lines by
#: rustfmt.
DERIVE: Final = re.compile(r"#\[derive\(([^)]*)\)\]", re.DOTALL)

#: A component declaration, with whatever attributes sit above it.
COMPONENT: Final = re.compile(
    r"(?P<attrs>(?:#\[[^\]]*\]\n)*)(?:pub )?struct (?P<name>\w+)"
    r"(?:\((?P<tuple>[^)]*)\)\s*;|\s*\{(?P<named>[^}]*)\}|\s*;)",
    re.DOTALL,
)

#: An attribute on a field, which `pub` follows rather than precedes.
FIELD_ATTR: Final = re.compile(r"#\[[^\]]*\]\s*")

#: BV-ECS-03 on every component; BV-ECS-09 adds the rest on a marker.
DATA_DERIVES: Final = ("Debug", "Reflect")
MARKER_DERIVES: Final = ("Debug", "Clone", "Copy", "Default", "Reflect")

#: BV-ARCH-10 — the two traits whose implementors carry a suffix.
SUFFIX: Final = frozendict({"Plugin": "Plugin", "SystemSet": "Systems"})

IMPL_PLUGIN: Final = re.compile(r"^impl Plugin for (\w+)", re.MULTILINE)

# The branches of `conventions` this standard's own rules fire through.
COMPONENT_DERIVE: Final = Branch("conventions", "bv_component_derive", Level.FAIL)
COMPONENT_REFLECT: Final = Branch("conventions", "bv_component_reflect", Level.FAIL)
PRIVATE_FIELD: Final = Branch("conventions", "bv_private_field", Level.FAIL)
PLUGIN_SUFFIX: Final = Branch("conventions", "bv_plugin_suffix", Level.FAIL)
PLUGIN_DERIVE: Final = Branch("conventions", "bv_plugin_derive", Level.FAIL)
SET_SUFFIX: Final = Branch("conventions", "bv_set_suffix", Level.FAIL)

#: Bevy, as the examples use it: the `*_api` collections, which hold
#: every type a game names, without `bevy_render`, winit or wgpu.
#: `scene` is there for `bsn!`, the one surface whose grammar is not
#: Rust, and so the one that most needs a compiler behind it;
#: `bevy_ui_widgets` for the text input, which the `ui` collection a
#: game uses includes and `ui_api` does not.
BEVY: Final = Library(
    Pin.parse("bevy=0.20.1"),
    features=("std", "2d_api", "3d_api", "ui_api", "scene", "bevy_ui_widgets"),
)

#: The crate the examples are compiled as: `rust-style`'s table and
#: `clippy.toml`, with `unsafe` forbidden outright and two lints off
#: (BV-BUILD-12).
#:
#:   * `elided_lifetimes_in_paths` fires on every system parameter.
#:     `Query<'_, '_, …>` and `Res<'_, T>` satisfy it and stay a valid
#:     system, so turning it off is a judgment about noise.
#:   * `needless_pass_by_value` fires on every `Res<T>`, and has no
#:     compliant form: the `&Res<'_, T>` it suggests is no
#:     `SystemParam` (E0277).
#:
#: `type_complexity` and `too_many_arguments` fire on ordinary Bevy code
#: too, and stay on: a `type` alias and `#[derive(SystemParam)]` silence
#: them, and both are the better code (BV-ECS-19, BV-SCHED-10).
CRATE: Final = RustCrate(
    name="bevy-style-verify",
    library=BEVY,
    clippy=rust_style.CRATE.clippy,
    unverifiable=ATTRIBUTE_LINTS | {"rust.missing_docs"},
    excused={"missing_docs": rust_style.DOCUMENTS},
    lints={
        "rust": {
            **rust_style.CRATE.lints["rust"],
            "unsafe_code": '"forbid"',
            "elided_lifetimes_in_paths": '"allow"',
        },
        "clippy": {
            **rust_style.CRATE.lints["clippy"],
            "needless_pass_by_value": '"allow"',
        },
        "rustdoc": rust_style.CRATE.lints["rustdoc"],
    },
)


def component_shape(block: Block) -> Iterator[Finding]:
    """Check each component in this standard's examples for its shape.

    BV-ECS-01 public fields, BV-ECS-03 `Debug` and `Reflect` with
    `#[reflect(Component)]`, BV-ECS-09 the rest of a marker's derives.
    """
    for m in COMPONENT.finditer(block.body):
        attrs, name = m.group("attrs"), m.group("name")
        derives: set[str] = set()
        for d in DERIVE.finditer(attrs):
            derives |= {t.strip() for t in d.group(1).split(",")}
        if "Component" not in derives:
            continue
        where = block.where_at(block.body[: m.start()].count("\n"))

        fields = (group(m, "tuple") or group(m, "named")).strip()
        want = MARKER_DERIVES if not fields else DATA_DERIVES
        for trait in want:
            if trait not in derives:
                rule = "BV-ECS-03" if trait in DATA_DERIVES else "BV-ECS-09"
                yield Finding(
                    f"{rule}: component `{name}` does not derive `{trait}`",
                    where,
                    COMPONENT_DERIVE,
                )
        if "#[reflect(Component)]" not in attrs:
            yield Finding(
                f"BV-ECS-03: component `{name}` has no `#[reflect(Component)]`",
                where,
                COMPONENT_REFLECT,
            )

        # The collection side of a relationship is the one component
        # whose field is private, because the engine maintains it.
        if "relationship_target" in attrs:
            continue
        for member in (f.strip() for f in fields.split(",") if f.strip()):
            if not FIELD_ATTR.sub("", member).strip().startswith("pub "):
                yield Finding(
                    f"BV-ECS-01: `{name}` has a private field — {member}",
                    where,
                    PRIVATE_FIELD,
                )


def suffixes(block: Block) -> Iterator[Finding]:
    """Check BV-ARCH-09 and BV-ARCH-10: a plugin type's name, derives.

    A plugin written as a function is what BV-ARCH-09's own pattern
    finds; read here is the type, its name and its derives.
    """
    for m in IMPL_PLUGIN.finditer(block.body):
        name = m.group(1)
        where = block.where_at(block.body[: m.start()].count("\n"))
        if not name.endswith(SUFFIX["Plugin"]):
            yield Finding(
                f"BV-ARCH-10: `{name}` implements `Plugin` "
                "and does not end in `Plugin`",
                where,
                PLUGIN_SUFFIX,
            )
        declared = re.search(
            rf"((?:#\[[^\]]*\]\s*)*)\bpub struct {re.escape(name)}\b", block.body
        )
        if declared is None:
            continue  # declared elsewhere; the block only shows the impl
        derives = set()
        for d in DERIVE.finditer(declared.group(1)):
            derives |= {t.strip() for t in d.group(1).split(",")}
        for required in ("Debug", "Default"):
            if required not in derives:
                yield Finding(
                    f"BV-ARCH-09: plugin type `{name}` does not derive `{required}`",
                    where,
                    PLUGIN_DERIVE,
                )

    lines = block.lines
    for i, line in enumerate(lines):
        if "derive(" not in line or "SystemSet" not in line:
            continue
        decl = next(
            (ln for ln in lines[i + 1 : i + 3] if re.search(r"\b(struct|enum)\b", ln)),
            "",
        )
        name = re.search(r"\b(?:struct|enum)\s+(\w+)", decl)
        if name and not name.group(1).endswith(SUFFIX["SystemSet"]):
            yield Finding(
                f"BV-ARCH-10: `{name.group(1)}` derives `SystemSet` "
                "and does not end in `Systems`",
                block.where_at(i),
                SET_SUFFIX,
            )


PROFILE: Final = Profile(
    name="bevy-style",
    prefix="BV",
    languages=("rust",),
    marked_languages=("toml", "bash", "yaml"),
    tools=("rustc", "clippy", "rustdoc"),
    language="Bevy",
    verified_as=(
        "compiles as written against Bevy {pin} on Rust {toolchain}, edition 2024"
    ),
    # rust-style's: a delta's `[M!]` is its anchor's, and SKILL.md says
    # how a game reads it.
    strict_scope="library and high-reliability",
    delta=Delta(
        anchor="rust-style",
        step=(
            "**Load `rust-style` as well** for anything that is a Rust question "
            "rather than a Bevy question."
        ),
    ),
    toolchain=CRATE,
    # The engine, not the language: what the H1 names.
    subject=BEVY.pin,
    fires=keyed(
        {
            "BV-ARCH-12": ("    fn is_unique(&self) -> bool {",),
            "BV-ASSET-03": (
                (
                    "const LOGO: Handle<Image> = "
                    'uuid_handle!("1347c9b7-c46a-48e7-b7b8-023a354b7cac");'
                ),
            ),
            "BV-ASSET-07": (
                'let atlas = server.load_with_settings("atlas.png", srgb);',
            ),
            "BV-ASSET-10": (
                'let level = std::fs::read_to_string("assets/levels/1.ron")?;',
            ),
            "BV-BUILD-01": ('bevy_ecs = "0.20"',),
            "BV-BUILD-08": (
                'bevy = { version = "=0.20.1", features = ["2d", "dynamic_linking"] }',
            ),
            "BV-BUILD-11": ("app.add_plugins(RenderDebugOverlayPlugin::default());",),
            "BV-ECS-05": ("#[non_exhaustive]",),
            "BV-ECS-06": (
                "#[derive(Bundle, Default)]",
                "fn enemy_bundle() -> impl Bundle {",
            ),
            "BV-EVENT-03": ("#[derive(Message, Event, Debug, Clone)]",),
            "BV-EVENT-04": ("app.init_resource::<Messages<DamageDealt>>();",),
            "BV-EVENT-05": ("for hit in hits.iter_current_update_messages() {",),
            "BV-EVENT-08": ("commands.trigger_targets(Damage(5), target);",),
            "BV-EVENT-09": ("let victim = trigger.target();",),
            "BV-EVENT-11": ("impl SetEntityEventTarget for Died {",),
            "BV-EVENT-13": (
                "fn on_spawn(trigger: Trigger<OnAdd, Enemy>, mut commands: Commands) {",
                "fn on_enemy_added(add: On<Add, Enemy>, mut commands: Commands) {",
                (
                    "let observer = Observer::new("
                    '|add: On<Add>| info!("{}", add.entity))'
                    ".with_component(health);"
                ),
            ),
            "BV-EVENT-18": (
                "fn on_died(trigger: On<Died>, mut score: ResMut<Score>) {",
            ),
            "BV-MIG-02": (
                "commands.spawn((Mesh3d(mesh), MeshMaterial3d(material), MeshTag(7)));",
                "Sprite { anchor: Anchor::Center, ..default() },",
            ),
            "BV-SCHED-20": (
                (
                    "app.add_systems("
                    "Update, (spawn_wave, ApplyDeferred, count_wave).chain());"
                ),
            ),
            "BV-SCHED-22": ("schedule.set_executor(SingleThreadedExecutor::new());",),
            "BV-STATE-02": ("fn sweep(all: Query<Entity>, mut commands: Commands) {",),
            "BV-STATE-10": ("pub struct Paused(pub bool);",),
            "BV-STATE-16": ("fn force_menu(mut state: ResMut<State<Screen>>) {",),
            "BV-STATE-17": ("next.as_mut().set_if_neq(Screen::Playing);",),
            "BV-TEST-05": ("std::thread::sleep(Duration::from_millis(20));",),
            "BV-VIEW-04": (
                "TextFont { font: FontSource::SansSerif, ..default() },",
                "TextFont { font: FontSource::SystemUi, ..default() },",
            ),
            "BV-VIEW-06": (
                (
                    "fn style_buttons("
                    "mut buttons: Query<(&Interaction, &mut BackgroundColor)>) {"
                ),
            ),
            "BV-VIEW-15": (
                "fn hide(mut views: Query<&mut ViewVisibility, With<Ghost>>) {",
            ),
            "BV-VIEW-16": (
                "fn refit(mut boxes: Query<&mut Aabb>) {",
                "commands.entity(ghost).remove::<Aabb>();",
            ),
            "BV-VIEW-18": ("#import bevy_pbr::forward_io::VertexOutput",),
        }
    ),
    unproven=rules("BV-ARCH-09"),
    not_decisive=keyed(
        {
            "BV-ECS-11": NotDecisive(
                "Vec<Entity>",
                "the span finds every `Vec<Entity>`; whether that link is a "
                "relationship, or carries a written reason it cannot be one, decides",
            ),
            "BV-ECS-13": NotDecisive(
                "Handle<",
                "the span finds every handle; whether it sits bare inside a `spawn` "
                "tuple rather than in a component of its own decides",
            ),
            "BV-MIG-03": NotDecisive(
                ".clone()",
                "the span finds every `.clone()`; whether the receiver is a `Ref<`, "
                "where the call's meaning changed, decides — and the type is not on "
                "the line",
            ),
            "BV-SCHED-09": NotDecisive(
                "just_pressed",
                "the span finds every input read; whether the system runs in "
                "`FixedUpdate` rather than `Update` decides, and the schedule is not "
                "on the line",
            ),
            "BV-SCHED-13": NotDecisive(
                "configure_sets",
                "the span finds every set configuration; whether that set is "
                "configured more than once decides, which is a fact about the whole "
                "file",
            ),
            "BV-SCHED-24": NotDecisive(
                "run_if",
                "the span finds every run condition; whether it gates on a `paused` "
                "flag rather than on `Time<Virtual>` decides",
            ),
            "BV-STATE-04": NotDecisive(
                "insert_resource",
                "the span finds every `insert_resource`; whether it is inside a "
                "`Startup` system, and whether the value depends on the world, decides",
            ),
            "BV-TEST-07": NotDecisive(
                "entities().len()",
                "the span finds every entity count; whether the assert is about a "
                "total rather than about the component the test cares about decides",
            ),
            "BV-VIEW-04": NotDecisive(
                "Text::new",
                "the span finds every text spawn; whether the same tuple also carries "
                "a font and a color decides, which the matched line does not show",
            ),
        }
    ),
    # Bevy's own subsystems: every chapter but those its anchor's
    # concepts give it a word for.
    domain={
        "architecture": "Bevy's plugins and the app they build",
        "ecs": "Bevy's entity-component-system",
        "scheduling": "Bevy's schedules and system ordering",
        "events": "Bevy's messages, events and observers",
        "state": "Bevy's resources and states",
        "assets": "Bevy's asset server",
        "view": "Bevy's UI and rendering",
    },
    evals=Evals(
        review=listed("BV-ECS-02", "BV-ARCH-01"),
        migrate=("remove_children", "DefaultErrorHandler"),
    ),
    structural=(component_shape, suffixes),
)
