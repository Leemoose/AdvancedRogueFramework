import os
import dill
from logging_config import get_logger

logger = get_logger(__name__)

SAVE_FILE = "data.dill"

class Memory():
    """
    Used to save the game
    """
    def __init__(self):
        self.floor_level = 0
        self.branch = ""
        self.generators = {}
        self.player = None
        self.keyboard = None
        self.clock = {}  # time of day and tide, filled in by Loops.save_game

    def get_saved_floor(self, branch, depth):
        return self.generators[branch][depth]

    def get_current_saved_floor(self):
        return self.generators[self.branch][self.floor_level]

    def set_floor(self, branch, depth, generator):
        if branch not in self.generators:
            self.generators[branch] = {}
        self.generators[branch][depth] = generator

    def set_memory(self, floor_level, branch, player, keyboard):
        self.floor_level = floor_level
        self.branch= branch
        self.player = player
        self.keyboard = keyboard

    def update_memory(self, floor_level, branch):
        self.floor_level = floor_level
        self.branch = branch
        self.save_objects()

    def save_objects(self):
        logger.debug("save_objects() called")
        save = [self.floor_level, self.generators, self.player, self.branch, self.keyboard, self.clock]
        try:
            with open(SAVE_FILE, "wb") as f:
                logger.info("Saved the game")
                dill.dump(save, f)
        except Exception as ex:
            logger.error("Error during pickling object (Possibly unsupported): %s", ex)

    def has_save(self):
        return os.path.exists(SAVE_FILE)

    def delete_save(self):
        if self.has_save():
            os.remove(SAVE_FILE)

    def load_objects(self):
        logger.debug("load_objects() called")
        with open(SAVE_FILE, 'rb') as f:
            # Call load method to deserialze
            logger.info("Loaded the game")
            save = dill.load(f)
        self.floor_level = save[0]
        self.generators = save[1]
        self.player = save[2]
        self.branch = save[3]
        self.keyboard = save[4]
        self.clock = save[5] if len(save) > 5 else {}  # older saves have none
        logger.info("Floor: %s, Branch: %s", self.floor_level, self.branch)
