import pygame
import pygame_gui
from src.core.champions import describe_death
from .ui_constants import UILayout


def create_death_screen(display, loop):
    display.uiManager.clear_and_reset()
    # Clear menu_buttons reference so they will be recreated
    display.menu_buttons = None
    layout = UILayout.get_death_screen_layout(display.screen_width, display.screen_height)

    button = pygame_gui.elements.UIButton(
        relative_rect=pygame.Rect((layout['button_x'], layout['button_y']),
                                  (layout['button_width'], layout['button_height'])),
        text='Return to Main Menu',
        manager=display.uiManager,
        starting_height=10000)
    button.action = "esc"

    pygame_gui.elements.UITextBox(
        relative_rect=pygame.Rect((layout['message_x'], layout['message_y']),
                                  (layout['message_width'], layout['message_height'])),
        html_text=death_text(loop.champions.last()),
        manager=display.uiManager
    )


def death_text(champion):
    if champion is None:
        return "You have died."
    stats = champion["stats"]
    kills = sum(stats["monsters_killed"].values())
    return "<br>".join([
        f"{champion['name']} {describe_death(champion)}.",
        "",
        f"Level reached: {champion['level']}",
        f"Monsters killed: {kills}",
        f"Damage dealt: {stats['damage_dealt']}",
        f"Damage taken: {stats['damage_taken']}",
        f"Damage healed: {stats['damage_healed']}",
        f"Spells cast: {stats['spells_cast']}",
        f"Potions drunk: {stats['potions_drunk']}",
        f"Gold found: {stats['gold_grabbed']}",
        f"Turns survived: {stats['turns']}",
        "",
        "The king will summon someone else.",
    ])
