import math
from pathlib import Path

import pygame
import settings


TOOL_TEXTURE_REGIONS = {
    "pistol": pygame.Rect(34, 8, 27, 15),
    "taser": pygame.Rect(1, 8, 27, 15),
    "bullet": pygame.Rect(77, 13, 5, 3),
    "munition": pygame.Rect(8, 41, 17, 14),
    "smoke_bomb": pygame.Rect(75, 39, 10, 16),
    "magic_powder": pygame.Rect(43, 72, 10, 15),
    "energy": pygame.Rect(8, 74, 17, 12),
}
TOOL_TEXTURE_ALIASES = {
    "pistole": "pistol",
    "energy": "energy",
    "smokebomb": "smoke_bomb",
}


def load_tool_texture(tool_name, size=None):
    """Load a named tool texture cropped from the tool sprite sheet."""
    normalized = tool_name.strip().lower().replace(" ", "_").replace("-", "_")
    normalized = TOOL_TEXTURE_ALIASES.get(normalized, normalized)
    region = TOOL_TEXTURE_REGIONS.get(normalized)
    if region is None:
        return None

    root_dir = Path(__file__).resolve().parents[3]
    sheet_path = root_dir / "tiled" / "tilesets" / "pixil-frame-0.png"
    sheet = pygame.image.load(sheet_path).convert_alpha()
    texture = sheet.subsurface(region).copy()
    if size is not None:
        scale = min(size[0] / texture.get_width(), size[1] / texture.get_height())
        scaled_size = (
            max(1, round(texture.get_width() * scale)),
            max(1, round(texture.get_height() * scale)),
        )
        texture = pygame.transform.scale(texture, scaled_size)
        canvas = pygame.Surface(size, pygame.SRCALPHA)
        canvas.blit(texture, texture.get_rect(center=canvas.get_rect().center))
        texture = canvas
    return texture


class Tools:
    """Basisklasse für Mission-Tools."""

    def __init__(self):
        self.name = None
        self.anzahl = 1
        self.stackable = False
        self.amount = 1
        self.consumable = False
        self.keep_when_empty = False
        self.can_fire = False
        self.shot_cooldown = 0.0
        self.shot_cooldown_remaining = 0.0
        self.state = None
        self.collected = False
        self.equipped = False
        self.held_sprite = None
        self.aim_held_sprite = False
        self.is_enemy = False

    def on_interact(self):
        if self.collected or (self.amount <= 0 and not self.keep_when_empty):
            return False

        self.collected = True
        self.equipped = True
        self.state = "equipped"
        self.sprite.kill()
        return True

    def consume(self):
        """Verbraucht eine Ladung und entfernt das Tool bei amount null."""
        if self.amount <= 0:
            return False

        self.amount -= 1
        if self.amount == 0:
            if self.keep_when_empty:
                self.state = "empty"
                return True

            self.state = "consumed"
            self.collected = False
            self.equipped = False
            if self.held_sprite:
                self.held_sprite.kill()
                self.held_sprite = None
            self.sprite.kill()
        return True

    def drop(self, position):
        self.collected = False
        self.equipped = False
        self.state = "ready"
        self.is_enemy = False
        if self.stackable:
            count = getattr(self, "anzahl", getattr(self, "amount", 1))
            self.anzahl = count
            self.amount = count
        if self.held_sprite:
            self.held_sprite.kill()
            self.held_sprite = None
        self.sprite.rect.center = position

    def create_held_sprite(self):
        width, height = self.sprite.image.get_size()
        scale = min(16 / width, 16 / height)
        held_size = (max(1, round(width * scale)), max(1, round(height * scale)))
        self.held_sprite = pygame.sprite.Sprite()
        self.held_sprite.image = pygame.transform.scale(self.sprite.image, held_size)
        self.held_sprite.base_image = self.held_sprite.image.copy()
        self.held_sprite.rect = self.held_sprite.image.get_rect()
        return self.held_sprite


class MissionToolManager:
    """Verwaltet Mission-Tools, Inventar, Eingaben und Projektile."""

    def __init__(self, sprite_group, tilemap, interaction_range=24):
        self.tools = []
        self.inventory = []
        self.money = 0
        self.sprite_group = sprite_group
        self.tilemap = tilemap
        self.interaction_range = interaction_range
        self.interaction_cooldown = 0
        self.interaction_cooldown_time = 0.3
        self.nearby_tools = []
        self.max_inventory_slots = settings.WEAPON_WHEEL_SLOTS
        self.selected_slot = 0
        self.active_slot = 0
        self.weapon_wheel_open = False

    @property
    def current_tool(self):
        if not self.inventory or self.active_slot >= len(self.inventory):
            return None
        return self.inventory[self.active_slot]

    def add_tool(self, tool):
        """Fügt ein Tool mit passender Tiefensortierung zur Welt hinzu."""
        if tool not in self.tools:
            self.tools.append(tool)
        self.sprite_group.add(
            tool.sprite,
            layer=self.tilemap.y_sort_layer(tool.sprite.rect.bottom),
        )

    def add_starting_tools(self, tools, player):
        if len(tools) > self.max_inventory_slots:
            raise ValueError(
                f"Starting tools exceed the {self.max_inventory_slots} inventory slots"
            )
        for tool in tools:
            if not isinstance(tool, Tools):
                raise TypeError("Starting tools must be Tools instances")
            if tool.collected or (tool.amount <= 0 and not tool.keep_when_empty):
                raise ValueError(f"Starting tool {tool.name!r} cannot be collected")

        for tool in tools:
            if tool not in self.tools:
                self.tools.append(tool)
            tool.on_interact()
            self.inventory.append(tool)
        if tools:
            self.set_active_slot(0, player)

    def spawn_tools_from_map(self):
        from world.tools.ak47 import AK47
        from world.tools.magic_powder import MagicPowder
        from world.tools.money import Money
        from world.tools.pistol import Pistol
        from world.tools.taser import Taser
        from world.tools.key import Key
        from world.tools.smoke_bomb import SmokeBomb
        from world.tools.munition import Munition
        from world.tools.energy import Energy
        from world.tools.healing import Healing
        """Create mission tools at the named Toolspawn points from Tiled."""

        tool_types = {
            "pistol": Pistol,
            "pistol+": lambda position: Pistol(
                position,
                name="Pistol+",
                shot_cooldown=settings.PISTOL_COOLDOWN / 2,
            ),
            "pistol+max": lambda position: Pistol(
                position,
                name="Pistol+max",
                max_ammo=25,
                shot_cooldown=settings.PISTOL_COOLDOWN / 2,
            ),
            "ak47": AK47,
            "taser": Taser,
            "key": Key,
            "smokebomb": SmokeBomb,
            "munition": Munition,
            "energy": Energy,
            "healing": Healing,
            "magicpowder": MagicPowder,
            "money": Money,
        }
        for spawn in self.tilemap.get_tool_spawns():
            tool_name = spawn["name"].strip().casefold()
            normalized_name = tool_name.replace(" ", "").replace("_", "").replace("-", "")
            tool_type = tool_types.get(tool_name, tool_types.get(normalized_name))
            if tool_type is None:
                raise ValueError(f"Unknown tool spawn name in Tiled: {spawn['name']!r}")

            tool = tool_type(spawn["position"])
            for k in spawn["props"]:
                setattr(tool, k, spawn["props"][k])
            if normalized_name == "blueblock":
                tool.name = "Blue Block"
                tool.sprite.image.fill((40, 100, 255))
            self.add_tool(tool)


    def add_projectile(self, projectile, owner=None):
        projectile.owner = owner
        self.sprite_group.add(
            projectile.sprite,
            layer=self.tilemap.y_sort_layer(projectile.sprite.rect.bottom),
        )

    def add_demo_tools(self, player):
        """Platziert die aktuell verfügbaren Mission-Tools im Testlevel."""
        from world.tools.pistol import Pistol
        from world.tools.red_block import RedBlock
        from world.tools.taser import Taser
        from world.tools.key import Key
        from world.tools.smoke_bomb import SmokeBomb
        from world.tools.munition import Munition
        from world.tools.energy import Energy
        from world.tools.magic_powder import MagicPowder
        from world.tools.money import Money

        tool_types = {
            "pistol": Pistol,
            "taser": Taser,
            "key": Key,
            "schlüssel": Key,
            "smokebomb": SmokeBomb,
            "munition": Munition,
            "energy": Energy,
            "magicpowder": MagicPowder,
            "money": Money,
        }
        for spawn in self.tilemap.get_tool_spawns():
            tool_name = spawn["name"].strip().casefold()
            normalized_name = tool_name.replace(" ", "").replace("_", "").replace("-", "")
            tool_type = tool_types.get(tool_name, tool_types.get(normalized_name))
            if tool_type is None:
                raise ValueError(f"Unknown tool spawn name in Tiled: {spawn['name']!r}")

            tool = tool_type(spawn["position"])
            if normalized_name == "blueblock":
                tool.name = "Blue Block"
                tool.sprite.image.fill((40, 100, 255))
            self.add_tool(tool)

    def update(self, dt, player):
        self.interaction_cooldown = max(0, self.interaction_cooldown - dt)
        for tool in self.tools:
            tool.shot_cooldown_remaining = max(
                0.0, tool.shot_cooldown_remaining - dt
            )
        tool = self.current_tool
        if (
            not self.weapon_wheel_open
            and tool
            and getattr(tool, "automatic_fire", False)
            and pygame.mouse.get_pressed()[0]
        ):
            self.use_primary(player, self._get_mouse_target(player, pygame.mouse.get_pos()))
        self.update_projectiles(dt)
        if self.weapon_wheel_open:
            self.select_slot_at(pygame.mouse.get_pos())
        self.update_held_visual(player)
        player_center = pygame.Vector2(player.rect.center)
        self.nearby_tools = [
            tool for tool in self.tools
            if not tool.collected
            and player_center.distance_to(tool.sprite.rect.center) <= self.interaction_range
            and self._has_line_of_sight(player_center, tool.sprite.rect.center)
        ]
        self.nearby_tools.sort(
            key=lambda tool: player_center.distance_to(tool.sprite.rect.center)
        )

    def _has_line_of_sight(self, start, end):
        start = pygame.Vector2(start)
        end = pygame.Vector2(end)
        start_point = (round(start.x), round(start.y))
        end_point = (round(end.x), round(end.y))
        return not any(
            collision.clipline(start_point, end_point)
            for collision in self.tilemap.collision_rects
        )

    def _get_mouse_target(self, player, screen_position):
        map_layer = getattr(self.sprite_group, "_map_layer", None)
        screen = pygame.display.get_surface()
        screen_center = pygame.Vector2(screen.get_rect().center) if screen else pygame.Vector2()
        zoom = map_layer.zoom if map_layer else 1
        mouse_delta = (pygame.Vector2(screen_position) - screen_center) / zoom
        return pygame.Vector2(player.rect.center) + mouse_delta

    def handle_event(self, event, player):
        if event.type == pygame.KEYDOWN and event.key == settings.WEAPON_WHEEL_TOGGLE:
            self.weapon_wheel_open = True
            return True
        if event.type == pygame.KEYUP and event.key == settings.WEAPON_WHEEL_TOGGLE:
            self.weapon_wheel_open = False
            self.set_active_slot(self.selected_slot, player)
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key in settings.INVENTORY_SLOT_KEYS
        ):
            slot = settings.INVENTORY_SLOT_KEYS.index(event.key)
            if slot < len(self.inventory):
                self.weapon_wheel_open = False
                self.set_active_slot(slot, player)
                return True
        if self.weapon_wheel_open:
            if event.type == pygame.MOUSEMOTION:
                self.select_slot_at(event.pos)
            elif event.type == pygame.MOUSEWHEEL:
                self.cycle_selected_slot(event.y)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                self.select_slot_at(event.pos)
                self.weapon_wheel_open = False
                self.set_active_slot(self.selected_slot, player)
            return False
        if event.type == pygame.MOUSEWHEEL and event.y and self.inventory:
            self.cycle_selected_slot(event.y)
            self.set_active_slot(self.selected_slot, player)
            return True
        if event.type == pygame.KEYDOWN and event.key == settings.TOOL_DROP:
            return self.drop_current_tool(player)
        if event.type == pygame.KEYDOWN and event.key == settings.TOOL_RELOAD:
            return self.reload_current_tool()
        if event.type == pygame.KEYDOWN and event.key == settings.TOOL_PICKUP:
            return self.try_interact(player)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            target = self._get_mouse_target(player, event.pos)
            return self.use_primary(player, target)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            target = self._get_mouse_target(player, event.pos)
            return self.use_secondary(player, target)
        return False

    def drop_current_tool(self, player):
        """Legt das aktuell gehaltene Tool an der Spielerposition ab."""
        tool = self.current_tool
        if not tool:
            return False

        self.inventory.pop(self.active_slot)
        tool.drop(player.rect.center)
        self.add_tool(tool)
        self.active_slot = min(self.active_slot, max(0, len(self.inventory) - 1))
        self.selected_slot = self.active_slot
        if self.current_tool:
            self.add_held_visual(self.current_tool, player)
        return True

    def try_interact(self, player):
        if not self.nearby_tools or self.interaction_cooldown > 0:
            return False

        self.interaction_cooldown = self.interaction_cooldown_time
        tool = self.nearby_tools[0]
        if tool.name == "Money":
            if tool.on_interact():
                self.money += getattr(tool, "value", 100)
                return True
            return False
        if getattr(tool, "refill_tool_name", None):
            if tool.name in ("Ammo", "Energy"):
                return self.collect_reload_pickup(tool)
            return self.collect_refill(tool)
        if tool.stackable:
            stack = next(
                (
                    item for item in self.inventory
                    if item.stackable and item.name == tool.name
                ),
                None,
            )
            count = getattr(tool, "anzahl", getattr(tool, "amount", 1))
            tool.anzahl = count
            tool.amount = count
            if stack:
                room = stack.max_anzahl - stack.anzahl
                added = min(room, count)
                if added <= 0:
                    return False
                stack.anzahl += added
                stack.amount += added
                count -= added
                tool.anzahl = count
                tool.amount = count
                if count <= 0:
                    tool.collected = True
                    tool.equipped = False
                    tool.state = "collected"
                    if tool.held_sprite:
                        tool.held_sprite.kill()
                        tool.held_sprite = None
                    tool.sprite.kill()
                return True
        if len(self.inventory) >= self.max_inventory_slots:
            return False
        
        if tool.on_interact():
            tool.is_enemy = False
            slot = len(self.inventory)
            self.inventory.append(tool)
            self.set_active_slot(slot, player)
            return True
        else:
            return False

    def collect_refill(self, refill):
        """Nimmt ein Munitions- oder Energy-Pickup auf."""
        target = self.current_tool
        if not target or target.name != refill.refill_tool_name:
            return False

        if not target or not refill.on_interact():
            return False

        target.amount += refill.refill_amount
        return True

    def collect_ammo_pickup(self, pickup):
        """Nimmt Munition als Reserve-Stack ins Inventar auf."""
        return self.collect_reload_pickup(pickup)

    def purchase_ammo(self, cost=300):
        """Kauft 50 Schuss und lädt die aktuelle Pistole zuerst nach."""
        from world.tools.munition import Munition

        if self.money < cost:
            return False

        pickup = Munition((0, 0))
        reserve = next(
            (tool for tool in self.inventory if tool.name == pickup.name),
            None,
        )
        current = self.current_tool
        if current and getattr(current, "reload_item_name", None) == pickup.name:
            missing = current.max_amount - current.amount
            loaded = min(missing, pickup.refill_amount)
            remaining = pickup.refill_amount - loaded
            if (
                remaining
                and reserve is None
                and len(self.inventory) >= self.max_inventory_slots
            ):
                return False
            pickup.on_interact()
            current.amount += loaded
            if remaining:
                if reserve:
                    reserve.amount += remaining
                else:
                    pickup.amount = remaining
                    self.inventory.append(pickup)
        elif reserve:
            pickup.on_interact()
            reserve.amount += pickup.refill_amount
        elif len(self.inventory) < self.max_inventory_slots:
            pickup.on_interact()
            pickup.amount = pickup.refill_amount
            self.inventory.append(pickup)
        else:
            return False

        self.money -= cost
        return True

    def purchase_stackable_tool(self, tool, cost):
        if self.money < cost:
            return False

        stack = next(
            (
                item for item in self.inventory
                if item.stackable and item.name == tool.name
            ),
            None,
        )
        if stack:
            room = stack.max_anzahl - stack.anzahl
            if room <= 0:
                return False
            added = min(room, tool.anzahl)
            stack.anzahl += added
            stack.amount += added
        elif len(self.inventory) < self.max_inventory_slots:
            tool.on_interact()
            self.inventory.append(tool)
        else:
            return False

        self.money -= cost
        return True

    def purchase_energy(self, cost=150):
        from world.tools.energy import Energy

        if self.money < cost:
            return False

        if not self.collect_reload_pickup(Energy((0, 0))):
            return False

        self.money -= cost
        return True

    def purchase_weapon(self, player, weapon, cost):
        """Kauft eine Pistole und rüstet sie sofort aus."""
        if self.money < cost or len(self.inventory) >= self.max_inventory_slots:
            return False

        weapon.on_interact()
        self.inventory.append(weapon)
        self.money -= cost
        self.set_active_slot(len(self.inventory) - 1, player)
        return True

    def collect_reload_pickup(self, pickup):
        """Nimmt Munition oder Energy auf und lädt das passende Tool."""
        reserve = next(
            (tool for tool in self.inventory if tool.name == pickup.name),
            None,
        )

        current = self.current_tool
        if current and getattr(current, "reload_item_name", None) == pickup.name:
            missing = current.max_amount - current.amount
            loaded = min(missing, pickup.amount)
            remaining = pickup.amount - loaded
            if remaining and not reserve and len(self.inventory) >= self.max_inventory_slots:
                return False
            if not pickup.on_interact():
                return False

            current.amount += loaded
            if remaining:
                if reserve:
                    reserve.amount += remaining
                else:
                    pickup.amount = remaining
                    self.inventory.append(pickup)
            return True

        if reserve:
            reserve.amount += pickup.amount
            pickup.on_interact()
            return True

        if len(self.inventory) >= self.max_inventory_slots:
            return False
        if not pickup.on_interact():
            return False

        self.inventory.append(pickup)
        return True

    def reload_current_tool(self):
        """Lädt das gehaltene Tool aus einem passenden Reserve-Stack."""
        tool = self.current_tool
        if not tool or not getattr(tool, "reload_item_name", None):
            return False

        maximum = getattr(tool, "max_amount", tool.amount)
        missing = maximum - tool.amount
        if missing <= 0:
            return False

        reserve_index = next(
            (
                index for index, item in enumerate(self.inventory)
                if item.name == tool.reload_item_name and item.amount > 0
            ),
            None,
        )
        if reserve_index is None:
            return False

        reserve = self.inventory[reserve_index]
        loaded = min(missing, reserve.amount)
        tool.amount += loaded
        reserve.amount -= loaded
        if reserve.amount == 0:
            self.remove_inventory_slot(reserve_index)
        return True

    def remove_inventory_slot(self, slot):
        self.inventory.pop(slot)
        if not self.inventory:
            self.active_slot = 0
            self.selected_slot = 0
            return
        if slot < self.active_slot:
            self.active_slot -= 1
        self.active_slot = min(self.active_slot, len(self.inventory) - 1)
        self.selected_slot = self.active_slot

    def add_held_visual(self, tool, player):
        if tool.held_sprite:
            tool.held_sprite.kill()
        held_sprite = tool.create_held_sprite()
        self.sprite_group.add(
            held_sprite,
            layer=self.tilemap.y_sort_layer(player.rect.bottom),
        )
        self.update_held_visual(player)

    def set_active_slot(self, slot, player):
        if self.current_tool and self.current_tool.held_sprite:
            self.current_tool.held_sprite.kill()
            self.current_tool.held_sprite = None
        self.active_slot = max(0, min(slot, len(self.inventory) - 1))
        self.selected_slot = self.active_slot
        if self.current_tool:
            self.add_held_visual(self.current_tool, player)

    def select_slot_at(self, position):
        screen = pygame.display.get_surface()
        if not screen or not self.inventory:
            return

        center = pygame.Vector2(screen.get_rect().center)
        offset = pygame.Vector2(position) - center
        if offset.length_squared() < 35 ** 2:
            return

        cursor_angle = math.atan2(offset.y, offset.x)
        best_slot = None
        best_distance = math.inf
        for slot in range(min(self.max_inventory_slots, len(self.inventory))):
            slot_angle = -math.pi / 2 - slot * (math.pi * 2 / self.max_inventory_slots)
            angle_distance = abs(
                math.atan2(
                    math.sin(cursor_angle - slot_angle),
                    math.cos(cursor_angle - slot_angle),
                )
            )
            if angle_distance < best_distance:
                best_slot = slot
                best_distance = angle_distance

        if best_slot is not None:
            self.selected_slot = best_slot

    def cycle_selected_slot(self, direction):
        if not self.inventory:
            return

        step = -1 if direction > 0 else 1
        self.selected_slot = (self.selected_slot + step) % len(self.inventory)

    def update_held_visual(self, player):
        if self.current_tool and self.current_tool.held_sprite:
            held_sprite = self.current_tool.held_sprite
            direction = pygame.Vector2(1, 0)
            screen = pygame.display.get_surface()
            if screen:
                mouse_delta = pygame.Vector2(pygame.mouse.get_pos()) - pygame.Vector2(screen.get_rect().center)
                if mouse_delta.length_squared() > 0:
                    direction = mouse_delta.normalize()

            if self.current_tool.aim_held_sprite:
                angle = math.degrees(math.atan2(-direction.y, direction.x)) - 180
                held_sprite.image = pygame.transform.rotate(
                    held_sprite.base_image,
                    angle,
                )

            orbit_position = pygame.Vector2(player.rect.center) + direction * 18
            center = round(orbit_position.x), round(orbit_position.y)
            held_sprite.rect = held_sprite.image.get_rect(center=center)
            self.sprite_group.change_layer(
                held_sprite,
                self.tilemap.y_sort_layer(player.rect.bottom),
            )

    def use_primary(self, player, target):
        """Verwendet das aktuell ausgerüstete Tool mit Linksklick."""
        if (
            not self.current_tool
            or not hasattr(self.current_tool, "fire")
            or self.current_tool.amount <= 0
        ):
            return False

        tool = self.current_tool
        if tool.shot_cooldown_remaining > 0:
            return False

        projectile = tool.fire(
            player.rect.center,
            target,
            self.tilemap,
        )
        tool.shot_cooldown_remaining = tool.shot_cooldown
        self.add_projectile(projectile, player)
        if tool.consumable:
            tool.consume()
        if tool.amount <= 0 and not tool.keep_when_empty:
            self.inventory.pop(self.active_slot)
            self.active_slot = min(self.active_slot, max(0, len(self.inventory) - 1))
            self.selected_slot = self.active_slot
        return True

    def use_secondary(self, player, target):
        """Verwendet ein Tool mit Rechtsklick."""
        if (
            not self.current_tool
            or not getattr(self.current_tool, "secondary_use", False)
            or self.current_tool.amount <= 0
        ):
            return False

        tool = self.current_tool
        action = getattr(tool, "secondary_action", None)
        if action:
            if not action(player):
                return False
        elif hasattr(tool, "fire"):
            projectile = tool.fire(player.rect.center, target, self.tilemap)
            self.add_projectile(projectile, player)
        else:
            return False

        if tool.consumable:
            tool.consume()
            if tool.stackable:
                tool.anzahl = tool.amount
        if tool.amount <= 0 and not tool.keep_when_empty:
            self.remove_inventory_slot(self.active_slot)
        return True

    def update_projectiles(self, dt):
        """Bewegt Kugeln und entfernt abgelaufene Sprites."""
        enemies = [
            sprite
            for sprite in self.sprite_group.sprites()
            if callable(getattr(sprite, "take_damage", None))
        ]
        for sprite in list(self.sprite_group.sprites()):
            projectile = getattr(sprite, "projectile", None)
            if not projectile:
                continue
            if getattr(projectile, "damage", None) is not None:
                owner = getattr(projectile, "owner", None)
                targets = [
                    enemy
                    for enemy in enemies
                    if enemy is not owner
                    and (
                        not callable(getattr(enemy, "can_be_hit_by", None))
                        or enemy.can_be_hit_by(projectile)
                    )
                ]
                active = projectile.update(dt, targets)
            else:
                active = projectile.update(dt)
            if not active:
                effect = getattr(projectile, "on_expire", lambda: None)()
                sprite.kill()
                if effect:
                    self.sprite_group.add(
                        effect.sprite,
                        layer=self.tilemap.y_sort_layer(effect.sprite.rect.bottom),
                    )