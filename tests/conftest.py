"""
Headless test harness for the real game.

Boots the actual Loops controller (no mocks) with SDL's dummy video driver, so
tests drive the same code the player does. Run from the repo root:

    python -m pytest tests
"""
import os
import random
import sys
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pytest


class FallbackSprites(dict):
    """Draw an ooze instead of crashing when a sprite ID is missing."""

    def __missing__(self, key):
        return self[2000]


def boot_engine(bypass_known_crashes=True):
    """Run the game's real startup (roguewriting.py), minus its endless loop."""
    os.chdir(ROOT)
    import logging_config
    logging_config.set_debug_mode(False)

    with open("roguewriting.py") as f:
        startup = f.read().split("while player_turn:")[0]
    ns = {"__name__": "roguewriting"}
    exec(compile(startup, "roguewriting.py", "exec"), ns)

    # Two bugs crash so early that they hide everything behind them. The harness
    # steps around both so other tests can get past; each still has its own test
    # (test_casting_any_spell, test_every_spawnable_monster_has_a_sprite).
    tiles = ns["tileDict"]
    real_sprites = frozenset(tiles.tiles)
    if bypass_known_crashes:
        from spell_system import effects
        sys.modules.setdefault("old.effects", effects)
        tiles.tiles = FallbackSprites(tiles.tiles)

    # Headless frames finish in under a millisecond, which the FPS counter
    # divides by. Report a normal 60 fps frame instead.
    ns["display"].clock = SimpleNamespace(tick=lambda *args: 16)

    return SimpleNamespace(
        tiles=tiles,
        real_sprites=real_sprites,
        display=ns["display"],
        Keyboard=ns["K"].Keyboard,
        DungeonData=ns["DungeonData"],
    )


@pytest.fixture(scope="session")
def engine():
    return boot_engine()


class Game:
    """Thin driver around a real Loops instance."""

    def __init__(self, engine):
        import loops
        from src.core.enums import LoopType
        self.LoopType = LoopType
        self.display = engine.display
        self.keyboard = engine.Keyboard()
        self.loop = loops.Loops(engine.tiles, engine.display, self.keyboard, engine.DungeonData())
        self.loop.init_game()
        self.loop.change_loop(LoopType.action)
        self.draw()

    @property
    def player(self):
        return self.loop.player

    @property
    def floor(self):
        return self.loop.generator

    @property
    def state(self):
        return self.loop._current_loop_type

    def draw(self):
        self.loop.render_screen(self.display)

    def press(self, *keys):
        """Press keys one at a time, running a full frame after each."""
        for key in keys:
            self.keyboard.set_next_key(key)
            assert self.loop.action_loop(self.keyboard, self.display) is not False
            self.draw()

    def clear_floor(self):
        """Remove monsters, items and interactables so a test controls the floor."""
        for tracking in (self.floor.monster_map, self.floor.item_map, self.floor.interact_map):
            for thing in tracking.get_all_entities():
                tracking.remove_thing(thing)

    def arena(self, radius=1):
        """Empty the floor and stand the player in a square room of bare floor."""
        from dungeon_generation.tiles import Floor
        self.clear_floor()
        tiles = self.floor.tile_map
        x, y = tiles.get_width() // 2, tiles.get_height() // 2
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                tiles.place_tile(Floor(x + dx, y + dy))
        self.player.set_location(x, y)
        self.draw()
        return x, y

    def spawn(self, monster, dx=1, dy=0, awake=True):
        x, y = self.player.x + dx, self.player.y + dy
        self.floor.place_monster_at_location(monster, x, y)
        assert self.floor.monster_map.get_entity(x, y) is monster
        monster.character.status.set_awake(awake)
        self.draw()
        return monster

    def give(self, item):
        self.player.inventory.get_item(item, self.loop)
        return item

    def messages(self):
        return " | ".join(m[0] for m in self.loop.messages.get_messages())


@pytest.fixture
def make_game(engine, monkeypatch):
    """Factory for a fresh game. debug=False is the game a real player would get."""
    from src.core.player_config import PlayerConfig

    def _make(debug=False, seed=1):
        random.seed(seed)
        monkeypatch.setattr(PlayerConfig, "DEBUG_MODE", debug)
        return Game(engine)

    return _make


@pytest.fixture
def game(make_game):
    return make_game()
