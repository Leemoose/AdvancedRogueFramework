"""
One test per confirmed bug. Each asserts the CORRECT behaviour.

Every test marked @bug fails today for the reason given. The marks are strict:
when you fix a bug its test shows up as XPASS(strict) and fails the run, which is
the reminder to delete the @bug line and keep the test as a regression test.
"""
import random

import pytest

from src.core.enums import LoopType


def bug(reason, raises=AssertionError):
    return pytest.mark.xfail(strict=True, reason=reason, raises=raises)


# =============================================================================
# CRASHES
# =============================================================================

@bug('old/spell.py:154 relative import points at old.effects, which does not exist', ModuleNotFoundError)
def test_casting_any_spell(game, monkeypatch):
    """old/spell.py imports `.effects`, which did not move to old/ with it."""
    import sys
    from monsters import Goblin
    from spell_system import give_spell
    monkeypatch.delitem(sys.modules, "old.effects")
    game.arena()
    goblin = game.spawn(Goblin())
    give_spell(game.player, "burning_attack", cost=0)
    game.player.mage.cast_spell(0, goblin, game.loop)


@bug('11 spawnable monsters have no TileDict entry; seeing one crashes the game')
def test_every_spawnable_monster_has_a_sprite(engine):
    """Drawing a monster whose render_tag is not in TileDict raises KeyError."""
    from dungeon_generation.spawning.monster_initializations import MonsterSpawns
    missing = [s.monster.name for s in MonsterSpawns
               if s.monster.render_tag not in engine.real_sprites]
    assert missing == []


@bug('level-up buttons use sprite IDs 50, 51, -50 and -51, which do not exist', KeyError)
def test_level_up_screen_opens(game, engine, monkeypatch):
    monkeypatch.setattr(engine.tiles, "tiles", dict(engine.tiles.tiles))
    game.player.stat_points = 1
    game.press("l")


@bug('19 spell icons have no TileDict entry; the spell and quickcast screens crash')
def test_every_spell_has_an_icon(engine):
    from spell_system import get_registry
    missing = [s.id for s in get_registry().get_all_spells() if s.icon not in engine.real_sprites]
    assert missing == []


@bug('Fire terrain has render_tag -1; throwing a fire potion at the floor crashes the game')
def test_fire_on_the_floor_has_a_sprite(engine):
    from dungeon_generation.terrain.fire import Fire
    assert Fire(duration=10).render_tag in engine.real_sprites


@bug('the spawn table is built on import, before roguewriting.py loads the spells')
def test_spawned_monsters_know_their_spells(engine):
    """A kobold next to the player then indexes an empty spell list and crashes."""
    from dungeon_generation.spawning.monster_initializations import MonsterSpawns
    spell_less = [s.monster.name for s in MonsterSpawns
                  if type(s.monster)().mage.known_spells
                  and not s.GetLeveledCopy(0).mage.known_spells]
    assert spell_less == []


@bug('elite_group.py:664 puts the monster object in a grid that holds IDs')
def test_every_monster_on_the_grid_is_a_tracked_monster(game):
    """Untracked monsters never act, are not drawn, and crash the game when bumped."""
    from dungeon_generation.maps.maps import Maps
    ghosts = []
    for branch, floors in game.loop.memory.generators.items():
        for depth, floor in floors.items():
            mm = floor.monster_map
            ghosts += [(branch, depth, x, y)
                       for x in range(floor.get_width()) for y in range(floor.get_height())
                       if mm.get_has_entity(x, y) and not isinstance(Maps.get_entity(mm, x, y), int)]
    assert ghosts == []


@bug('loops.change_floor does not check that the next floor exists', KeyError)
@pytest.mark.parametrize("branch", ["Dungeon", "Forest", "Ocean", "Hub", "Throne"])
def test_stairs_on_the_last_floor_do_not_crash(game, branch):
    memory = game.loop.memory
    last = max(memory.generators[branch])
    memory.set_memory(last, branch, game.player, game.keyboard)
    game.loop.generator = floor = memory.get_saved_floor(branch, last)
    tiles = floor.tile_map
    stairs = next((x, y) for x in range(tiles.get_width()) for y in range(tiles.get_height())
                  if tiles.get_entity(x, y).has_trait("stairs")
                  and tiles.get_entity(x, y).get_level_change() == 1)
    game.player.set_location(*stairs)
    game.press(">")
    assert game.loop.get_depth() == last


@bug('character.py:81 assumes the killer is a player', AttributeError)
def test_player_killed_by_monster_reaches_death_screen(game):
    from monsters import Goblin
    game.arena()
    goblin = game.spawn(Goblin())
    game.player.character.take_damage(goblin, 10_000)
    game.press(".")
    assert game.state == LoopType.death


@bug('character.py:81 assumes damage has a dealer', AttributeError)
def test_monster_dying_to_burn_with_no_owner(game):
    from monsters import Goblin
    from spell_system.status_effects import Burn
    game.arena()
    goblin = game.spawn(Goblin())
    goblin.character.status.add_status_effect(Burn(5, 1000, None))
    goblin.character.tick_all_status_effects(game.loop)
    assert not goblin.character.is_alive()


@bug('terrain.py:19 calls has_trait on an effect class, not an instance', TypeError)
@pytest.mark.parametrize("name", ["Fire", "ShallowWaterTerrain"])
def test_standing_on_terrain(game, name):
    from dungeon_generation.terrain.fire import Fire
    from dungeon_generation.terrain.water import ShallowWaterTerrain
    terrain = {"Fire": Fire, "ShallowWaterTerrain": ShallowWaterTerrain}[name]
    x, y = game.arena()
    game.floor.tile_map.get_entity(x, y).add_terrain(terrain())
    game.press(".")
    assert game.player.character.get_status_effects()


@bug('web.py:5 passes effect= where Terrain takes effects=', TypeError)
def test_spider_can_spin_web(game):
    from monster_implementation import SpinWebBehavior
    from monsters import Spider
    game.arena()
    spider = game.spawn(Spider())
    SpinWebBehavior().execute(spider.brain, game.loop)
    assert game.floor.tile_map.get_entity(spider.x, spider.y).has_terrain()


def test_spider_bite_applies_poison(game):
    from monsters import Spider
    game.arena()
    attributes = game.player.character.attributes
    attributes.health = attributes.max_health = 10_000
    spider = game.spawn(Spider())
    for _ in range(50):
        spider.fighter.do_attack(game.player, game.loop)
    assert game.player.character.status.has_effect("Poison")


@bug('fighter.py:80 builds Burn without duration or damage', TypeError)
def test_fire_coated_weapon_burns_target(game):
    from item_implementation import Sword
    from item_implementation.consumables.potions.fire_potion import FirePotion
    from monsters import Golem
    game.arena()
    sword = game.give(Sword())
    game.player.do_equip(sword)
    FirePotion().apply_to_equipment(sword, game.loop)
    golem = game.spawn(Golem())
    golem.character.attributes.armor = 0
    for _ in range(50):
        game.player.fighter.do_attack(golem, game.loop)
    assert golem.character.status.has_effect("Burn")


@bug('GetTagAtActivate was never written', AttributeError)
def test_quaffing_an_ingredient(game):
    from item_implementation import FireLily
    lily = game.give(FireLily())
    game.player.character.quaff(lily, None, game.floor.item_map)


@bug('character.py:125 does not pass loop to item.activate', TypeError)
def test_activating_a_book_does_not_crash(game):
    from item_implementation.consumables.scrolls.scroll import Scroll
    scroll = game.give(Scroll(6100, "Test Scroll"))
    game.player.character.activate(scroll, game.loop)


@bug('spell effects assume the target has a character', AttributeError)
def test_casting_enemy_spell_at_empty_tile(make_game):
    game = make_game(debug=True)
    x, y = game.arena()
    game.press("1")
    assert game.state == LoopType.targeting
    game.loop.targets.set_target((x + 1, y))
    game.press("return")
    assert game.state == LoopType.action


@bug('keyboard.py:133 indexes target_current, which is now an object', TypeError)
def test_clicking_the_map_while_targeting(make_game):
    game = make_game(debug=True)
    x, y = game.arena()
    game.press("1")
    game.keyboard.targetting_mouse_to_keyboard(game.loop, x + 1, y)
    assert game.loop.targets.get_target_coordinates() == (x + 1, y)


@bug('memory.py opens data.dill without checking it exists', FileNotFoundError)
def test_load_with_no_save_file(game, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game.loop.load_game()


@bug('custom_handlers.py:30 calls get_random_position; it is get_random_location', AttributeError)
def test_teleport_spell(game):
    from spell_system import give_spell
    game.arena()
    give_spell(game.player, "teleport", cost=0)
    before = game.player.get_location()
    game.player.mage.known_spells[0].activate(game.player, game.loop)
    assert game.player.get_location() != before


@bug('tag_effect_definitions.py:110 tests the method instead of calling it', IndexError)
def test_drinking_magma_when_healthy(game):
    from potion_system.tag_effect_definitions import magma_drink
    magma_drink(game.player, None)


@bug('Armored is not exported from spell_system.status_effects', NameError)
def test_stone_potion_effect(game):
    from potion_system.tag_effect_definitions import stone_drink
    before = game.player.get_attribute("armor")
    stone_drink(game.player, None)
    assert game.player.get_attribute("armor") > before


@bug('Fear and Charm call MonsterAI/Monster methods that do not exist', AttributeError)
@pytest.mark.parametrize("status", ["fear", "charm"])
def test_mind_status_effects(game, status):
    from monsters import Goblin
    from spell_system.status_effects import StatusEffectFactory
    game.arena()
    goblin = game.spawn(Goblin())
    goblin.character.status.add_status_effect(
        StatusEffectFactory.create(status, duration=3, inflictor=game.player))


@bug('player.py:346 pops from an empty path', IndexError)
def test_smart_attack_with_unreachable_monster(game):
    from dungeon_generation.tiles import Wall
    from monsters import Goblin
    x, y = game.arena(radius=2)
    game.spawn(Goblin(), dx=2)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (dx, dy) != (0, 0):
                wall = Wall(x + dx, y + dy)
                wall.blocks_vision = False
                game.floor.tile_map.place_tile(wall)
    game.player.smart_attack(game.loop)


@bug('behaviors.py:418 checks for None but get_weapon returns Unarmed')
def test_kobold_second_fire_cast_does_not_drop_its_fists(game):
    from monster_implementation import BurningHandsBehavior
    from monsters import Kobold
    game.arena()
    kobold = game.spawn(Kobold())
    behavior = BurningHandsBehavior()
    behavior.execute(kobold.brain, game.loop)
    behavior.execute(kobold.brain, game.loop)
    assert "Unarmed" not in [i.name for i in game.floor.item_map.get_all_entities()]


# =============================================================================
# CORE SYSTEMS THAT SILENTLY DO NOTHING
# =============================================================================

@bug('Potion.activate never calls activate_once')
def test_health_potion_heals(game):
    from item_implementation import HealthPotion
    potion = game.give(HealthPotion())
    game.player.character.attributes.health = 5
    game.player.character.quaff(potion, None, game.floor.item_map)
    assert game.player.get_attribute("health") > 5


@bug('Potion.activate never calls activate_once')
def test_might_potion_gives_strength(game):
    from item_implementation import MightPotion
    potion = game.give(MightPotion())
    before = game.player.get_attribute("strength")
    game.player.character.quaff(potion, None, game.floor.item_map)
    assert game.player.get_attribute("strength") > before


@bug('register_all_tag_effects is never called at startup')
def test_crafted_potion_has_an_effect_when_thrown(game):
    from item_implementation.consumables.potions import Potion
    from monsters import Goblin
    from potion_system import PotionTag
    game.arena()
    goblin = game.spawn(Goblin())
    potion = Potion(6010, "Potion of Fire")
    potion.tags = [PotionTag.Fire]
    potion.throw(goblin.x, goblin.y, game.loop)
    assert goblin.character.get_status_effects()


@bug('15 of 20 potion tags have no effect written')
def test_every_craftable_tag_has_an_effect(engine):
    from potion_system import PotionTag
    from potion_system.tag_effect_definitions import register_all_tag_effects
    from potion_system.tag_effects import TagEffectRegistry, UsageContext
    saved = dict(TagEffectRegistry._registry)
    try:
        register_all_tag_effects()
        missing = [t.name for t in PotionTag if t is not PotionTag.Nothing
                   and not TagEffectRegistry.has_effects([t], UsageContext.DRINK)]
    finally:
        TagEffectRegistry._registry.clear()
        TagEffectRegistry._registry.update(saved)
    assert missing == []


@bug('body_slot.py: item.activate is commented out in equip')
def test_wearing_armor_raises_armor(game):
    from item_implementation import LeatherArmor
    armor = game.give(LeatherArmor())
    before = game.player.get_attribute("armor")
    game.player.do_equip(armor)
    assert game.player.get_attribute("armor") > before


@bug('equipment.py: remove_stats adds the stats again')
def test_equip_unequip_cycle_leaves_stats_unchanged(game):
    from item_implementation import LeatherArmor
    armor = game.give(LeatherArmor())
    stats = ("strength", "endurance", "armor", "max_health")
    before = {s: game.player.get_attribute(s) for s in stats}
    for _ in range(5):
        game.player.do_equip(armor)
        game.player.do_unequip(armor)
    assert {s: game.player.get_attribute(s) for s in stats} == before


@bug('equip never activates, and Dagger passes a total where a change is expected')
def test_dagger_attacks_faster(game):
    from item_implementation import Dagger
    dagger = game.give(Dagger())
    before = game.player.get_action_cost("attack")
    game.player.do_equip(dagger)
    assert game.player.get_action_cost("attack") < before


@bug('mapping.py:283 is missing return')
def test_monsters_can_see_the_player(game):
    """DungeonGenerator.get_visible has no return; it gates four monsters' AI."""
    x, y = game.arena()
    assert game.floor.get_visible(x, y) is True


@bug('blocked by get_visible returning None')
@pytest.mark.parametrize("monster,behavior", [
    ("Kobold", "RangedCombatBehavior"),
    ("Hobgoblin", "BlinkStrikeBehavior"),
    ("Gargoyle", "PetrifyGazeBehavior"),
    ("Tormentorb", "TormentBehavior"),
])
def test_special_monster_attacks_can_trigger(game, monster, behavior):
    import monster_implementation
    import monsters
    game.arena(radius=2)
    m = game.spawn(getattr(monsters, monster)(), dx=2)
    b = getattr(monster_implementation, behavior)()
    assert max(b.rank(m.brain, game.loop) for _ in range(100)) > 0


@bug('monsters set self.strength; combat reads character.attributes')
def test_monster_stats_reach_combat(game):
    """Subclasses set self.strength on the Monster; combat reads character.attributes."""
    import monsters
    ignored = []
    for name in ("Treant", "Minotaur", "Golem", "Leviathan", "Hobgoblin", "Raptor"):
        m = getattr(monsters, name)()
        if getattr(m, "strength", 0) and not m.get_attribute("strength"):
            ignored.append(name)
    assert ignored == []


@bug('generator.summoner is filled but never read')
def test_insect_nest_releases_hornets(game):
    from monsters import InsectNest
    game.arena()
    nest = game.spawn(InsectNest())
    game.player.attack(nest, game.loop)
    game.press(".")
    names = [m.name for m in game.floor.monster_map.get_all_entities()]
    assert "Hornet" in names


@bug('summon_creature is a stub')
def test_summon_spell_creates_a_monster(game):
    from spell_system import give_spell
    x, y = game.arena()
    give_spell(game.player, "summon_goblin", cost=0)
    game.player.mage.known_spells[0].activate((x + 1, y), game.loop)
    assert game.floor.monster_map.get_num_entities() == 1


@bug('spell screen uses store_skill; confirm only runs queued_action')
def test_spell_screen_can_cast_targeted_spell(make_game):
    from monsters import Golem
    game = make_game(debug=True)
    game.arena()
    golem = game.spawn(Golem())
    hp = golem.character.get_health()
    game.press("p", "a", "c")
    assert game.state == LoopType.targeting
    game.press("return")
    assert golem.character.get_health() < hp


@bug('quest.py: level > len(descriptions) can never be reached')
def test_quest_can_be_completed(game):
    from interactable_implementation.npc import ForestHermit
    hermit = ForestHermit()
    hermit.give_quest(game.loop)
    game.loop.generator = game.loop.memory.get_saved_floor("Dungeon", 3)
    hermit.quest.check_for_progress(game.loop)
    hermit.start_dialogue(game.loop)
    assert hermit.has_trait("quest_completed")


@bug('item_spawner filters on the old names Potiorb and Scrorb')
def test_potions_spawn_in_the_dungeon(engine):
    from dungeon_generation.spawning.item_spawner import item_spawner
    random.seed(0)
    found = {i.name for _ in range(50) for d in range(1, 11)
             for i in item_spawner.spawnItems(d, "Dungeon")}
    assert "Health Potion" in found


@bug('Hobgoblin rarity Uncommon is not a list the spawner builds')
def test_every_configured_monster_can_spawn(engine):
    from dungeon_generation.spawning.monster_spawner import monster_spawner as ms
    reachable = ms.commonMonsters + ms.rareMonsters + ms.bossMonsters
    assert [m.monster.name for m in ms.MonsterSpawns if m not in reachable] == []


@bug('branch_params.py:98 precedence: depth - (2 // 3)')
def test_tier_zero_encounters_use_earlier_floors(engine):
    from dungeon_generation.spawning.branch_params import branch_params
    params = branch_params["Dungeon"]
    assert all(params.prev_monster_dist(d) < d for d in range(2, 11))


# =============================================================================
# WRONG RESULTS
# =============================================================================

@bug('calculate_attributes overwrites max_health with a lower formula')
def test_levelling_up_never_lowers_max_health(game):
    player = game.player
    player.gain_experience(20)
    before = player.get_attribute("max_health")
    player.stat_decisions = [1, 0, 0, 0]
    player.apply_level_up()
    assert player.get_attribute("max_health") >= before


@bug('clear_data never replaces the player')
def test_new_game_after_death_starts_fresh(game):
    from item_implementation import Sword
    game.give(Sword())
    game.player.character.attributes.health = -5
    game.loop.change_loop(LoopType.death)
    game.press("esc")
    assert game.player.character.is_alive()
    assert game.player.get_inventory() == []


@bug('gameplay_states.py:92 queues activate, not try_to_activate')
def test_quickcast_respects_mana_and_cooldown(make_game):
    from monsters import Golem
    game = make_game(debug=True)
    game.arena()
    golem = game.spawn(Golem())
    golem.character.attributes.health = golem.character.attributes.max_health = 10_000
    for _ in range(5):
        game.press("1", "return")
    assert game.player.character.attributes.mana >= 0


@bug('gameplay_states.py:92 indexes known_spells, not quick_cast_spells')
def test_quickcast_slot_casts_the_spell_shown_in_it(make_game):
    game = make_game(debug=True)
    game.arena()
    mage = game.player.mage
    mage.set_quick_cast(mage.known_spells[1], 0)
    game.press("1")
    queued = game.loop.targets.queued_action
    assert queued.__self__ is mage.quick_cast_spells[0]


@bug('inventory.py:104 adds 1, not item.stacks')
def test_picking_up_a_stack_adds_the_whole_stack(game):
    from item_implementation import HealthPotion
    game.give(HealthPotion())
    bundle = HealthPotion()
    bundle.stacks = 5
    game.give(bundle)
    assert game.player.get_inventory()[0].stacks == 6


@bug('remove_status_effect ignores effects that are still active')
def test_resting_clears_status_effects(game):
    from spell_system.status_effects import Slow
    game.arena()
    status = game.player.character.status
    status.add_status_effect(Slow(None, duration=5))
    game.player.character.attributes.health = 1
    game.player.character.rest(game.loop, LoopType.action)
    assert status.get_status_effects() == []


@bug('status.py removes from the list it is looping over')
def test_effects_expiring_together_are_all_removed(game):
    from spell_system.status_effects import Haste, Might
    status = game.player.character.status
    status.add_status_effect(Might(1, 5))
    status.add_status_effect(Haste(1, 5))
    status.tick_all_status_effects()
    assert status.get_status_effects() == []


@bug('Burn and Root share id_tag 801')
def test_refreshing_burn_does_not_extend_root(game):
    from spell_system.status_effects import Burn, Root
    status = game.player.character.status
    root = Root(None, duration=2)
    status.add_status_effect(root)
    status.add_status_effect(Burn(3, 1, None))
    status.add_status_effect(Burn(20, 1, None))
    assert root.get_duration() == 2


@bug('loops.py removes from the inventory it is looping over')
def test_monster_drops_its_whole_inventory(game):
    from item_implementation import Axe, Dagger, Sword
    from monsters import Goblin
    game.arena()
    goblin = game.spawn(Goblin())
    goblin.inventory.gold = 0
    for item in (Sword(), Dagger(), Axe()):
        goblin.inventory.get_item(item)
    expected = len(goblin.get_inventory())
    goblin.character.attributes.health = 0
    game.loop.clean_up()
    assert game.floor.item_map.get_num_entities() == expected


@bug('the item grid holds one id per tile')
def test_two_items_on_one_tile_both_stay_on_the_grid(game):
    from item_implementation import Dagger, Sword
    x, y = game.arena()
    sword, dagger = Sword(), Dagger()
    game.floor.place_item_at_location(sword, x, y)
    game.floor.place_item_at_location(dagger, x, y)
    game.floor.item_map.remove_thing(dagger)
    assert game.floor.item_map.get_has_entity(x, y)


@bug('do_throw never unequips')
def test_throwing_an_equipped_weapon_unequips_it(game):
    from item_implementation import Sword
    game.arena()
    sword = game.give(Sword())
    game.player.do_equip(sword)
    game.player.inventory.hotkey_item = sword
    game.player.do_throw(None, game.loop)
    assert game.player.body.get_weapon() is not sword


def test_autoexplore_stops_when_only_ungrabbable_loot_remains(game):
    from item_implementation import Sword
    from item_implementation.consumables.potions import Potion
    x, y = game.arena()
    for tx in range(game.floor.get_width()):
        for ty in range(game.floor.get_height()):
            game.floor.tile_map.get_entity(tx, ty).set_seen(True)
    for _ in range(game.player.inventory.inventory_limit):
        game.give(Sword())
    game.floor.place_item_at_location(Potion(6010, "Lonely Potion"), x + 1, y)
    game.press("o")
    for _ in range(60):
        game.loop.action_loop(game.keyboard, game.display)
        game.draw()
    assert game.state == LoopType.action


@bug('swap_positions does not update monster_map')
def test_swap_spell_keeps_monster_on_the_grid(game):
    from monsters import Golem
    from spell_system import give_spell
    x, y = game.arena()
    golem = game.spawn(Golem())
    give_spell(game.player, "swap", cost=0)
    game.player.mage.known_spells[0].activate(golem, game.loop)
    assert game.floor.monster_map.get_entity(golem.x, golem.y) is golem


@bug('loops.py:231 requires event.mod to be exactly zero')
def test_keys_work_with_caps_lock_on(game):
    import pygame
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_i, mod=pygame.KMOD_CAPS)
    game.loop._handle_keydown(event, game.keyboard)
    assert game.keyboard.get_has_queue()


@bug('c is Cancel and m is Mix, so items 3 and 13 cannot be picked')
def test_crafting_can_select_the_third_ingredient(game):
    from item_implementation import FireLily, HealthPotion, RockVine
    for item in (FireLily(), RockVine(), HealthPotion()):
        game.give(item)
    game.loop.change_loop(LoopType.crafting)
    game.press("c")
    assert len(game.loop.crafting_list) == 1


@bug('tiles.py:127 does not pass blocks_vision to Tile')
def test_gateway_does_not_block_vision(engine):
    from dungeon_generation.tiles import Gateway
    assert Gateway(1, 1).is_blocking_vision() is False


@bug('memory.py does not save time, day/night or tide')
def test_save_keeps_time_of_day(game, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game.loop.total_time, game.loop.daytime = 73, False
    game.loop.memory.update_memory(game.loop.get_depth(), game.loop.get_branch())
    game.loop.total_time, game.loop.daytime = 0, True
    game.loop.load_game()
    assert (game.loop.total_time, game.loop.daytime) == (73, False)


@bug('pathfinding.py:112 square root covers only the y term')
def test_astar_returns_a_shortest_path():
    from types import SimpleNamespace
    from navigation_utility.pathfinding import astar
    rows = ["..........",
            ".########.",
            ".#......#.",
            ".#.####.#.",
            "......#...",
            ".####.###.",
            ".........."]
    maze = [[SimpleNamespace(passable=c == ".") for c in row] for row in rows]

    def bfs(start, goal):
        seen, frontier, steps = {start}, [start], 0
        while frontier:
            if goal in frontier:
                return steps
            steps += 1
            nxt = []
            for cx, cy in frontier:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        p = (cx + dx, cy + dy)
                        if (0 <= p[0] < len(maze) and 0 <= p[1] < len(maze[0])
                                and p not in seen and maze[p[0]][p[1]].passable):
                            seen.add(p)
                            nxt.append(p)
            frontier = nxt

    cells = [(x, y) for x in range(len(maze)) for y in range(len(maze[0])) if maze[x][y].passable]
    longer = [(a, b) for a in cells for b in cells
              if len(astar(maze, a, b, None, None)) - 1 > bfs(a, b)]
    assert longer == []


@bug('player_config.py ships with the player invincible')
def test_shipping_config_is_not_debug():
    from src.core.player_config import PlayerConfig
    assert PlayerConfig.DEBUG_MODE is False


@bug('get_attribute has no gold entry, so it prints None')
def test_player_gold_shows_on_character_sheet(game):
    game.player.inventory.change_gold_amount(12)
    assert any("Gold: 12" in line for line in game.player.get_render_text())
