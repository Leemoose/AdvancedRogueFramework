"""
Tag effect definitions - what every PotionTag does when drunk, thrown or applied.

register_all_tag_effects() runs once at startup, right after InitPotionTags().

Each effect has the signature (target, loop) -> None.
  - DRINK: target is the drinker. THROW: the creature or tile hit. APPLY: the equipment.
  - loop may be None when something is drunk outside the normal screens.

The flavor of each family, from Notes/ideas/potions.md:
  - Vigor and its combos are buffs. Throwing one gives the target the buff.
  - Fire is aggressive, Stone is defense, Air is avoidance, Water controls.
  - Combos are at least twice as strong as the tags that make them.
"""

import random

from dungeon_generation.terrain.fire import Fire
from potion_system.tag_manager import PotionTag
from potion_system.tag_effects import TagEffectRegistry, UsageContext
from spell_system.status_effects import (
    Armored, Burn, Haste, Might, Regeneration, Root, Slow, Stun, Weak,
)

RED = (255, 100, 50)
BLUE = (100, 150, 255)
PALE = (200, 200, 255)
GREEN = (120, 220, 120)


# =============================================================================
# BUILDING BLOCKS
# =============================================================================

def _msg(loop, text, color):
    """Helper to safely send a message when loop may be None."""
    if loop is not None:
        loop.add_message(text, color)


def _is_creature(target):
    return hasattr(target, "character")


def _add(target, *effects):
    for effect in effects:
        target.character.status.add_status_effect(effect)


def _ignite(target):
    """Set a tile on fire."""
    if hasattr(target, "add_terrain"):
        target.add_terrain(Fire(duration=10))


def _place(entity, loop, x, y):
    """Move a creature to a free tile, keeping the monster grid in step."""
    if entity.has_trait("monster"):
        loop.generator.monster_map.move_entity(entity.x, entity.y, x, y)
    entity.set_location(x, y)


def _push(target, loop, distance):
    """Shove a creature straight away from the player until something blocks it."""
    dx = (target.x > loop.player.x) - (target.x < loop.player.x)
    dy = (target.y > loop.player.y) - (target.y < loop.player.y)
    for _ in range(distance):
        if (dx, dy) == (0, 0) or not loop.generator.get_passable((target.x + dx, target.y + dy)):
            return
        _place(target, loop, target.x + dx, target.y + dy)


def _buff(text, effects=lambda: (), heal=lambda target: 0):
    """A drink that helps whoever it lands on."""
    def effect(target, loop):
        if _is_creature(target):
            target.character.change_health(heal(target))
            _add(target, *effects())
            _msg(loop, f"{target.name} {text}", GREEN)
    return effect


def _coat(status, text):
    """Make a weapon inflict a status, or armor inflict it on whoever hits it."""
    def effect(target, loop):
        if hasattr(target, "add_on_damage_effect"):
            target.add_on_damage_effect(status)
            _msg(loop, f"The {target.name} {text}", PALE)
        else:
            no_effect(target, loop)
    return effect


def _harden(armor):
    """Raise the armor of one piece, once."""
    def effect(target, loop):
        if not hasattr(target, "get_on_damage_effect") or target.has_trait("weapon"):
            no_effect(target, loop)
        elif target.has_trait("hardened"):
            _msg(loop, f"The {target.name} is already as hard as stone.", PALE)
        else:
            target.traits["hardened"] = True
            target.stats.base_arm += armor
            target.stats.max_arm += armor
            if target.equipped:
                target.wearer.change_attribute("Armor", armor)
            _msg(loop, f"Stone grows over the {target.name}!", PALE)
    return effect


def no_effect(target, loop):
    _msg(loop, f"It runs off the {target.name} without effect.", PALE)


# =============================================================================
# BASE TAGS
# =============================================================================

def fire_drink(target, loop):
    _add(target, Burn(3, 2, None))
    _msg(loop, f"{target.name} feels a burning sensation!", RED)

def fire_throw(target, loop):
    _ignite(target)
    if _is_creature(target):
        _add(target, Burn(5, 3, loop.player))
        _msg(loop, f"{target.name} catches fire!", RED)

def water_drink(target, loop):
    target.character.change_health(5)
    _msg(loop, f"{target.name} feels refreshed.", BLUE)

def water_throw(target, loop):
    if _is_creature(target):
        _add(target, Slow(None, duration=3))
        _msg(loop, f"{target.name} is drenched and slowed!", BLUE)

def stone_drink(target, loop):
    _add(target, Armored(5, 3))
    _msg(loop, f"{target.name}'s skin grows rocklike!", PALE)

def stone_throw(target, loop):
    """Hardens whoever it hits, so it is a bad idea to throw at enemies."""
    if _is_creature(target):
        stone_drink(target, loop)

air_drink = _buff("feels light on their feet.", lambda: [Haste(5, 10)])

def air_throw(target, loop):
    if _is_creature(target):
        _push(target, loop, 2)
        _msg(loop, f"{target.name} is blown back!", PALE)

vigor = _buff("feels livelier.", heal=lambda target: 10)


# =============================================================================
# DOUBLED TAGS
# =============================================================================

def inferno_drink(target, loop):
    _add(target, Burn(4, 4, None))
    _msg(loop, f"{target.name} is burning from the inside!", RED)

def inferno_throw(target, loop):
    _ignite(target)
    if _is_creature(target):
        _add(target, Burn(6, 6, loop.player))
        _msg(loop, f"{target.name} is engulfed in flames!", RED)

def flood_drink(target, loop):
    target.character.change_health(12)
    _msg(loop, f"{target.name} feels thoroughly refreshed.", BLUE)

def flood_throw(target, loop):
    if _is_creature(target):
        _push(target, loop, 1)
        _add(target, Slow(None, duration=6))
        _msg(loop, f"{target.name} is swept back and slowed!", BLUE)

def mantle_drink(target, loop):
    _add(target, Armored(10, 6))
    _msg(loop, f"{target.name} is wrapped in solid rock!", PALE)

def mantle_throw(target, loop):
    if _is_creature(target):
        _add(target, Stun(3))
        _msg(loop, f"{target.name} is trapped in rock!", PALE)

whirlwind_drink = _buff("moves like the wind!", lambda: [Haste(8, 25)])

def whirlwind_throw(target, loop):
    if _is_creature(target):
        _push(target, loop, 5)
        _add(target, Stun(2))
        _msg(loop, f"{target.name} is hurled away!", PALE)

heal = _buff("is healed!", heal=lambda target: 20 + target.character.get_max_health() // 10)


# =============================================================================
# VIGOR COMBOS
# =============================================================================

rage = _buff("flies into a rage!", lambda: [Might(8, 50)])
regeneration = _buff("starts to regenerate.", lambda: [Regeneration(10, 3)])
strength = _buff("feels strong and sturdy!", lambda: [Might(10, 25), Armored(10, 2)])
haste = _buff("speeds up!", lambda: [Haste(10, 25)])


# =============================================================================
# OTHER COMBOS
# =============================================================================

def steam_drink(target, loop):
    _add(target, Might(5, 3))
    _msg(loop, f"{target.name} feels empowered by steam!", PALE)

def steam_throw(target, loop):
    if _is_creature(target):
        _add(target, Burn(3, 2, loop.player), Slow(None, duration=3))
        _msg(loop, f"{target.name} is engulfed in scalding steam!", PALE)

def magma_drink(target, loop):
    """Burns away one negative status effect."""
    negative_effects = target.character.status.get_all_negative_effects()
    if negative_effects:
        effect = random.choice(negative_effects)
        effect.active = False
        target.character.status.remove_status_effect(effect)
        _msg(loop, f"{target.name} is purified by the heat of magma", PALE)
    else:
        _msg(loop, f"{target.name} feels warmth inside", PALE)

def magma_throw(target, loop):
    if _is_creature(target):
        _add(target, Burn(3, 3, loop.player), Root(None, duration=3))
        _msg(loop, f"{target.name} is immobilized by magma!", PALE)

def storm_drink(target, loop):
    target.character.take_damage(None, 2)
    _add(target, Haste(6, 20))
    _msg(loop, f"{target.name} crackles with the storm!", BLUE)

def storm_throw(target, loop):
    if _is_creature(target):
        target.character.take_damage(loop.player, 6)
        _push(target, loop, 2)
        _msg(loop, f"{target.name} is battered by a storm!", BLUE)

def lightning_drink(target, loop):
    """A painful way to refill mana."""
    target.character.take_damage(None, 4)
    target.character.change_mana(target.character.get_max_mana())
    _msg(loop, f"{target.name} is charged with lightning!", BLUE)

def lightning_throw(target, loop):
    if _is_creature(target):
        target.character.take_damage(loop.player, 12)
        _add(target, Stun(2))
        _msg(loop, f"{target.name} is struck by lightning!", BLUE)

def scorch_drink(target, loop):
    _add(target, Haste(8, 25), Might(8, 25), Burn(3, 2, None))
    _msg(loop, f"{target.name} blazes with speed!", RED)

def scorch_throw(target, loop):
    _ignite(target)
    if _is_creature(target):
        _add(target, Burn(6, 4, loop.player), Weak(6, 25))
        _msg(loop, f"{target.name} is scorched!", RED)

def teleport(target, loop):
    if _is_creature(target) and loop is not None:
        _place(target, loop, *loop.generator.get_random_location())
        _msg(loop, f"{target.name} vanishes and reappears elsewhere!", PALE)


# =============================================================================
# REGISTRATION
# =============================================================================

_burning = _coat(Burn, "glows with heat!")
_soaking = _coat(Slow, "drips with chilling water!")

# tag: (drink, throw, apply to equipment)
TAG_EFFECTS = {
    PotionTag.Fire:         (fire_drink, fire_throw, _burning),
    PotionTag.Water:        (water_drink, water_throw, _soaking),
    PotionTag.Stone:        (stone_drink, stone_throw, _harden(1)),
    PotionTag.Air:          (air_drink, air_throw, no_effect),
    PotionTag.Vigor:        (vigor, vigor, no_effect),

    PotionTag.Inferno:      (inferno_drink, inferno_throw, _burning),
    PotionTag.Flood:        (flood_drink, flood_throw, _soaking),
    PotionTag.Mantle:       (mantle_drink, mantle_throw, _harden(2)),
    PotionTag.Whirlwind:    (whirlwind_drink, whirlwind_throw, no_effect),
    PotionTag.Heal:         (heal, heal, no_effect),

    PotionTag.Rage:         (rage, rage, no_effect),
    PotionTag.Regeneration: (regeneration, regeneration, no_effect),
    PotionTag.Strength:     (strength, strength, no_effect),
    PotionTag.Haste:        (haste, haste, no_effect),

    PotionTag.Steam:        (steam_drink, steam_throw, _soaking),
    PotionTag.Magma:        (magma_drink, magma_throw, _burning),
    PotionTag.Storm:        (storm_drink, storm_throw, no_effect),
    PotionTag.Lightning:    (lightning_drink, lightning_throw, no_effect),
    PotionTag.Scorch:       (scorch_drink, scorch_throw, _burning),
    PotionTag.Teleport:     (teleport, teleport, no_effect),
}


def register_all_tag_effects():
    """Register all tag -> effect mappings. Call once at startup."""
    for tag, (drink, throw, apply) in TAG_EFFECTS.items():
        TagEffectRegistry.register(tag, UsageContext.DRINK, drink)
        TagEffectRegistry.register(tag, UsageContext.THROW, throw)
        TagEffectRegistry.register(tag, UsageContext.APPLY, apply)
