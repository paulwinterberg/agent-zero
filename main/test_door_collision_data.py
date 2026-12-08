import os
import unittest

import pygame

from entities.player.player import Player
from world.interactibles.containerdoor import ContainerDoor
from world.interactibles.door import Door
from world.tilemap import TileMap


class DoorCollisionLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        pygame.display.set_mode((1, 1))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_opening_any_door_keeps_tiled_collision_layer_active(self):
        level_path = os.path.join(
            os.path.dirname(__file__), "../assets/levels/containership.tmx"
        )
        for door_type, group_name in (
            (Door, "ContainerDoor1_67"),
            (ContainerDoor, "ContainerDoor1_67"),
        ):
            tilemap = TileMap(level_path)
            door_group = tilemap._object_groups[group_name]
            collision_layer = tilemap.tmx_data.get_layer_by_name("Collisions")
            source_objects = tuple(collision_layer)
            source_rects = tuple(
                pygame.Rect(obj.x, obj.y, obj.width, obj.height)
                for obj in source_objects
            )
            runtime_rects = tuple(rect.copy() for rect in tilemap.collision_rects)
            overlapping_rect = next(
                rect for rect in runtime_rects
                if rect.colliderect(pygame.Rect(534, 352, 20, 64))
            )
            runtime_list = tilemap.collision_rects

            door = door_type()
            door.set_sprites(
                door_group["sprites"],
                dict(door_group["interaction_member"].properties),
            )
            door.set_tilemap(tilemap)

            self.assertEqual(len(door.collision_rects), 1)
            door_collision = door.collision_rects[0]
            lower_tile_height = max(
                sprite.rect.height
                for sprite in door.sprites
                if sprite.rect.bottom == door_group["bounds"].bottom
            )
            self.assertEqual(door_collision.height, lower_tile_height)
            self.assertEqual(door_collision.bottom, door_group["bounds"].bottom)
            self.assertIn(door_collision, tilemap.collision_rects)

            player = Player.__new__(Player)
            player.god_mode = False
            player.pos = pygame.Vector2(544, 420)
            player.hitbox = pygame.Rect(534, 412, 20, 8)
            for _ in range(80):
                player._move_and_collide(pygame.Vector2(0, -1), tilemap)
            self.assertEqual(
                player.pos.y,
                door_collision.bottom + player.hitbox.height,
            )

            door.open()
            self.assertFalse(
                any(rect is door_collision for rect in tilemap.collision_rects)
            )
            player.pos = pygame.Vector2(544, 420)
            player.hitbox = pygame.Rect(534, 412, 20, 8)
            for _ in range(80):
                player._move_and_collide(pygame.Vector2(0, -1), tilemap)

            self.assertIs(tilemap.collision_rects, runtime_list)
            self.assertEqual(
                tuple(tilemap.collision_rects),
                runtime_rects,
            )
            self.assertIn(overlapping_rect, tilemap.collision_rects)
            self.assertEqual(
                player.pos.y,
                overlapping_rect.bottom + player.hitbox.height,
            )
            self.assertEqual(
                tuple(
                    pygame.Rect(obj.x, obj.y, obj.width, obj.height)
                    for obj in collision_layer
                ),
                source_rects,
            )
            self.assertEqual(tuple(collision_layer), source_objects)
            door.close()
            self.assertEqual(
                tuple(tilemap.collision_rects),
                (*runtime_rects, door_collision),
            )

    def test_opening_ship_doors_removes_only_the_door_sprite_collision(self):
        level_path = os.path.join(
            os.path.dirname(__file__), "../assets/levels/containership.tmx"
        )
        for door_name, x in (
            ("Door1_576", 576),
            ("Door1_736", 736),
            ("Door1_896", 896),
        ):
            tilemap = TileMap(level_path)
            collision_layer = tilemap.tmx_data.get_layer_by_name("Collisions")
            source_objects = tuple(collision_layer)
            source_rects = tuple(
                pygame.Rect(obj.x, obj.y, obj.width, obj.height)
                for obj in source_objects
            )
            runtime_rects = tuple(rect.copy() for rect in tilemap.collision_rects)
            self.assertNotIn(pygame.Rect(x, 1403, 31, 4), tilemap.collision_rects)

            door_group = tilemap._object_groups[door_name]
            door = Door()
            door.set_sprites(
                door_group["sprites"],
                dict(door_group["interaction_member"].properties),
            )
            door.set_tilemap(tilemap)
            door_collision = door.collision_rects[0]
            self.assertTrue(
                any(rect is door_collision for rect in tilemap.collision_rects)
            )

            door.open()

            self.assertEqual(tuple(tilemap.collision_rects), runtime_rects)
            self.assertEqual(tuple(collision_layer), source_objects)
            self.assertEqual(
                tuple(
                    pygame.Rect(obj.x, obj.y, obj.width, obj.height)
                    for obj in collision_layer
                ),
                source_rects,
            )


if __name__ == "__main__":
    unittest.main()
