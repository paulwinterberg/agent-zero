import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from world.tools.healing import Healing
from world.tools.magic_powder import MagicPowder
from world.tools.tools import MissionToolManager


class TileMap:
    collision_rects = []

    @staticmethod
    def y_sort_layer(y):
        return y


class Player:
    rect = pygame.Rect(0, 0, 10, 10)


class DroppedToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_purchased_tools_can_be_dropped_and_picked_up_again(self):
        purchase_tools = (
            (
                "Healing",
                lambda manager: manager.purchase_stackable_tool(
                    Healing((0, 0)), 1
                ),
            ),
            (
                "Magic Powder",
                lambda manager: manager.purchase_stackable_tool(
                    MagicPowder((0, 0)), 1
                ),
            ),
            ("Ammo", lambda manager: manager.purchase_ammo(cost=1)),
        )

        for name, purchase_tool in purchase_tools:
            with self.subTest(tool=name):
                manager = MissionToolManager(
                    pygame.sprite.LayeredUpdates(), TileMap()
                )
                manager.money = 10
                player = Player()

                self.assertTrue(purchase_tool(manager))
                tool = manager.current_tool
                self.assertTrue(manager.drop_current_tool(player))

                manager.update(manager.interaction_cooldown_time + 0.01, player)

                self.assertIn(tool, manager.nearby_tools)
                self.assertTrue(manager.try_interact(player))
                self.assertIn(tool, manager.inventory)


if __name__ == "__main__":
    unittest.main()
