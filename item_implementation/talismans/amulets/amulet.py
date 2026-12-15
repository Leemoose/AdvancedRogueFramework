
"""
AMULETS
"""
from item_implementation.equipment import Equipment
from item_implementation.statupgrade import statUpgrades

class Amulet(Equipment):
    def __init__(self, render_tag = 5100, name = "Amulet"):
        super().__init__(-1,-1, 0, render_tag = render_tag, name = name)
        self.equipment_type = "Amulet"
        self.can_be_levelled = False
        self.description = "A heavy amulet in heavy iron?"
        self.slot = "amulet_slot"
        self.stats = statUpgrades(base_end=2, max_end=2)
        self.traits["amulet"] = True
