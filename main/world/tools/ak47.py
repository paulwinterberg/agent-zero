import pygame

from world.tools.pistol import Pistol


class AK47(Pistol):
    """Automatic rifle with a larger magazine and faster firing rate."""

    def __init__(self, position=pygame.Vector2()):
        super().__init__(
            position,
            name="AK47",
            max_ammo=30,
            shot_cooldown=0.1,
        )
        self.automatic_fire = True
