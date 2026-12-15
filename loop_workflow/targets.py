from logging_config import get_logger

logger = get_logger(__name__)

class Target:
    def __init__(self, parent):
        self.parent = parent

        self.target_coordinates = (parent.player.get_x(), parent.player.get_y())
        self.target_current = parent.player

        self.origin_range_coordinates = (parent.player.get_x(), parent.player.get_y())
        self.range = None
        self.queued_action = None


    def set_queued_action(self, action):
        self.queued_action = action

    def get_has_queued_action(self):
        return self.queued_action is not None

    def use_queued_action(self, loop):
        if self.queued_action is not None:
            self.queued_action(self.get_target(), loop)

    def set_target(self, target):
        if target is None:
            self.target_current = self.parent.player
            self.target_coordinates = (self.parent.player.get_x(), self.parent.player.get_y())
        else:
            x, y = target
            if self.parent.generator.tile_map.in_map(x,y) and self.parent.generator.tile_map.get_visible(x,y):
                if self.parent.generator.monster_map.get_has_entity(x, y):
                    self.target_current = self.parent.generator.monster_map.get_entity(x, y)
                elif self.parent.generator.item_map.get_has_entity(x, y):
                    self.target_current = self.parent.generator.item_map.get_entity(x, y)
                else:
                    self.target_current = self.parent.generator.tile_map.get_entity(x, y)
                self.target_coordinates = target

    def set_target_range(self, origin, range):
        self.origin_range_coordinates = origin
        self.range = range

    def get_range(self):
        return self.range

    #Used for when the entity is not on the map
    def set_entity_target(self, entity):
        self.target_current = entity

    def get_target(self):
        return self.target_current

    def get_target_coordinates(self):
        return self.target_coordinates

    def get_origin_range_coordinates(self):
        return self.origin_range_coordinates

    def can_target(self, x, y):
        tile_map = self.parent.generator.tile_map
        if not (tile_map.in_map(x, y) and tile_map.get_passable(x, y) and tile_map.get_seen(x, y)):
            return False
        origin_x, origin_y = self.origin_range_coordinates
        return self.range is None or tile_map.get_distance(x, origin_x, y, origin_y) <= self.range

    def adjust(self, xdelta, ydelta):
        x, y = self.get_target_coordinates()
        if self.can_target(x + xdelta, y + ydelta):
            self.set_target((x + xdelta, y + ydelta))


    def void_skill(self):
        self.set_queued_action(None)
        self.range = None
