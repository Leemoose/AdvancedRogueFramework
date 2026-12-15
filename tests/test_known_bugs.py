"""
One test per confirmed bug. Each asserts the CORRECT behaviour.

Tests without a mark are fixed bugs, kept as regression tests. Every test marked
@bug still fails today, for the reason given. The marks are strict:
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

def test_casting_any_spell(game):
    from monsters import Goblin
    from spell_system import give_spell
    game.arena()
    goblin = game.spawn(Goblin())
    give_spell(game.player, "burning_attack", cost=0)
    before = goblin.character.get_health()
    game.player.mage.cast_spell(0, goblin, game.loop)
    assert goblin.character.get_health() < before


def test_every_spawnable_monster_has_a_sprite(engine):
    from dungeon_generation.spawning.monster_initializations import MonsterSpawns
    missing = [s.monster.name for s in MonsterSpawns
               if s.monster.render_tag not in engine.tiles.tiles]
    assert missing == []


def test_level_up_screen_opens(game):
    game.player.stat_points = 1
    game.press("l")
    assert game.state == LoopType.level_up


def test_every_spell_has_an_icon(engine):
    from spell_system import get_registry
    missing = [s.id for s in get_registry().get_all_spells() if s.icon not in engine.tiles.tiles]
    assert missing == []


def test_fire_on_the_floor_has_a_sprite(engine):
    from dungeon_generation.terrain.fire import Fire
    assert Fire(duration=10).render_tag in engine.tiles.tiles


def test_spawned_monsters_know_their_spells(engine):
    """A kobold next to the player then indexes an empty spell list and crashes."""
    from dungeon_generation.spawning.monster_initializations import MonsterSpawns
    spell_less = [s.monster.name for s in MonsterSpawns
                  if type(s.monster)().mage.known_spells
                  and not s.GetLeveledCopy(0).mage.known_spells]
    assert spell_less == []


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


def test_player_killed_by_monster_reaches_death_screen(game):
    from monsters import Goblin
    game.arena()
    goblin = game.spawn(Goblin())
    game.player.character.take_damage(goblin, 10_000)
    game.press(".")
    assert game.state == LoopType.death


def test_monster_dying_to_burn_with_no_owner(game):
    from monsters import Goblin
    from spell_system.status_effects import Burn
    game.arena()
    goblin = game.spawn(Goblin())
    goblin.character.status.add_status_effect(Burn(5, 1000, None))
    goblin.character.tick_all_status_effects(game.loop)
    assert not goblin.character.is_alive()


@pytest.mark.parametrize("name", ["Fire", "ShallowWaterTerrain"])
def test_standing_on_terrain(game, name):
    from dungeon_generation.terrain.fire import Fire
    from dungeon_generation.terrain.water import ShallowWaterTerrain
    terrain = {"Fire": Fire, "ShallowWaterTerrain": ShallowWaterTerrain}[name]
    x, y = game.arena()
    game.floor.tile_map.get_entity(x, y).add_terrain(terrain())
    game.press(".")
    assert game.player.character.get_status_effects()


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


def test_quaffing_an_ingredient(game):
    from item_implementation import FireLily
    lily = game.give(FireLily())
    game.player.character.quaff(lily, None, game.floor.item_map)


def test_activating_a_book_does_not_crash(game):
    from item_implementation.consumables.scrolls.scroll import Scroll
    scroll = game.give(Scroll(6100, "Test Scroll"))
    game.player.character.activate(scroll, game.loop)


def test_activating_a_flower_petal_heals(game):
    from item_implementation.items import YellowFlowerPetal
    petal = game.give(YellowFlowerPetal())
    game.player.character.attributes.health = 5
    game.player.character.activate(petal, game.loop)
    assert game.player.character.get_health() > 5


def test_casting_enemy_spell_at_empty_tile(make_game):
    game = make_game(debug=True)
    x, y = game.arena()
    game.press("1")
    assert game.state == LoopType.targeting
    game.loop.targets.set_target((x + 1, y))
    game.press("return")
    assert game.state == LoopType.action


def test_clicking_the_map_while_targeting(make_game):
    game = make_game(debug=True)
    x, y = game.arena()
    game.press("1")
    game.keyboard.targetting_mouse_to_keyboard(game.loop, x + 1, y)
    assert game.loop.targets.get_target_coordinates() == (x + 1, y)


def test_load_with_no_save_file(game, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game.loop.load_game()


def test_teleport_spell(game):
    from spell_system import give_spell
    game.arena()
    give_spell(game.player, "teleport", cost=0)
    before = game.player.get_location()
    game.player.mage.known_spells[0].activate(game.player, game.loop)
    assert game.player.get_location() != before


def test_drinking_magma_when_healthy(game):
    from potion_system.tag_effect_definitions import magma_drink
    magma_drink(game.player, None)


def test_stone_potion_effect(game):
    from potion_system.tag_effect_definitions import stone_drink
    before = game.player.get_attribute("armor")
    stone_drink(game.player, None)
    assert game.player.get_attribute("armor") > before


def test_feared_monster_runs_then_recovers(game):
    from monsters import Goblin
    from spell_system.status_effects import Fear
    x, y = game.arena(radius=3)
    goblin = game.spawn(Goblin())
    calm = goblin.brain.behaviors
    goblin.character.status.add_status_effect(Fear(3, game.player))
    for _ in range(2):
        game.press(".")
    assert goblin.get_distance(x, y) > 1.5
    for _ in range(3):
        goblin.character.tick_all_status_effects(game.loop)
    assert goblin.brain.behaviors is calm


def test_charmed_monster_stops_attacking_then_recovers(game):
    from monsters import Goblin
    from spell_system.status_effects import Charm
    game.arena()
    goblin = game.spawn(Goblin())
    angry = goblin.brain
    goblin.character.status.add_status_effect(Charm(5, game.player))
    health = game.player.character.get_health()
    for _ in range(3):
        game.press(".")
    assert game.player.character.get_health() >= health
    for _ in range(5):
        goblin.character.tick_all_status_effects(game.loop)
    assert goblin.brain is angry


def test_dead_monster_drops_the_weapon_it_was_holding(game):
    from item_implementation import Sword
    from monsters import Goblin
    game.arena()
    goblin = game.spawn(Goblin())
    sword = Sword()
    goblin.inventory.get_item(sword)
    goblin.body.equip(sword, 99)
    goblin.character.attributes.health = 0
    game.loop.clean_up()
    assert sword in game.floor.item_map.get_all_entities()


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

def test_health_potion_heals(game):
    from item_implementation import HealthPotion
    potion = game.give(HealthPotion())
    game.player.character.attributes.health = 5
    game.player.character.quaff(potion, None, game.floor.item_map)
    assert game.player.get_attribute("health") > 5


def test_might_potion_gives_strength(game):
    from item_implementation import MightPotion
    potion = game.give(MightPotion())
    before = game.player.get_attribute("strength")
    game.player.character.quaff(potion, None, game.floor.item_map)
    assert game.player.get_attribute("strength") > before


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


def _creature_tile_and_gear(game):
    from dungeon_generation.terrain.fire import Fire
    from item_implementation import LeatherArmor, Ring, Sword
    from monsters import Golem
    x, y = game.arena(radius=3)
    golem = game.spawn(Golem())
    tile = game.floor.tile_map.get_entity(x, y - 1)
    return golem, tile, [Sword(), LeatherArmor(), Ring()]


def _all_tags():
    from potion_system import PotionTag
    return [tag for tag in PotionTag if tag is not PotionTag.Nothing]


@pytest.mark.parametrize("tag", _all_tags(), ids=str)
def test_every_potion_tag_works_every_way(game, tag):
    from potion_system.tag_effects import TagEffectRegistry, UsageContext
    golem, tile, gear = _creature_tile_and_gear(game)

    def use(context, target):
        assert TagEffectRegistry.has_effects([tag], context)
        before = len(game.loop.messages.get_messages())
        TagEffectRegistry.apply_effects([tag], context, target, game.loop)
        return len(game.loop.messages.get_messages()) > before

    assert use(UsageContext.DRINK, game.player)
    assert use(UsageContext.THROW, golem)
    use(UsageContext.THROW, tile)
    for item in gear:
        assert use(UsageContext.APPLY, item)
    game.press(".", ".")
    assert game.floor.monster_map.get_entity(golem.x, golem.y) is golem or not golem.character.is_alive()


def test_eating_healing_clover_raw_heals(game):
    from item_implementation import BlessedClover
    clover = game.give(BlessedClover())
    game.player.character.attributes.health = 5
    game.player.character.quaff(clover, None, game.floor.item_map, game.loop)
    assert game.player.get_attribute("health") > 5


def test_stone_potion_hardens_worn_armor_once(game):
    from item_implementation import LeatherArmor
    from potion_system import PotionTag
    from potion_system.tag_effects import TagEffectRegistry, UsageContext
    armor = game.give(LeatherArmor())
    bare = game.player.get_attribute("armor")
    game.player.do_equip(armor)
    worn = game.player.get_attribute("armor")
    for _ in range(3):
        TagEffectRegistry.apply_effects([PotionTag.Stone], UsageContext.APPLY, armor, game.loop)
    assert game.player.get_attribute("armor") == worn + 1
    game.player.do_unequip(armor)
    assert game.player.get_attribute("armor") == bare


def test_wearing_armor_raises_armor(game):
    from item_implementation import LeatherArmor
    armor = game.give(LeatherArmor())
    before = game.player.get_attribute("armor")
    game.player.do_equip(armor)
    assert game.player.get_attribute("armor") > before


def test_equip_unequip_cycle_leaves_stats_unchanged(game):
    from item_implementation import LeatherArmor
    armor = game.give(LeatherArmor())
    stats = ("strength", "endurance", "armor", "max_health")
    before = {s: game.player.get_attribute(s) for s in stats}
    for _ in range(5):
        game.player.do_equip(armor)
        game.player.do_unequip(armor)
    assert {s: game.player.get_attribute(s) for s in stats} == before


def test_second_helmet_replaces_the_first(game):
    from item_implementation import Helmet
    first, second = game.give(Helmet()), game.give(Helmet())
    game.player.do_equip(first)
    one = game.player.get_attribute("armor")
    game.player.do_equip(second)
    assert not first.equipped and second.equipped
    assert game.player.get_attribute("armor") == one


@pytest.mark.parametrize("name", ["Shield", "Gloves", "Pants", "Helmet"])
def test_every_armor_piece_gives_something(game, name):
    import item_implementation
    item = game.give(getattr(item_implementation, name)())
    stats = ("strength", "endurance", "armor", "max_health")
    before = [game.player.get_attribute(stat) for stat in stats]
    game.player.do_equip(item)
    assert [game.player.get_attribute(stat) for stat in stats] != before


def test_basic_shield_gives_armor_only(game):
    from item_implementation import Shield
    shield = game.give(Shield())
    armor, endurance = game.player.get_attribute("armor"), game.player.get_attribute("endurance")
    game.player.do_equip(shield)
    assert game.player.get_attribute("armor") > armor
    assert game.player.get_attribute("endurance") == endurance


@pytest.mark.parametrize("name", ["Ring", "Amulet"])
def test_plain_rings_and_amulets_have_no_stats(game, name):
    """They get specific abilities later, so the base classes stay plain."""
    import item_implementation
    item = game.give(getattr(item_implementation, name)())
    assert not any(item.stats.GetStatsForLevel(item.level))


def test_removing_armor_at_low_health_does_not_kill(game):
    from item_implementation import Helmet
    helmet = game.give(Helmet())
    game.player.do_equip(helmet)
    game.player.character.attributes.health = 1
    game.player.do_unequip(helmet)
    assert game.player.character.is_alive()


def test_dagger_attacks_faster(game):
    from item_implementation import Dagger
    dagger = game.give(Dagger())
    before = game.player.get_action_cost("attack")
    game.player.do_equip(dagger)
    assert game.player.get_action_cost("attack") < before


def test_monsters_can_see_the_player(game):
    """DungeonGenerator.get_visible has no return; it gates four monsters' AI."""
    x, y = game.arena()
    assert game.floor.get_visible(x, y) is True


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


def test_monster_stats_reach_combat():
    from monsters import Raptor, Treant
    treant, raptor = Treant(), Raptor()
    assert treant.get_attribute("strength") == 10
    assert treant.character.attributes.get_physical_damage_multiplier() > 1
    assert raptor.character.attributes.get_evasion() == 12
    assert treant.get_attribute("health") == treant.get_attribute("max_health")


def test_insect_nest_releases_hornets(game):
    from monsters import InsectNest
    game.arena()
    nest = game.spawn(InsectNest())
    game.player.attack(nest, game.loop)
    game.press(".")
    names = [m.name for m in game.floor.monster_map.get_all_entities()]
    assert "Hornet" in names


def test_summon_spell_creates_a_monster(game):
    from spell_system import give_spell
    x, y = game.arena()
    give_spell(game.player, "summon_goblin", cost=0)
    game.player.mage.known_spells[0].activate((x + 1, y), game.loop)
    assert game.floor.monster_map.get_num_entities() == 1


def test_summoned_creature_vanishes_when_its_time_is_up(game):
    from spell_system import give_spell
    x, y = game.arena()
    give_spell(game.player, "summon_goblin", cost=0)
    health = game.player.character.get_health()
    game.player.mage.known_spells[0].activate((x + 1, y), game.loop)
    for _ in range(25):
        game.press(".")
    assert game.floor.monster_map.get_num_entities() == 0
    assert game.player.character.get_health() == health


def test_goblin_shaman_summons_hostile_goblins(game):
    from monsters import GoblinShaman
    game.arena(radius=4)
    game.spawn(GoblinShaman(), dx=3)
    for _ in range(10):
        game.press(".")
    goblins = [m for m in game.floor.monster_map.get_all_entities() if m.name == "Goblin"]
    assert goblins and goblins[0].character.attributes.get_experience_given() == 0


def test_attacking_while_stunned_loses_the_turn(game):
    """Otherwise no time passes and the stun never wears off."""
    from monsters import Golem
    from spell_system.status_effects import Stun
    game.arena()
    game.spawn(Golem())
    game.player.character.status.add_status_effect(Stun(3))
    for _ in range(6):
        game.press("tab")
    assert game.player.character.can_take_action()


def test_monster_spell_numbers_are_exact(game):
    """Kobold sets burn damage 4, and its intelligence must not raise that."""
    from monsters import Kobold
    game.arena()
    game.player.character.attributes.max_health = game.player.character.attributes.health = 100
    kobold = game.spawn(Kobold())
    kobold.mage.cast_spell(0, game.player, game.loop)
    burn = [e for e in game.player.character.get_status_effects() if e.name == "Burn"][0]
    assert (burn.damage, burn.duration) == (4, 5)


def test_failed_cast_costs_nothing(make_game):
    game = make_game(debug=True)
    x, y = game.arena()
    spell = game.player.mage.known_spells[0]
    energy = game.player.character.energy
    tile = game.floor.tile_map.get_entity(x + 1, y)
    assert not game.player.mage.cast(spell, tile, game.loop)
    assert spell.is_ready() and game.player.character.energy == energy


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


def test_quest_can_be_completed(game):
    from interactable_implementation.npc import ForestHermit
    hermit = ForestHermit()
    hermit.give_quest(game.loop)
    game.loop.generator = game.loop.memory.get_saved_floor("Dungeon", 3)
    hermit.quest.check_for_progress(game.loop)
    hermit.start_dialogue(game.loop)
    assert hermit.has_trait("quest_completed")


def test_goblin_slayer_quest_pays_out(game):
    from interactable_implementation.npc import VillageElder
    from monsters import Goblin
    elder = VillageElder()
    elder.give_quest(game.loop)
    game.arena()
    for _ in range(5):
        goblin = game.spawn(Goblin())
        goblin.character.take_damage(game.player, 1000)
        game.loop.clean_up()
    game.press(".")
    before = game.player.character.attributes.get_experience()
    elder.start_dialogue(game.loop)
    assert elder.has_trait("quest_completed")
    assert game.player.character.attributes.get_experience() != before


def test_potions_spawn_in_the_dungeon(engine):
    from dungeon_generation.spawning.item_spawner import item_spawner
    random.seed(0)
    found = {i.name for _ in range(50) for d in range(1, 11)
             for i in item_spawner.spawnItems(d, "Dungeon")}
    assert "Health Potion" in found


def test_every_configured_monster_can_spawn(engine):
    from dungeon_generation.spawning.monster_spawner import monster_spawner as ms
    reachable = ms.commonMonsters + ms.rareMonsters + ms.bossMonsters
    assert [m.monster.name for m in ms.MonsterSpawns if m not in reachable] == []


def test_tier_zero_encounters_use_earlier_floors(engine):
    from dungeon_generation.spawning.branch_params import branch_params
    params = branch_params["Dungeon"]
    assert all(params.prev_monster_dist(d) < d for d in range(2, 11))


# =============================================================================
# WRONG RESULTS
# =============================================================================

def test_levelling_up_never_lowers_max_health(game):
    player = game.player
    player.gain_experience(20)
    before = player.get_attribute("max_health")
    player.stat_decisions = [1, 0, 0, 0]
    player.apply_level_up()
    assert player.get_attribute("max_health") >= before


def test_new_game_after_death_starts_fresh(game):
    from item_implementation import Sword
    game.give(Sword())
    game.player.character.attributes.health = -5
    game.loop.change_loop(LoopType.death)
    game.press("esc")
    assert game.player.character.is_alive()
    assert game.player.get_inventory() == []


def test_quickcast_respects_mana_and_cooldown(make_game):
    from monsters import Golem
    game = make_game(debug=True)
    game.arena()
    golem = game.spawn(Golem())
    golem.character.attributes.health = golem.character.attributes.max_health = 10_000
    for _ in range(5):
        game.press("1", "return")
    assert game.player.character.attributes.mana >= 0


def test_quickcast_slot_casts_the_spell_shown_in_it(make_game):
    from monsters import Golem
    game = make_game(debug=True)
    game.arena()
    game.spawn(Golem())
    mage = game.player.mage
    shown = mage.known_spells[1]
    mage.set_quick_cast(shown, 0)
    game.press("1", "return")
    assert not shown.is_ready()
    assert mage.known_spells[0].is_ready()


def test_picking_up_a_stack_adds_the_whole_stack(game):
    from item_implementation import HealthPotion
    game.give(HealthPotion())
    bundle = HealthPotion()
    bundle.stacks = 5
    game.give(bundle)
    assert game.player.get_inventory()[0].stacks == 6


def test_resting_clears_status_effects(game):
    from spell_system.status_effects import Slow
    game.arena()
    status = game.player.character.status
    status.add_status_effect(Slow(None, duration=5))
    game.player.character.attributes.health = 1
    game.player.character.rest(game.loop, LoopType.action)
    assert status.get_status_effects() == []


def test_resting_leaves_no_aftereffect_and_keeps_permanent_ones(game):
    """Berserk starts a Slow as it ends, and resting should clear that too."""
    from spell_system.status_effects import Berserk, Might
    from src.core.constants import INFINITE_DURATION
    game.arena()
    status = game.player.character.status
    status.add_status_effect(Berserk(5))
    status.add_status_effect(Might(INFINITE_DURATION, 5))
    game.player.character.attributes.health = 1
    game.player.character.rest(game.loop, LoopType.action)
    assert [effect.name for effect in status.get_status_effects()] == ["Might"]


def test_effects_expiring_together_are_all_removed(game):
    from spell_system.status_effects import Haste, Might
    status = game.player.character.status
    status.add_status_effect(Might(1, 5))
    status.add_status_effect(Haste(1, 5))
    status.tick_all_status_effects()
    assert status.get_status_effects() == []


def test_refreshing_burn_does_not_extend_root(game):
    from spell_system.status_effects import Burn, Root
    status = game.player.character.status
    root = Root(None, duration=2)
    status.add_status_effect(root)
    status.add_status_effect(Burn(3, 1, None))
    status.add_status_effect(Burn(20, 1, None))
    assert root.get_duration() == 2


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


def test_two_items_on_one_tile_both_stay_on_the_grid(game):
    from item_implementation import Dagger, Sword
    x, y = game.arena()
    sword, dagger = Sword(), Dagger()
    game.floor.place_item_at_location(sword, x, y)
    game.floor.place_item_at_location(dagger, x, y)
    game.floor.item_map.remove_thing(dagger)
    assert game.floor.item_map.get_has_entity(x, y)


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


def test_swap_spell_keeps_monster_on_the_grid(game):
    from monsters import Golem
    from spell_system import give_spell
    x, y = game.arena()
    golem = game.spawn(Golem())
    give_spell(game.player, "swap", cost=0)
    game.player.mage.known_spells[0].activate(golem, game.loop)
    assert game.floor.monster_map.get_entity(golem.x, golem.y) is golem


def test_banished_monster_stays_on_the_grid(game):
    from monsters import Golem
    from spell_system import give_spell
    game.arena()
    golem = game.spawn(Golem())
    old = golem.get_location()
    give_spell(game.player, "teleport_other", cost=0)
    game.player.mage.known_spells[0].activate(golem, game.loop)
    assert golem.get_location() != old
    assert game.floor.monster_map.get_entity(golem.x, golem.y) is golem
    assert game.floor.monster_map.get_has_no_entity(*old)


def test_minotaur_shrugs_off_a_stun(game):
    from monsters import Minotaur
    from spell_system.status_effects import Root, Stun
    status = Minotaur().character.status
    status.add_status_effect(Stun(5))
    status.add_status_effect(Root(None, duration=5))
    status.clear_disabling_effects()
    assert status.get_status_effects() == []


def test_keys_work_with_caps_lock_on(game):
    import pygame
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_i, mod=pygame.KMOD_CAPS)
    game.loop._handle_keydown(event, game.keyboard)
    assert game.keyboard.get_has_queue()


def test_crafting_can_select_the_third_ingredient(game):
    from item_implementation import FireLily, HealthPotion, RockVine
    for item in (FireLily(), RockVine(), HealthPotion()):
        game.give(item)
    game.loop.change_loop(LoopType.crafting)
    game.press("c")
    assert len(game.loop.crafting_list) == 1


def test_crafting_cancel_returns_the_ingredients(game):
    from item_implementation import FireLily
    game.give(FireLily())
    game.loop.change_loop(LoopType.crafting)
    game.press("a", "backspace")
    assert game.loop.crafting_list == []
    assert [item.name for item in game.player.get_inventory()] == ["Fire Lily"]


def test_gateway_does_not_block_vision(engine):
    from dungeon_generation.tiles import Gateway
    assert Gateway(1, 1).is_blocking_vision() is False


def test_save_keeps_time_of_day(game, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game.loop.total_time, game.loop.daytime = 73, False
    game.loop.save_game()
    game.loop.total_time, game.loop.daytime = 0, True
    game.loop.load_game()
    assert (game.loop.total_time, game.loop.daytime) == (73, False)


def test_new_game_resets_the_clock(game):
    game.loop.total_time, game.loop.daytime, game.loop.tide_level = 73, False, -10
    game.loop.clear_data()
    assert (game.loop.total_time, game.loop.daytime, game.loop.tide_level) == (0, True, -50)


def test_save_from_before_the_clock_was_stored_still_loads(game, tmp_path, monkeypatch):
    import dill
    monkeypatch.chdir(tmp_path)
    game.loop.save_game()
    with open("data.dill", "rb") as f:
        save = dill.load(f)
    with open("data.dill", "wb") as f:
        dill.dump(save[:5], f)
    game.loop.load_game()
    assert game.state == LoopType.action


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


def test_shipping_config_is_not_debug():
    from src.core.player_config import PlayerConfig
    assert PlayerConfig.DEBUG_MODE is False


def test_player_gold_shows_on_character_sheet(game):
    game.player.inventory.change_gold_amount(12)
    assert any("Gold: 12" in line for line in game.player.get_render_text())
