"""
Crash finder: plays random games on random floors and tallies what breaks.

    python tests/soak.py              60 seconds
    python tests/soak.py 300          5 minutes
    python tests/soak.py 60 --bypass  step around the two crashes the test
                                      harness also skips, to see what is behind them

Each line of output is one distinct crash: how many games it ended, where it
happened, and the seed, floor and last keys that reproduce it.
"""
import collections
import os
import pdb
import random
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conftest

TURNS_PER_GAME = 250
KEYS = (["up", "down", "left", "right", "y", "u", "b", "n"] * 3
        + list("abcdefgilmopqrstvwxz")
        + ["o"] * 6 + ["s"] * 3 + [">"] * 4 + ["tab"] * 8
        + ["1", "2", "3", "return", "return", "esc", "esc", ".", ".", "g", "g"])


def _breakpoint_hit(*args, **kwargs):
    raise RuntimeError("pdb.set_trace() reached")


def drop_into_random_floor(game):
    generators = game.loop.memory.generators
    branch = random.choice(list(generators))
    depth = random.choice(list(generators[branch]))
    game.loop.memory.set_memory(depth, branch, game.player, game.keyboard)
    game.loop.generator = floor = generators[branch][depth]
    while True:
        x, y = random.randrange(floor.get_width()), random.randrange(floor.get_height())
        if floor.tile_map.get_passable(x, y):
            game.player.set_location(x, y)
            return f"{branch} {depth}"


def crash_site(error):
    frames = [f for f in traceback.extract_tb(error.__traceback__)
              if f.filename.startswith(conftest.ROOT) and "/tests/" not in f.filename]
    if not frames:
        raise error  # the harness itself is broken, not the game
    return f"{os.path.relpath(frames[-1].filename, conftest.ROOT)}:{frames[-1].lineno}"


def main(seconds, bypass):
    from src.core.enums import LoopType
    pdb.set_trace = _breakpoint_hit
    engine = conftest.boot_engine(bypass_known_crashes=bypass)
    from src.core.player_config import PlayerConfig

    crashes, examples = collections.Counter(), {}
    games = turns = 0
    stop = time.time() + seconds
    while time.time() < stop:
        games += 1
        random.seed(games)
        PlayerConfig.DEBUG_MODE = games % 2 == 0  # invincible games get further
        where, keys = "startup", []
        try:
            game = conftest.Game(engine)
            where = drop_into_random_floor(game)
            game.draw()
            for _ in range(TURNS_PER_GAME):
                if game.state in (LoopType.main, LoopType.paused):
                    game.loop.change_loop(LoopType.action)
                keys.append(random.choice(KEYS))
                game.press(keys[-1])
                turns += 1
                if game.state in (LoopType.death, LoopType.victory):
                    break
        except Exception as error:
            key = f"{type(error).__name__}: {str(error)[:70]}  at {crash_site(error)}"
            crashes[key] += 1
            examples.setdefault(key, f"seed {games}, {where}, last keys {' '.join(keys[-5:])}")

    print(f"\n{games} games, {turns} turns, {sum(crashes.values())} games ended in a crash")
    for key, count in crashes.most_common():
        print(f"{count:4d}  {key}\n      {examples[key]}")
    return 1 if crashes else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(float(args[0]) if args else 60, "--bypass" in sys.argv))
