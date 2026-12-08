from pathlib import Path

import pygame

from core import audio


CAR_CELL_SIZE = (554, 265)
CAR_DISPLAY_SIZE = (112, 52)
ROAD_MARGIN = 34
ENEMY_CAR_SPEED = 200

_car_sheet = None
_car_images = {}


def load_car_image(role, variant=0):
    global _car_sheet
    if _car_sheet is None:
        sheet_path = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "pic"
            / "car_sprite_sheet.png"
        )
        _car_sheet = pygame.image.load(str(sheet_path)).convert_alpha()

    if role == "player":
        cell = (0, 0)
    elif role == "enemy":
        cell = (variant % 8, 2 + (variant % 8) // 4)
    else:
        gray_cells = ((1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1))
        cell = gray_cells[variant % len(gray_cells)]

    cache_key = (role, cell)
    if cache_key in _car_images:
        return _car_images[cache_key]

    cell_x = cell[0] * CAR_CELL_SIZE[0]
    cell_y = cell[1] * CAR_CELL_SIZE[1]
    frame = _car_sheet.subsurface(
        pygame.Rect((cell_x, cell_y), CAR_CELL_SIZE)
    ).copy()
    bounds = frame.get_bounding_rect()
    if bounds.width and bounds.height:
        frame = frame.subsurface(bounds).copy()

    scale = min(
        CAR_DISPLAY_SIZE[0] / frame.get_width(),
        CAR_DISPLAY_SIZE[1] / frame.get_height(),
    )
    size = (
        max(1, round(frame.get_width() * scale)),
        max(1, round(frame.get_height() * scale)),
    )
    image = pygame.transform.scale(frame, size)
    _car_images[cache_key] = image
    return image


class TrafficVehicle(pygame.sprite.Sprite):
    def __init__(self, role, position, tilemap, variant=0, speed=60):
        super().__init__()
        self.role = role
        self.base_image = load_car_image(role, variant)
        self.image = self.base_image
        self.rect = self.image.get_rect(center=position)
        self.hitbox = pygame.Rect(
            0,
            0,
            max(1, round(self.rect.width * 0.78)),
            max(1, round(self.rect.height * 0.58)),
        )
        self.hitbox.center = position
        self.position = pygame.Vector2(position)
        self.tilemap = tilemap
        self.speed = speed
        self.contact_cooldown = 0.0
        self.last_direction_x = -1
        self._keep_on_road()

    def update_traffic(self, dt, player_position=None):
        if self.role == "traffic":
            self.position.x -= self.speed * dt
            if self.position.x < -self.rect.width:
                self.position.x = self.tilemap.width + self.rect.width
        elif player_position is not None:
            offset = pygame.Vector2(player_position) - self.position
            distance = offset.length()
            if distance > 1:
                direction = offset / distance
                self.position += direction * min(distance, self.speed * dt)
                if direction.x:
                    self.last_direction_x = 1 if direction.x > 0 else -1

        self._keep_on_road()
        self.rect.center = round(self.position.x), round(self.position.y)
        self.hitbox.center = self.rect.center
        self.contact_cooldown = max(0.0, self.contact_cooldown - dt)
        self.image = (
            pygame.transform.flip(self.base_image, True, False)
            if self.last_direction_x > 0
            else self.base_image
        )

    def _keep_on_road(self):
        half_height = self.hitbox.height / 2
        self.position.y = max(
            ROAD_MARGIN + half_height,
            min(self.tilemap.height - ROAD_MARGIN - half_height, self.position.y),
        )


class TrafficManager:
    def __init__(self, tilemap, group, player):
        self.tilemap = tilemap
        self.group = group
        self.player = player
        self.vehicles = []
        self.player_speed = 0.0
        self.player_position = pygame.Vector2(player.pos)
        self.player_base_image = load_car_image("player")
        self.player.image = self.player_base_image
        self.player.rect = self.player.image.get_rect(center=self.player_position)
        self.player.hitbox = pygame.Rect(
            0,
            0,
            max(1, round(self.player.rect.width * 0.78)),
            max(1, round(self.player.rect.height * 0.58)),
        )
        self.player.hitbox.center = self.player.rect.center
        self.player.pos = pygame.Vector2(self.player.rect.center)
        self.end_marker = tilemap.get_object("Tutorial", "TrafficEnd")
        self.acceleration_active = False
        self.acceleration_sound = audio.load_sfx(
            "freesound_community-audi-v8-acceleration-sound-6067.mp3"
        )
        self._spawn_vehicles()

    def _spawn_vehicles(self):
        for spawn in self.tilemap.get_spawns():
            name = spawn["name"]
            position = (spawn["rect"].x, spawn["rect"].y)
            if name == "Car1":
                index = len(self.vehicles)
                vehicle = TrafficVehicle(
                    "traffic",
                    position,
                    self.tilemap,
                    variant=index,
                    speed=32 + (index % 4) * 8,
                )
            elif name == "EnemyCar":
                index = sum(vehicle.role == "enemy" for vehicle in self.vehicles)
                vehicle = TrafficVehicle(
                    "enemy",
                    position,
                    self.tilemap,
                    variant=index,
                    speed=ENEMY_CAR_SPEED,
                )
            else:
                continue

            self.vehicles.append(vehicle)
            self.group.add(
                vehicle,
                layer=self.tilemap.y_sort_layer(vehicle.hitbox.bottom),
            )

    @staticmethod
    def _pressed(keys, setting_key, arrow_key):
        return keys[setting_key] or keys[arrow_key]

    def update(self, dt):
        keys = pygame.key.get_pressed()
        acceleration_requested = (
            keys[pygame.K_a]
            and (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
        )
        if acceleration_requested and not self.acceleration_active:
            self.acceleration_sound.stop()
            self.acceleration_sound.play()
        self.acceleration_active = acceleration_requested

        horizontal = int(
            self._pressed(keys, pygame.K_d, pygame.K_RIGHT)
        ) - int(self._pressed(keys, pygame.K_a, pygame.K_LEFT))
        vertical = int(
            self._pressed(keys, pygame.K_s, pygame.K_DOWN)
        ) - int(self._pressed(keys, pygame.K_w, pygame.K_UP))
        direction = pygame.Vector2(horizontal, vertical)
        if direction.length_squared() > 1:
            direction = direction.normalize()

        speed = 250 if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 190
        if self.player.god_mode:
            speed *= self.player.god_mode_speed_multiplier
        self.player_position += direction * speed * dt
        half_width = self.player.hitbox.width / 2
        half_height = self.player.hitbox.height / 2
        self.player_position.x = max(
            half_width,
            min(self.tilemap.width - half_width, self.player_position.x),
        )
        self.player_position.y = max(
            ROAD_MARGIN + half_height,
            min(self.tilemap.height - ROAD_MARGIN - half_height, self.player_position.y),
        )
        self.player.pos = self.player_position.copy()
        self.player.rect.center = round(self.player_position.x), round(self.player_position.y)
        self.player.hitbox.center = self.player.rect.center
        self.player.image = (
            pygame.transform.flip(self.player_base_image, True, False)
            if horizontal > 0
            else self.player_base_image
        )

        for vehicle in self.vehicles:
            vehicle.update_traffic(
                dt,
                self.player_position if vehicle.role == "enemy" else None,
            )
            self.group.change_layer(
                vehicle,
                self.tilemap.y_sort_layer(vehicle.hitbox.bottom),
            )
            if (
                not self.player.god_mode
                and vehicle.hitbox.colliderect(self.player.hitbox)
            ):
                self.player.die()
                break

        if self.end_marker is None:
            return False
        return self.player_position.x <= self.end_marker.x + 36