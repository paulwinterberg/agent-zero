import pygame

#settings
DISPLAY_CAPTION = "Agent Zero"

#tiled
TILED_OBJECTS_LAYER_NAME = "Objects"
TILED_SPAWNS_LAYER_NAME = "Spawns"

#keybinds
FORWARD = pygame.K_w
BACKWARD = pygame.K_s
LEFT = pygame.K_a
RIGHT = pygame.K_d
SPRINT = pygame.K_LSHIFT
SLIDE = pygame.K_LCTRL
INTERACT = pygame.K_f
TOOL_PICKUP = pygame.K_e
TOOL_RELOAD = pygame.K_r
TOOL_DROP = pygame.K_q
WEAPON_WHEEL_TOGGLE = pygame.K_TAB
INVENTORY_SLOT_KEYS = (
    pygame.K_1,
    pygame.K_2,
    pygame.K_3,
    pygame.K_4,
    pygame.K_5,
)
AMMO_MAGAZINE_HUD_ENABLED = True

#tools
WEAPON_WHEEL_SLOTS = 5

PISTOL_DAMAGE = 50
PISTOL_COOLDOWN = 0.5
PISTOL_BULLET_SPEED = 600
PISTOL_MAX_AMMO = 12

TASER_STUN_TIME = 5.0
TASER_DAMAGE = 5
TASER_COOLDOWN = 2
TASER_MAX_AMMO = 5

#player
PLAYER_WALK_SPEED = 50
PLAYER_RUN_SPEED = 100

#enemies
ENEMY_PLAYER_SPOT_TIME = 3.0
ENEMY_PLAYER_LOST_TIMEOUT = 10
ENEMY_VISION_RADIUS = 300 #pixels
ENEMY_DEFAULT_SPEED = 50 #pixels/sec
ENEMY_DEFAULT_TOOL = "Pistol"
ENEMY_DEFAULT_FIRE_COOLDOWN = 1.0

DIFFICULTY = "normal"
DIFFICULTY_PRESETS = {
    "easy": {"player_health": 1000.0, "enemy_aim_accuracy": 0.5},
    "normal": {"player_health": 500.0, "enemy_aim_accuracy": 0.75},
    "hard": {"player_health": 200.0, "enemy_aim_accuracy": 1.0},
}
PLAYER_HEALTH = 500.0
ENEMY_AIM_ACCURACY = 0.5


def set_difficulty(difficulty):
    if difficulty not in DIFFICULTY_PRESETS:
        raise ValueError(
            f"Unknown difficulty {difficulty!r}; choose one of "
            f"{', '.join(DIFFICULTY_PRESETS)}"
        )

    global DIFFICULTY, PLAYER_HEALTH, ENEMY_AIM_ACCURACY
    DIFFICULTY = difficulty
    PLAYER_HEALTH = DIFFICULTY_PRESETS[difficulty]["player_health"]
    ENEMY_AIM_ACCURACY = DIFFICULTY_PRESETS[difficulty]["enemy_aim_accuracy"]

ENEMY_DEFAULT_HEALTH = 150.0

#hitboxes
PLAYER_HITBOX_HEIGHT = 8
PLAYER_HITBOX_WIDTH = 20
ENEMY_HITBOX_HEIGHT = 32

#sliding & sprinting
SLIDETIME = .5
SLIDECOOLDOWN = 3
STAMINA_ENABLED = False
SPRINT_STAMINA_PERCENT_THRESHOLD = 0.3
MAGIC_POWDER_SPEED_BOOST_DURATION = 5.0
MAGIC_POWDER_SPEED_BOOST_MULTIPLIER = 2

#paths
SFX_PATH = "assets/sfx"
MUSIC_PATH = "assets/music"
FONTS_PATH = "assets/fonts"
LEVELS_PATH = "assets/levels"
UI_PATH = "assets/ui"

#tilemap settings
CAMERA_RENDER_SCALE = 2
TILED_TALL_OBJECT_TILE_THRESHOLD = 2
TILED_OBJECT_OCCLUSION_ALPHA = 100 # / 255
TILED_OCCLUSION_FADE_SPEED = 600