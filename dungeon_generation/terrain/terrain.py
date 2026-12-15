from objects import Objects
from spell_system.status_effects import StatusEffectFactory
from global_vars import global_bugtesting
from logging_config import get_logger

logger = get_logger(__name__)

class Terrain(Objects):
    def __init__(self, x = -1, y = -1, effects = (), render_tag = -1, duration = 1, effect_duration = 1, name = "Terrain"):
        super().__init__(x = x, y = y, render_tag = render_tag, name = name)
        self.traits["terrain"] = True
        self.effects = effects
        self.duration = duration
        #duration not currently used
        # Turns an effect lasts after leaving the tile
        self.effect_duration = effect_duration
        self.passable = True
        self.blocks_vision = False

    def apply_effects(self, target):
        for effect in self.effects:
            target.character.status.add_status_effect(
                StatusEffectFactory.create_from_class(effect, duration=self.effect_duration))
            logger.debug("The terrain applied %s to %s", effect, target.name)

    def get_terrain_message(self):
        return f"The ground is covered in {self.name}"

    def is_passable(self, entity = None):
        #Need to add variable for flyers
        return self.passable

    def is_blocking_vision(self, origin = False):
        return self.blocks_vision
