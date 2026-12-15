"""The champion record: what is kept about each champion after they die."""
import json

import pytest

from src.core.champions import ChampionRecord, describe_death, with_article
from src.core.enums import LoopType


def kill(game, monster=None):
    """Let a monster kill the player, the way it happens in play."""
    from monsters import Goblin
    monster = monster or game.spawn(Goblin())
    game.player.character.take_damage(monster, 10_000)
    game.press(".")
    assert game.state == LoopType.death


@pytest.fixture
def save_file(tmp_path, monkeypatch):
    from loop_workflow import memory
    monkeypatch.setattr(memory, "SAVE_FILE", str(tmp_path / "data.dill"))
    return tmp_path / "data.dill"


def next_champion(game):
    game.press("esc")
    game.loop.change_loop(LoopType.action)
    game.draw()


# =============================================================================
# THE RECORD
# =============================================================================

def test_death_is_recorded(game):
    game.arena()
    name = game.player.champion_name
    kill(game)
    champion = game.loop.champions.last()
    assert champion["name"] == name
    assert (champion["killer"], champion["cause"]) == ("Goblin", None)
    assert (champion["branch"], champion["depth"], champion["level"]) == ("Dungeon", 1, 1)
    assert champion["stats"]["damage_taken"] == 10_000


def test_only_the_killing_blow_is_blamed(game):
    from monsters import Goblin, Orc
    game.arena()
    game.player.character.take_damage(Goblin(), 10_000)
    game.player.character.take_damage(Orc(), 5)
    game.press(".")
    assert game.loop.champions.last()["killer"] == "Goblin"


def test_a_death_is_recorded_once(game):
    game.arena()
    kill(game)
    game.press(".", ".")
    assert len(game.loop.champions) == 1


def test_record_survives_restarting_the_program(game):
    game.arena()
    kill(game)
    assert ChampionRecord().last() == game.loop.champions.last()


def test_each_champion_is_someone_new(game):
    names = []
    for _ in range(5):
        names.append(game.player.champion_name)
        game.arena()
        kill(game)
        next_champion(game)
    assert len(set(names)) == 5
    assert [c["name"] for c in game.loop.champions] == names


def test_invincible_debug_player_is_not_recorded(make_game):
    from monsters import Goblin
    game = make_game(debug=True)
    game.arena()
    game.player.character.take_damage(game.spawn(Goblin()), 10_000)
    game.press(".")
    assert len(game.loop.champions) == 0


def test_damaged_record_is_set_aside_not_erased(tmp_path):
    path = tmp_path / "record.json"
    path.write_text("{not json")
    record = ChampionRecord(str(path))
    record.add({"name": "Ada"})
    assert [c["name"] for c in ChampionRecord(str(path))] == ["Ada"]
    assert (tmp_path / "record.json.broken").read_text() == "{not json"


def test_unknown_parts_of_the_record_are_kept(tmp_path):
    """Upgrades and the room will live in the same file. Older code must not drop them."""
    path = tmp_path / "record.json"
    path.write_text(json.dumps({"version": 1, "champions": [], "upgrades": ["lantern"]}))
    ChampionRecord(str(path)).add({"name": "Ada"})
    assert json.loads(path.read_text())["upgrades"] == ["lantern"]


# =============================================================================
# FINAL DEATH
# =============================================================================

def test_death_deletes_the_save_of_that_run(game, save_file):
    game.arena()
    game.loop.save_game()
    kill(game)
    assert not save_file.exists()


def test_death_after_loading_deletes_the_save(game, save_file):
    game.arena()
    game.loop.save_game()
    game.loop.clear_data()
    game.loop.init_game()
    game.loop.load_game()
    kill(game)
    assert not save_file.exists()


def test_death_leaves_another_champions_save_alone(game, save_file):
    saved = game.player.champion_name
    game.loop.save_game()
    game.loop.clear_data()
    game.loop.init_game()
    game.loop.change_loop(LoopType.action)
    game.arena()
    kill(game)
    game.loop.load_game()
    assert game.player.champion_name == saved


# =============================================================================
# CAUSE OF DEATH
# =============================================================================

@pytest.mark.parametrize("killer, cause, expected", [
    ("Goblin", None, "was killed by a Goblin on floor 3 of the Dungeon"),
    ("Orc", None, "was killed by an Orc on floor 3 of the Dungeon"),
    ("Kobold", "burns", "died of burns left by a Kobold on floor 3 of the Dungeon"),
    (None, "poison", "died of poison on floor 3 of the Dungeon"),
    (None, None, "died of unknown causes on floor 3 of the Dungeon"),
])
def test_describe_death(killer, cause, expected):
    champion = {"killer": killer, "cause": cause, "branch": "Dungeon", "depth": 3}
    assert describe_death(champion) == expected


def test_with_article():
    assert (with_article("Insect Nest"), with_article("Golem")) == ("an Insect Nest", "a Golem")


def test_burning_to_death_names_the_fire_and_who_lit_it(game):
    from monsters import Kobold
    from spell_system.status_effects import Burn
    game.arena()
    kobold = game.spawn(Kobold())
    game.player.character.status.add_status_effect(Burn(5, 10_000, kobold))
    game.player.character.tick_all_status_effects(game.loop)
    game.press(".")
    champion = game.loop.champions.last()
    assert (champion["killer"], champion["cause"]) == ("Kobold", "burns")


def test_killing_yourself_is_not_credited_as_a_kill(game):
    from spell_system.status_effects import Burn
    game.arena()
    game.player.character.status.add_status_effect(Burn(5, 10_000, game.player))
    game.player.character.tick_all_status_effects(game.loop)
    game.press(".")
    champion = game.loop.champions.last()
    assert (champion["killer"], champion["cause"]) == (None, "burns")
    assert champion["stats"]["monsters_killed"] == {}
    assert champion["stats"]["damage_dealt"] == 0


# =============================================================================
# STATISTICS
# =============================================================================

def test_damage_dealt_counts_spells_and_attacks(game):
    from monsters import Golem
    game.arena()
    golem = game.spawn(Golem())
    stats = game.player.statistics
    golem.character.take_damage(game.player, 7)
    assert stats.damage_dealt == 7
    before = golem.character.get_health()
    game.player.attack(golem, game.loop)
    assert stats.attacks == 1
    assert stats.damage_dealt == 7 + before - golem.character.get_health()


def test_healing_counts_only_health_gained(game):
    character = game.player.character
    character.take_damage(None, 5)
    character.change_health(100)
    assert game.player.statistics.damage_healed == pytest.approx(5)


def test_potions_spells_and_rests_are_counted(game):
    from item_implementation import HealthPotion
    from monsters import Golem
    from spell_system import give_spell
    game.arena()
    stats, character = game.player.statistics, game.player.character
    character.quaff(HealthPotion(), None, game.floor.item_map, game.loop)
    character.take_damage(None, 5)
    character.rest(game.loop, LoopType.action)
    give_spell(game.player, "burning_attack", cost=0)
    game.player.mage.cast_spell(0, game.spawn(Golem()), game.loop)
    assert (stats.potions_drunk, stats.rests, stats.spells_cast) == (1, 1, 1)


def test_turns_near_death_and_deepest_floor(game):
    game.arena()
    game.press(".")
    stats = game.player.statistics
    assert stats.turns_near_death == 0
    assert stats.deepest == {"Dungeon": 1}
    game.player.character.take_damage(None, game.player.character.get_health() - 1)
    game.press(".")
    assert stats.turns_near_death == 1


def test_save_from_before_the_new_statistics_still_loads():
    from character_implementation.statistics import StatTracker
    old = StatTracker.__new__(StatTracker)
    old.__setstate__({"monsters_killed": {"Goblin": 2}, "turns": 9})
    assert (old.turns, old.rests, old.total_monsters_killed()) == (9, 0, 2)


def test_victory_screen_shows_the_kill_count(game, monkeypatch):
    import display_generation.victory_screen as screen
    shown = []
    real = screen.pygame_gui.elements.UITextBox
    monkeypatch.setattr(screen.pygame_gui.elements, "UITextBox",
                        lambda **kw: shown.append(kw["html_text"]) or real(**kw))
    game.player.statistics.monsters_killed = {"Goblin": 3}
    game.loop.change_loop(LoopType.victory)
    assert "killed 3 monsters" in shown[0]


# =============================================================================
# THE KING
# =============================================================================

def find_king(game):
    from interactable_implementation.npc import King
    return [t for t in game.floor.interact_map.get_all_entities() if isinstance(t, King)]


def reachable(game, without=None):
    """Every floor tile the player could walk to."""
    tiles = game.floor.tile_map
    seen, queue = {game.player.get_location()}, [game.player.get_location()]
    for x, y in queue:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                spot = (x + dx, y + dy)
                if (spot not in seen and spot != without and game.floor.in_map(*spot)
                        and tiles.get_passable(*spot)):
                    seen.add(spot)
                    queue.append(spot)
    return seen


@pytest.mark.parametrize("seed", range(1, 13))
def test_king_waits_beside_the_start(make_game, seed):
    game = make_game(seed=seed)
    [king] = find_king(game)
    assert game.player.get_distance(king.x, king.y) <= 6
    assert not game.floor.get_is_on_stairs(king.x, king.y)
    assert reachable(game) == reachable(game, without=king.get_location()) | {king.get_location()}


def king_says(game):
    [king] = find_king(game)
    king.interact(game.loop)
    game.draw()
    return king.dialogue_tree.get_current_text()


def test_king_has_nobody_to_compare_the_first_champion_with(game):
    assert game.player.champion_name in king_says(game)


def test_king_tells_the_next_champion_how_the_last_one_died(game):
    dead = game.player.champion_name
    [king] = find_king(game)
    from monsters import Goblin
    game.player.character.take_damage(Goblin(), 10_000)
    game.press(".")
    next_champion(game)
    speech = king_says(game)
    assert f"{dead} was killed by a Goblin on floor 1 of the Dungeon" in speech
    assert game.player.champion_name in speech


def test_king_recalls_the_champion_who_got_furthest(game):
    for name, depth in (("Ada", 2), ("Brom", 7), ("Cass", 1)):
        game.loop.champions.add({"name": name, "killer": "Orc", "cause": None,
                                 "branch": "Dungeon", "depth": depth, "level": depth})
    [king] = find_king(game)
    king.interact(game.loop)
    king.dialogue_tree.goto("others", king, game.loop)
    text = king.dialogue_tree.get_current_text()
    assert "3 champions" in text and "Brom" in text


def test_king_speaks_properly_of_a_single_dead_champion(game):
    game.loop.champions.add({"name": "Ada", "killer": "Orc", "cause": None,
                             "branch": "Dungeon", "depth": 2, "level": 2})
    [king] = find_king(game)
    king.interact(game.loop)
    king.dialogue_tree.goto("others", king, game.loop)
    assert "only Ada" in king.dialogue_tree.get_current_text()


def test_character_panel_shows_the_champions_name(game):
    assert game.player.champion_name in game.player.get_render_text()[0]
