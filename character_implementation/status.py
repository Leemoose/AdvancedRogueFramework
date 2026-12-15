from logging_config import get_logger
from src.core.constants import INFINITE_DURATION

logger = get_logger(__name__)


class Status():
    def __init__(self, parent, invincible):
        self.parent = parent
        self.can_move = True
        self.can_grab = True
        self.can_spellcast = True
        self.can_take_actions = True
        self.can_throw = True
        self.flee = False
        self.can_teleport = True
        self.safe_rest = True
        self.alive = True
        self.invincible = invincible
        self.status_effects = []
        self.status_effects_immunity = []
        if self.parent.parent.has_trait("Player"):
            self.awake = True
        else:
            self.awake = False
        logger.debug(f"Status initialized for {parent.parent.name}, invincible={invincible}")

    def get_status_effects(self):
        return self.status_effects

    def get_invincible(self):
        return self.invincible

    def get_safe_rest(self):
        return self.safe_rest

    def get_is_awake(self):
        return self.awake

    def get_flee(self):
        return self.flee

    def set_awake(self, status):
        self.awake = status

    def set_can_spellcast(self, status):
        self.can_spellcast = status

    def remove_status_effect(self, effect):
        if not effect.active:
            effect.remove(self.parent.parent)
            self.status_effects.remove(effect)
            logger.debug(f"Removed status effect {effect.name} from {self.parent.parent.name}")
            logger.debug(f"Current status effects: {[x.name for x in self.status_effects]}")

    def has_negative_effects(self):
        for x in self.status_effects:
            if not x.positive:
                return True
        return False
    
    def get_all_negative_effects(self):
        return [x for x in self.status_effects if (not x.positive)]

    def has_effect(self, effect_name):
        if effect_name in [x.name for x in self.status_effects]:
            return True
        return False

    def add_status_effect(self, effect):
        logger.debug(f"Attempting to add status effect {effect.name} to {self.parent.parent.name}")
        if effect.name not in self.status_effects_immunity:
            if not self.has_effect(effect.name):
                effect.apply_effect(self.parent.parent)
                self.status_effects.append(effect)
                logger.debug(f"Applied new status effect {effect.name}")
            else:
                # refresh duration of existing status effect
                for x in self.status_effects:
                    if x.name == effect.name:
                        if x.is_cumulative():
                            x.change_duration(effect.get_duration()) #add more duration
                            logger.debug(f"Extended cumulative effect {effect.name} duration")
                        else:
                            x.change_duration(effect.get_duration() - x.get_duration()) #reset duration
                            logger.debug(f"Reset duration for effect {effect.name}")
        else:
            logger.debug(f"Entity is immune to {effect.name}")

    def get_status_messages(self):
        messages = []
        for effect in self.status_effects:
            messages.append(effect.message)
        return messages

    def tick_all_status_effects(self):
        logger.debug(f"Ticking {len(self.status_effects)} status effects for {self.parent.parent.name}")
        for effect in list(self.status_effects):
            effect.tick(self.parent)
        for effect in list(self.status_effects):
            self.remove_status_effect(effect)  # only removes those that ran out

    def clear_temporary_effects(self):
        """End every effect that has a duration. Permanent ones stay."""
        while temporary := [e for e in self.status_effects if e.duration != INFINITE_DURATION]:
            for effect in temporary:  # an effect may start another as it ends, as Berserk does
                effect.active = False
                self.remove_status_effect(effect)

    def clear_disabling_effects(self):
        """Remove all effects that prevent actions (stun, root, etc.)."""
        effects_to_remove = []
        for effect in self.status_effects:
            # Check if this effect disables actions
            if hasattr(effect, 'name') and effect.name.lower() in ['stunned', 'rooted', 'asleep']:
                effects_to_remove.append(effect)
        for effect in effects_to_remove:
            effect.active = False
            self.remove_status_effect(effect)
            logger.debug(f"Cleared disabling effect {effect.name} from {self.parent.parent.name}")
