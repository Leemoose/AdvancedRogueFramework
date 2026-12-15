"""
The champion record: everyone the king has summoned, and how they died.

Each champion is a different person. The record is what the game remembers about
them after they are gone, so the king, the Stars and later champions can refer
to it. It is a small readable JSON file, apart from the saved game, so changing
code never erases it:

    {"version": 1, "champions": [{"name": ..., "killer": ..., "stats": {...}}]}

Anything else that outlives a run (upgrades, the room) belongs in the same file
as another key beside "champions". Keys this code does not know are kept.
"""
import json
import os
import random
from datetime import datetime

from logging_config import get_logger

logger = get_logger(__name__)

RECORD_FILE = "champions.json"

NAMES = [
    "Ada", "Aldric", "Bram", "Brynn", "Cass", "Corwin", "Dagny", "Doran",
    "Edda", "Emeric", "Fenn", "Freya", "Garrick", "Greta", "Hale", "Hesper",
    "Idris", "Isolde", "Jorah", "Juno", "Kestrel", "Kip", "Leif", "Lyra",
    "Maeve", "Magnus", "Nell", "Niall", "Odette", "Osric", "Perrin", "Petra",
    "Quill", "Rhea", "Rowan", "Sable", "Soren", "Tamsin", "Theron", "Ulric",
    "Una", "Vera", "Viggo", "Wren", "Wystan", "Yara", "Ysolt", "Zev",
]

# Names do not use the game's random numbers, so they never change a seeded run
_name_picker = random.Random()


class ChampionRecord:
    def __init__(self, path=None):
        self.path = path or RECORD_FILE
        self.data = {"version": 1, "champions": []}
        self._load()

    def __len__(self):
        return len(self.data["champions"])

    def __iter__(self):
        """Oldest first."""
        return iter(self.data["champions"])

    def last(self):
        return self.data["champions"][-1] if len(self) else None

    def best(self):
        """The champion who reached the highest level, then the deepest floor."""
        return max(self, key=lambda c: (c.get("level", 0), c.get("depth", 0)), default=None)

    def add(self, champion):
        self.data["champions"].append(champion)
        self._save()

    def pick_name(self):
        """A name no recent champion had."""
        recent = [c.get("name") for c in self][-(len(NAMES) // 2):]
        return _name_picker.choice([name for name in NAMES if name not in recent])

    def _load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data["champions"], list):
                raise ValueError("champions is not a list")
            self.data = data
        except (OSError, ValueError, KeyError, TypeError) as error:
            # Set it aside, so that the next death does not overwrite it
            logger.error("Could not read %s: %s", self.path, error)
            os.replace(self.path, self.path + ".broken")

    def _save(self):
        try:
            # Write a copy first, so a crash halfway cannot damage the record
            with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            os.replace(self.path + ".tmp", self.path)
        except OSError as error:
            logger.error("Could not write %s: %s", self.path, error)


def build_entry(player, branch, depth):
    """Everything worth remembering about a champion who just died."""
    killer, cause = player.character.last_hit
    return {
        "name": player.champion_name,
        "died": datetime.now().isoformat(timespec="seconds"),
        "killer": killer,
        "cause": cause,
        "branch": branch,
        "depth": depth,
        "level": player.level,
        "stats": player.statistics.to_dict(),
    }


def with_article(name):
    return ("an " if name[0].lower() in "aeiou" else "a ") + name


def describe_death(champion):
    """For example: "was killed by a Goblin on floor 3 of the Dungeon"."""
    killer, cause = champion.get("killer"), champion.get("cause")
    if killer and cause:
        death = f"died of {cause} left by {with_article(killer)}"
    elif killer:
        death = f"was killed by {with_article(killer)}"
    else:
        death = f"died of {cause or 'unknown causes'}"
    return f"{death} on floor {champion.get('depth')} of the {champion.get('branch')}"
