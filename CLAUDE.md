# RogueGame

Python roguelike on pygame, pygame_gui and dill. No package layout: everything imports from the repo root.

## Commands

```bash
pip install -r requirements.txt pytest
python roguewriting.py            # play
ROGUE_DEBUG=1 python roguewriting.py   # play invincible, with starting spells and potions
python -m pytest tests            # about 15 seconds, no window needed
python tests/soak.py 60           # random games for 60 seconds, lists every distinct crash
```

Run the tests and a 60 second soak before pushing anything that touches the game.

## How the tests work

`tests/conftest.py` runs the real `roguewriting.py` startup with no window, then drives the real `Loops`. Nothing is mocked. `game.press("o")` runs a frame, `game.arena()` clears a room, `game.spawn(Goblin())` puts a monster beside the player.

`tests/test_known_bugs.py` has one test per bug found. All are fixed today. Mark a test for a bug you are not fixing yet with `@bug("where it is")`, so it fails on purpose. When you fix one, the run fails with XPASS(strict): delete its `@bug` line and the test becomes a regression test. New bug: write the failing test first.

## Where things live

| Area | Start here |
|---|---|
| Startup | `roguewriting.py` |
| Game loop, turns, floors, time, tide, save | `loops.py`, `loop_workflow/memory.py` |
| Screens and key handling | `loop_workflow/states/`, drawing in `display_generation/` |
| Player | `player.py` |
| Health, energy, status effects, stats | `character_implementation/` |
| Statistics of one champion | `character_implementation/statistics.py` |
| Record of every dead champion | `src/core/champions.py`, saved as `champions.json` |
| Damage formula | `character_implementation/fighter.py` `do_attack` |
| Monster classes, monster AI | `monsters/`, `monster_implementation/behaviors.py` |
| Which monsters and items appear where | `dungeon_generation/spawning/*_initializations.py` |
| Floor layouts per branch | `dungeon_generation/configuration_data/dungeon_data.py` |
| Items | `item_implementation/` |
| Potion crafting tags | `potion_system/` |
| Sprite IDs | `static_configs.py` |
| Sprite names | `src/core/asset_registry.py` |

## Live code and dead code

- `old/` is the LIVE spell system despite its name: `old/spell.py`, with effects in `spell_system/effects/effect_factory.py` and definitions in `spell_system/spells/`.
- Dead: `spell_system/base_spell.py`, `context.py`, `class_spell_registry.py`, `targeting/`, `class_spells/`, and `effects/{base,damage,heal,mana,teleport,terrain,apply_status}.py`. Do not add to them.
- Dead: `src/world/`, `src/core/paths.py`. `src/core/events.py` is a working event bus that nothing uses yet.
- `DEVELOPER_GUIDE.md`, `architecture.md`, `README.md` and `.claude/skills/codebase-navigation.md` describe an older layout, the spell sections especially. Trust the code over them.

## Traps

- `ROGUE_DEBUG=1` makes the player invincible, which hides real bugs. Check fights without it.
- Adding content takes several separate registrations, and a missed one is silent or crashes later: class, sprite ID in `static_configs.py`, spawn list, package `__init__`, and for potions the tag effects.
- Set monster strength and the like with `self.set_stats(strength=3, ...)`. Setting `self.strength` does nothing. Health is the number passed to `__init__`.
- Numbers in a monster's `effects_overrides` are exact. Intelligence only scales a spell's default numbers.
- Every potion tag needs a row in `TAG_EFFECTS` (`potion_system/tag_effect_definitions.py`) with drink, throw and apply effects. A test checks all of them.
- An action the player cannot take while stunned must still spend energy, or no time passes and the stun never ends.
- To move a creature other than by a normal step, use `generator.relocate` or `generator.swap_places`. `set_location` alone leaves a monster on its old tile.
- Anything that belongs to one run goes in `Loops._reset_run`, or it leaks into the next game. Anything on `Loops` that must survive a save goes in `Loops.CLOCK` or `Memory`.
- Anything that outlives a run (upgrades, the room) goes in `champions.json` as its own key, never in `data.dill`. Death deletes `data.dill`.
- Damage that is not a plain hit passes `cause="poison"` or similar to `take_damage`, so the record can say how a champion died.
- A new statistic is one line in `StatTracker.__init__`. Older saves load it as zero, and the record picks it up by itself.
- `TrackingMap` grids hold integer IDs. Use `place_thing` and `remove_thing`, never `place_entity(x, y, the_object)`.
- Do not remove from a list while looping over it. `get_inventory()` and `get_status_effects()` return the live list.
- `change_action_cost(action, n)` adds n. It does not set.
- Saves pickle the whole object graph, so renaming or moving a class breaks existing saves.
- Spawn tables build monsters at import time, before startup code has run. The spell registry loads itself on first use for this reason.
- Terrain and weapons store status effect classes. Build them with `StatusEffectFactory.create_from_class`, since constructors take different arguments. A new effect needs an entry in the factory.

## Plans

`Notes/code_review_2026-12-14.md` has the ranked bugs, all now fixed, and the staged cleanup plan. Keep every gameplay feature when simplifying.
