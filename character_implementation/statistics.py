# At or below this share of full health, a turn counts as near death
NEAR_DEATH = 0.25


class StatTracker():
    """What one champion did. Copied into the champion record when they die."""

    def __init__(self):
        self.monsters_killed = {}
        self.possible_quests = {}
        self.attacks = 0
        self.moves = 0
        self.turns = 0
        self.gold_grabbed = 0
        self.items_grabbed = 0
        self.damage_dealt = 0  # attacks, spells, potions and burns alike
        self.damage_taken = 0
        self.damage_healed = 0  # not counting natural regeneration or resting
        self.spells_cast = 0
        self.potions_drunk = 0
        self.rests = 0
        self.turns_near_death = 0
        self.deepest = {}  # branch name: deepest floor reached

    def __setstate__(self, state):
        """Saves from before a statistic existed load with that statistic at zero."""
        self.__init__()
        self.__dict__.update(state)

    def to_dict(self):
        """The statistics as plain data, for the champion record."""
        stats = {name: value for name, value in vars(self).items() if name != "possible_quests"}
        stats["damage_healed"] = round(self.damage_healed)
        return stats

    def add_killed_monster(self, monster):
        monster_name = monster.name
        if monster_name in self.monsters_killed:
            self.monsters_killed[monster_name] += 1
        else:
            self.monsters_killed[monster_name] = 1

    def total_monsters_killed(self):
        return sum(self.monsters_killed.values())

    def get_monster_kills(self, monster_type):
        """Get the number of kills for a specific monster type."""
        return self.monsters_killed.get(monster_type, 0)

    def add_turn_details(self, character):
        self.turns += 1
        if character.get_health() <= character.get_max_health() * NEAR_DEATH:
            self.turns_near_death += 1

    def add_floor_details(self, branch, depth):
        self.deepest[branch] = max(depth, self.deepest.get(branch, 0))

    def add_move_details(self):
        self.moves += 1

    def add_attack_details(self):
        self.attacks += 1

    def add_item_pickup_details(self, item):
        if item.has_trait("gold"):
            self.gold_grabbed += item.amount
        else:
            self.items_grabbed += 1
