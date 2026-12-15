"""Regeneration status effect - heals over time."""

from .base import StatusEffect


class Regeneration(StatusEffect):
    def __init__(self, duration, amount):
        super().__init__(809, "Regeneration", f"regenerates {amount} health", duration)
        self.positive = True
        self.amount = amount

    def tick(self, target):
        super().tick(target)
        target.change_health(self.amount)
