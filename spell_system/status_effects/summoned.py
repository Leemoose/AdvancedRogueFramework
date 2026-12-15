"""Summoned status effect - the creature vanishes when its time runs out."""

from .base import StatusEffect


class Summoned(StatusEffect):
    def __init__(self, duration):
        super().__init__(810, "Summoned", "flickers", duration)

    def remove(self, target):
        target.character.attributes.health = 0
