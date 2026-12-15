# Code review, 14 December 2026

Reviewed at commit 7303601. Bugs marked with a test name are proven by `tests/test_known_bugs.py`, which runs the real game without a window. Those tests pass only once the bug is fixed.

| Measure | Result |
|---|---|
| Python files, lines | 314, about 31,200 |
| Lines never imported by the game | about 4,070 in 42 files |
| Random games that crashed within 250 turns | 54 of 152 |
| Test cases that fail because of a bug | 69 |

## Bugs that end the game (all fixed on branch fix-crashes)

After the fixes, 587 random games (145,119 turns) ran with no crash. The list describes the code as reviewed.

1. **No spell can be cast.** The commit "messed up spell system" moved `spell.py` into `old/` but left `from .effects import`, which now points nowhere. One-line fix at `old/spell.py:154`. `test_casting_any_spell`
2. **The level-up screen crashes when opened.** It asks for sprites 50, 51, -50 and -51, which do not exist. `test_level_up_screen_opens`
3. **The spell and quickcast screens crash** when they list a spell with no icon. 19 spells have none, including Blink, which the debug player starts with. `test_every_spell_has_an_icon`
4. **Being killed by a monster crashes** instead of showing the death screen. `character.py:81` credits the kill to the killer's statistics, and monsters have none. Debug mode hides this by making the player invincible. `test_player_killed_by_monster_reaches_death_screen`
5. **Ten monsters crash the game when they come into view**, because their sprites are not loaded (art for most is already under `assets/`): Goblin Shaman, Minotaur, Golem, Raptor, Tormentorb, Treant, Metallic Bear, Insect Nest, Leviathan, Chasm Crawler. Leviathan and Chasm Crawler cannot appear yet, since Ocean has one floor and they start deeper. Hobgoblin has no sprite either, but never spawns. `test_every_spawnable_monster_has_a_sprite`
6. **Dungeon floors 6, 9 and 10 and Forest floors 4 and 5 hold only ghost monsters.** They are never drawn, never act, and crash the game when walked into. `elite_group.py:664` stores the monster where its ID belongs. `test_every_monster_on_the_grid_is_a_tracked_monster`
7. **A kobold next to the player crashes the game.** Kobolds, Gargoyles, Shamans, Tormentorbs and Hobgoblins all spawn with no spells, because the spawn list is built before spells load. `test_spawned_monsters_know_their_spells`
8. **Stairs down on the last floor of every branch crash**, including the Hub. `test_stairs_on_the_last_floor_do_not_crash`
9. **Standing in fire or shallow water crashes**, and so does throwing a fire potion at the floor. `test_standing_on_terrain`, `test_fire_on_the_floor_has_a_sprite`
10. Smaller crashes, each with a test:
    - clicking the map while targeting
    - casting at an empty tile
    - Load with no save file
    - hitting with a fire-coated weapon
    - spider webs
    - drinking an ingredient
    - activating a scroll from the inventory
    - Teleport
    - Fear and Charm
    - stone potions, and magma potions when healthy
    - Tab-attack with no path to the monster
    - anything dying to a burn nobody caused

## Features that silently do nothing (fixed on branch fix-silent-features)

The list describes the code as reviewed. Two parts remain: every scroll class is commented out, so there are no scrolls to spawn, and creatures the player summons stand by without fighting, because there is no ally AI. After the fixes, 314 random games (78,071 turns) ran with no crash.

- Armor, rings and daggers give no bonus when worn. Taking one off adds its stats, so repeating that raises stats without limit. `test_equip_unequip_cycle_leaves_stats_unchanged`
- Health and Might potions do nothing. Potions and scrolls never spawn, because the spawner still looks for "Potiorb" and "Scrorb".
- Crafted potions do nothing: their effects are never registered. 15 of the 20 tags have no effect written at all.
- Quests cannot be completed.
- Monster strength, dexterity, endurance and intelligence are ignored in combat.
- Kobold spears, Hobgoblin blink, Gargoyle gaze and Tormentorb torment never trigger. One missing `return` at `mapping.py:283`.
- Insect Nests release no hornets. Summon spells summon nothing.
- Targeted spells cast from the spell screen do nothing.
- Hobgoblins never spawn.

## Wrong results (fixed on branch fix-wrong-results)

The list describes the code as reviewed. After the fixes, 328 random games (81,192 turns) ran with no crash.

- Raising a stat can lower max health.
- A new game after dying keeps the dead player and their items.
- Quickcast ignores mana and cooldown, and casts the wrong spell once the bar is rearranged.
- Picking up a stack adds one.
- Resting does not clear status effects. Two effects ending together leaves one behind. Renewing Burn also renews Root.
- Monsters drop about half their loot. Two items on one tile lose track of each other.
- A thrown equipped weapon stays equipped. Swap leaves the monster on its old tile.
- Caps Lock or Num Lock disables the keyboard.
- Crafting cannot select items 3 or 13, because C and M are also commands.
- Saves forget the time, day or night, and the tide.
- Pathfinding often picks a longer route than needed.
- Gateways block vision, gold shows as "None", and the repo ships in debug mode.
- Floors 5 and up never get the packs of easier monsters they were meant to, because of a misplaced bracket in `prev_monster_dist`.
- Banishing or teleporting a monster leaves it on its old tile, as Swap does. The Minotaur never shrugs off a stun.

## Found by reading, not tested

- `loops.py:380`: a dead monster carrying an equipped item calls `character.unequip`, which does not exist. Fixed on fix-crashes, with a test.
- `mapping_utility.py:60`: a live `pdb.set_trace()`. Removed on fix-crashes.
- `interactables.py:25`: Campfire calls `loop.get_daytime`, which does not exist. Campfires are not placed yet.

## Streamlining that keeps every feature

In order. Each stage is its own pull request and leaves the tests passing.

1. **Fix the bugs above.** Most are one to three lines. Cleaning up first would mean restructuring code nobody can check.
2. **Delete dead code**, about 4,000 lines: the unused second spell system, `src/world/`, and duplicate constants. Keep `src/core/events.py` for stage 6.
3. **Move `old/` into `spell_system/`.** It is the live system, and its name has already caused bug 1.
4. **Turn repeated classes into data tables.** Ingredients, potions, scrolls, armor and most monsters are near-copies that differ in numbers and text. Move the commented-out items (about 1,000 lines) into the same tables as disabled entries, so no idea is lost. Keep classes only for things with behavior of their own.
5. **Merge repeated logic:** one stackable-item base, one damage-over-time effect for Burn, Poison and Bleed, one "spend pending energy" function (three copies in `loops.py`), one find-nearest function.
6. **Split `loops.py`** into turn processing, world clock (time, tide), floor travel and messages, with `Loops` holding them.
7. **Trim files and docs.** Only 246 of 3,339 asset files are referenced by name. `environment.zip` and the `.DS_Store` files should leave the repo. Four overlapping guides (about 3,100 lines) describe an older layout: reduce them to one.

## Architecture for building long term

**Content that checks itself.** Most of the serious bugs share one cause: something was added in one place and missed in another, such as a monster with no sprite, a tag with no effect, or a rarity the spawner does not know. Put each monster, item and spell in one table entry holding its name, stats, sprite, floors and rarity, and check every entry at startup. A missing sprite then stops the game at launch with a clear message, not on floor 8.

**Events for Stars, quests and statistics.** Every Star rewards behavior: killing, moving, resting, staying hurt. Written directly, each one would need edits across combat, movement and items. With the existing `EventBus`, the game announces "monster killed" or "player moved" and each Star is one file that listens. Quests, the larger statistics screen and alert levels can use the same events.

**Status and tile effects as one system.** Terrain, weapon coatings, potions and spells each build status effects differently, which caused four of the crashes. One function that applies an effect by name and strength would serve all four, and the new tile effects in the journal.

**Two kinds of save.** Ideas such as keeping items in the Hub and closing rifts for good need data that outlives a run. Keep that in a small readable JSON file, apart from the saved game, so that changing code does not erase it.

**Checks on every push.** Three people push to this repo. Running the tests automatically on GitHub would have caught the spell break the day it happened.
