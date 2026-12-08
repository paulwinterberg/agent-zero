from pathlib import Path

import pygame
import settings

from world.tilemap import TileMap

from settings import PLAYER_HITBOX_WIDTH, SPRINT_STAMINA_PERCENT_THRESHOLD, PLAYER_HITBOX_HEIGHT


class Player(pygame.sprite.Sprite):
    def __init__(self, pos=(0, 0), clothed=True):
        super().__init__()
        character_assets = (
            Path(__file__).resolve().parents[3] / "assets" / "character"
        )
        self.animation = PlayerAnimationManager(character_assets, clothed)
        self.image = self.animation.idle(pygame.math.Vector2(0, 1))
        self.rect = self.image.get_rect(midbottom=pos)

        self.hitbox = pygame.Rect(0, 0, PLAYER_HITBOX_WIDTH, PLAYER_HITBOX_HEIGHT)
        self.hitbox.midbottom = self.rect.midbottom
        self.pos = pygame.math.Vector2(self.hitbox.midbottom)

        # --- movement speeds ---
        self.walkspeed = settings.PLAYER_WALK_SPEED
        self.runspeed_base = settings.PLAYER_RUN_SPEED * .9
        self.runspeed_max = settings.PLAYER_RUN_SPEED
        self.runspeed = self.runspeed_base   # current sprint speed, ramps up over time
        self.runspeed_accel = 100            # units/sec^2 while sprinting
        self.runspeed_decel = 80             # units/sec^2 while not sprinting

        self.slidespeed = 250
        self.slidetime = 0.0
        self.slidecooldown = 0.0
        self.slide_dir = pygame.math.Vector2()
        self.slide_position_shift_pending = 0

        # --- stamina ---
        self.stamina_max = 100.0
        self.stamina = self.stamina_max
        self.stamina_drain_rate = 1.0   # per second while sprinting
        self.stamina_regen_rate = .5   # per second while not sprinting
        self.is_sprinting = False
        self.magic_powder_speed_boost_timer = 0.0

        # last facing direction, used so sliding has something to lock onto
        self.facing = pygame.math.Vector2(0, 1)

        self.stun_time = 0.0
        self.max_health = settings.PLAYER_HEALTH
        self.health = settings.PLAYER_HEALTH
        self.dead = False
        self.god_mode = False
        self.god_mode_speed_multiplier = 4

    def take_damage(self, dmg: float):
        if self.dead or self.god_mode: return
    
        self.health = max(0, self.health - dmg)
    
        if self.health == 0:
            self.die()
    
    def die(self):
        if self.dead: return

        self.dead = True

    def get_health_percent(self):
        return self.health / self.max_health

    def set_max_health(self, max_health):
        self.max_health = max_health
        self.health = min(self.health, self.max_health)

    def stun(self, amount_time: float = 2.0):
            self.stun_time = amount_time
    
    def is_stunned(self) -> bool:
        return self.stun_time > 0

    def get_stamina_percent(self):
        return self.stamina / self.stamina_max

    def activate_magic_powder_speed_boost(self, duration):
        self.magic_powder_speed_boost_timer = max(
            self.magic_powder_speed_boost_timer, duration
        )

    def goto(self, pos=(0, 0)):
        self.hitbox.midbottom = pos
        self.pos = pygame.math.Vector2(self.hitbox.midbottom)
        self.rect.midbottom = self.hitbox.midbottom

    def _get_input_dir(self, keys):
        dx = keys[settings.RIGHT] - keys[settings.LEFT]
        dy = keys[settings.BACKWARD] - keys[settings.FORWARD]
        return pygame.math.Vector2(dx, dy)

    def _update_timers(self, dt):
        self.slidetime = max(0.0, self.slidetime - dt)
        self.slidecooldown = max(0.0, self.slidecooldown - dt)
        self.magic_powder_speed_boost_timer = max(
            0.0, self.magic_powder_speed_boost_timer - dt
        )

        if self.stun_time > 0:
            self.stun_time = max(0, self.stun_time - dt)

    def _try_start_slide(self, keys, move_dir):
        can_slide = (
            keys[settings.SPRINT]
            and keys[settings.SLIDE]
            and self.slidecooldown == 0
            and self.slidetime == 0
        )
        if can_slide:
            self.slidetime = settings.SLIDETIME
            self.slidecooldown = settings.SLIDECOOLDOWN
            # lock the slide to current facing so releasing/changing keys mid-slide
            # doesn't let you steer it like normal movement
            self.slide_dir = move_dir if move_dir.length_squared() > 0 else self.facing
            return True
        return False

    def _resolve_speed_and_stamina(self, keys, dt):
        """Returns the speed (units/sec) to move at this frame."""
        speed_multiplier = (
            settings.MAGIC_POWDER_SPEED_BOOST_MULTIPLIER
            if self.magic_powder_speed_boost_timer > 0
            else 1
        )

        if self.slidetime > 0:
            if settings.STAMINA_ENABLED:
                self.stamina = min(
                    self.stamina_max, self.stamina + self.stamina_regen_rate * dt
                )
            else:
                self.stamina = self.stamina_max
            self.is_sprinting = False
            return self.slidespeed * speed_multiplier

        wants_sprint = keys[settings.SPRINT]

        if self.is_sprinting:
            # Already sprinting: keep going until stamina actually hits 0.
            can_continue = not settings.STAMINA_ENABLED or self.stamina > 0
        else:
            # Not sprinting yet: need to clear the threshold to start.
            can_continue = (
                not settings.STAMINA_ENABLED
                or self.get_stamina_percent() > SPRINT_STAMINA_PERCENT_THRESHOLD
            )

        self.is_sprinting = wants_sprint and can_continue

        if self.is_sprinting:
            if settings.STAMINA_ENABLED:
                self.stamina = max(0.0, self.stamina - self.stamina_drain_rate * dt)
            else:
                self.stamina = self.stamina_max
            self.runspeed = min(self.runspeed_max, self.runspeed + self.runspeed_accel * dt)
            return self.runspeed * speed_multiplier
        else:
            if settings.STAMINA_ENABLED:
                self.stamina = min(
                    self.stamina_max, self.stamina + self.stamina_regen_rate * dt
                )
            else:
                self.stamina = self.stamina_max
            self.runspeed = max(self.runspeed_base, self.runspeed - self.runspeed_decel * dt)
            return self.walkspeed * speed_multiplier

    def _move_and_collide(self, motion, tilemap: TileMap):
        if self.god_mode:
            self.pos += motion
            self.hitbox.midbottom = (round(self.pos.x), round(self.pos.y))
            return

        # horizontal
        self.pos.x += motion.x
        self.hitbox.x = round(self.pos.x - self.hitbox.width / 2)
        for r in tilemap.collision_rects:
            if self.hitbox.colliderect(r):
                if motion.x > 0:
                    self.hitbox.right = r.left
                elif motion.x < 0:
                    self.hitbox.left = r.right
                self.pos.x = self.hitbox.x + self.hitbox.width / 2

        # vertical
        self.pos.y += motion.y
        self.hitbox.y = round(self.pos.y - self.hitbox.height)
        for r in tilemap.collision_rects:
            if self.hitbox.colliderect(r):
                if motion.y > 0:
                    self.hitbox.bottom = r.top
                elif motion.y < 0:
                    self.hitbox.top = r.bottom
                self.pos.y = self.hitbox.bottom

    def update(self, dt, tilemap: TileMap):
        self._update_timers(dt)

        keys = pygame.key.get_pressed()
        move_dir = self._get_input_dir(keys)
        if move_dir.length_squared() > 0:
            move_dir = move_dir.normalize()
            self.facing = move_dir

        slide_started = self._try_start_slide(keys, move_dir)
        if slide_started:
            if abs(self.slide_dir.y) >= abs(self.slide_dir.x):
                self.slide_position_shift_pending = (
                    -15 if self.slide_dir.y < 0 else 15
                )
            else:
                self.slide_position_shift_pending = 0
        speed = self._resolve_speed_and_stamina(keys, dt)
        if self.god_mode:
            speed *= self.god_mode_speed_multiplier

        direction = self.slide_dir if self.slidetime > 0 else move_dir
        motion = direction * speed * dt

        previous_pos = self.pos.copy()
        self._move_and_collide(motion, tilemap)
        slide_image = self.animation.sliding(
            dt, self.slide_dir, self.slidetime > 0, slide_started
        )
        if (
            self.slide_position_shift_pending
            and self.animation.slide_direction is None
        ):
            self._move_and_collide(
                pygame.math.Vector2(0, self.slide_position_shift_pending),
                tilemap,
            )
            self.slide_position_shift_pending = 0
        if slide_image is not None:
            self.image = slide_image
        elif self.pos != previous_pos:
            self.image = self.animation.moving(dt, direction, self.is_sprinting)
        else:
            self.image = self.animation.idle(self.facing)

        # Keep pos, hitbox and rect all in sync (midbottom of hitbox)
        self.hitbox.midbottom = (round(self.pos.x), round(self.pos.y))
        self.rect.size = self.image.get_size()
        self.rect.midbottom = (
            self.hitbox.midbottom[0],
            self.hitbox.midbottom[1] + self.animation.slide_offset_y,
        )

###################################################################
class PlayerAnimationManager:
    FRAME_SIZE = (32, 64)

    def __init__(self, character_assets, clothed):
        outfit = "clothed" if clothed else "not"
        self.running_sheets = self._load_sheets(
            character_assets / "running" / outfit, "running", 5
        )
        self.walking_sheets = self._load_sheets(
            character_assets / "walking" / outfit, "walking", 4
        )
        self.sliding_sheets = self._load_sheets(
            character_assets / "sliding" / outfit, "sliding", 5
        )

        self.idle_frames = {
            "right": self.running_sheets[0][5],
            "left": self.running_sheets[0][0],
            "front": self.running_sheets[0][3],
            "back": self.running_sheets[0][8],
        }
        self.run_boxes = {
            "left": (2, 3),
            "right": (7, 8),
            "front": (5,),
            "back": (10,),
        }
        self.walk_boxes = {
            "left": (2,),
            "right": (4,),
            "front": (6,),
            "back": (8,),
        }
        self.slide_boxes = {
            "left": (2, 3),
            "front": (5,),
            "right": (7, 8),
            "back": (9,),
        }
        self.run_sequences = {
            direction: (
                self._make_wide_sequence(self.running_sheets, boxes)
                if len(boxes) == 2
                else self._make_sequence(self.running_sheets, boxes)
            )
            for direction, boxes in self.run_boxes.items()
        }
        self.walk_sequences = {
            direction: self._make_sequence(
                (
                    self.walking_sheets[:4]
                    if direction in ("front", "back")
                    else self.walking_sheets
                ),
                (box,),
            )
            for direction, (box,) in self.walk_boxes.items()
        }
        self.slide_sequences = {
            direction: (
                self._make_wide_sequence(self.sliding_sheets, boxes)
                if len(boxes) == 2
                else self._make_sequence(self.sliding_sheets, boxes)
            )
            for direction, boxes in self.slide_boxes.items()
        }

        self.frame_index = 0
        self.animation_timer = 0.0
        self.current_animation = None
        self.slide_direction = None
        self.slide_frame_index = 0
        self.slide_timer = 0.0
        self.slide_exit_started = False
        self.slide_offset_y = 0

    @classmethod
    def _load_sheets(cls, directory, prefix, columns):
        sheet_paths = sorted(directory.glob(f"{prefix}_*.png"))
        if not sheet_paths:
            raise FileNotFoundError(f"No {prefix} sprite sheets found in {directory}")

        sheet_frames = []
        frame_width, frame_height = cls.FRAME_SIZE
        for sheet_path in sheet_paths:
            sheet = pygame.image.load(str(sheet_path))
            if (
                sheet.get_width() % frame_width
                or sheet.get_height() % frame_height
                or sheet.get_width() // frame_width != columns
            ):
                raise ValueError(
                    f"{sheet_path} must contain {columns} columns of "
                    f"{frame_width}x{frame_height} frames"
                )

            rows = sheet.get_height() // frame_height
            frames = []
            for row in range(rows):
                for column in range(columns):
                    box = pygame.Rect(
                        column * frame_width,
                        row * frame_height,
                        frame_width,
                        frame_height,
                    )
                    frames.append(sheet.subsurface(box).copy())
            sheet_frames.append(frames)
        return sheet_frames

    @staticmethod
    def _make_sequence(sheets, boxes):
        return [
            sheet[box - 1] for sheet in sheets for box in boxes
        ]

    @classmethod
    def _make_wide_sequence(cls, sheets, boxes):
        frame_width, frame_height = cls.FRAME_SIZE
        sequence = []
        for sheet in sheets:
            frame = pygame.Surface(
                (frame_width * len(boxes), frame_height), pygame.SRCALPHA
            )
            for index, box in enumerate(boxes):
                frame.blit(sheet[box - 1], (index * frame_width, 0))
            bounds = frame.get_bounding_rect()
            if bounds.width:
                centered = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
                offset_x = (frame_width * len(boxes) - bounds.width) // 2 - bounds.x
                centered.blit(frame, (offset_x, 0))
                frame = centered
            sequence.append(frame)
        return sequence

    @staticmethod
    def _direction_key(direction):
        if abs(direction.x) > abs(direction.y):
            return "right" if direction.x > 0 else "left"
        return "front" if direction.y > 0 else "back"

    def moving(self, dt, direction, is_sprinting):
        direction_key = self._direction_key(direction)
        if is_sprinting:
            sequence = self.run_sequences[direction_key]
            frame_duration = 1 / 12
            animation_key = ("running", direction_key)
        else:
            sequence = self.walk_sequences[direction_key]
            frame_rate = 8 if direction_key in ("front", "back") else 9
            frame_duration = 1 / frame_rate
            animation_key = ("walking", direction_key)

        if animation_key != self.current_animation:
            self.current_animation = animation_key
            self.frame_index = 0
            self.animation_timer = 0.0
        self.animation_timer += dt
        while self.animation_timer >= frame_duration:
            self.animation_timer -= frame_duration
            self.frame_index = (self.frame_index + 1) % len(sequence)

        return sequence[self.frame_index]

    def sliding(self, dt, direction, is_sliding, started):
        if started:
            self.slide_direction = self._direction_key(direction)
            self.slide_frame_index = 0
            self.slide_timer = 0.0
            self.slide_exit_started = False
            self.current_animation = ("sliding", self.slide_direction)

        if self.slide_direction is None:
            self.slide_offset_y = 0
            return None

        sequence = self.slide_sequences[self.slide_direction]
        frame_rate = {
            "left": 10,
            "right": 10,
            "front": 10,
            "back": 8,
        }[self.slide_direction]
        frame_duration = 1 / frame_rate

        if is_sliding:
            if self.slide_frame_index < 2:
                self.slide_timer += dt
                while (
                    self.slide_timer >= frame_duration
                    and self.slide_frame_index < 2
                ):
                    self.slide_timer -= frame_duration
                    self.slide_frame_index += 1
                if self.slide_frame_index == 2:
                    self.slide_timer = 0.0
            self._update_slide_offset()
            return sequence[self.slide_frame_index]

        if not self.slide_exit_started:
            self.slide_exit_started = True
            self.slide_frame_index = 3
            self.slide_timer = 0.0
            self._update_slide_offset()
            return sequence[self.slide_frame_index]

        self.slide_timer += dt
        while self.slide_timer >= frame_duration:
            self.slide_timer -= frame_duration
            if self.slide_frame_index < 4:
                self.slide_frame_index += 1
            else:
                self.slide_direction = None
                self.current_animation = None
                self.slide_offset_y = 0
                return None
        self._update_slide_offset()
        return sequence[self.slide_frame_index]

    def _update_slide_offset(self):
        offsets = {1: 18, 2: 25, 3: 18}
        self.slide_offset_y = (
            offsets.get(self.slide_frame_index, 0)
            if self.slide_direction == "front"
            else 0
        )

    def idle(self, direction):
        direction_key = self._direction_key(direction)
        self.current_animation = None
        self.frame_index = 0
        self.animation_timer = 0.0
        return self.idle_frames[direction_key]
