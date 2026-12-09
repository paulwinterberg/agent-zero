import math

import pygame
import pygame_gui
from states.arctic_lab_ending_video import ArcticLabEndingVideo
from states.final_mission_briefing_m import FinalMissionBriefingM
from states.arctic_lab_briefing_video import ArcticLabBriefingVideo
import settings
import core.state_manager as state_manager
from core import audio
from core import screen

from globals import globs
from core import levels
from core import hints
from entities.player.player import Player
from entities.traffic import TrafficManager
from states.game_state import GameState
from core.renderer import load_tilemap, render_world, get_ui_manager, get_ui_manager
from core.interactions import InteractionManager
from world.tools.tools import MissionToolManager
from world.tools.ak47 import AK47
from world.tools.pistol import Pistol
from world.interactibles.hint import Hint
from enemies.enemy_manager import EnemyManager

LEVEL_DISPLAY_NAMES = {
    "tutorial": "Tutorial",
    "containership": "Containership",
    "hq_lobby": "HQ Lobby",
    "testlevel": "Test Level",
    "antarctica": "Antarctica",
    "traffic": "Traffic",
    "bossbattle": "Boss Battle",
}


class Gameplay(GameState):
    LEVEL_OPTIONS = tuple(
        (
            level_name,
            LEVEL_DISPLAY_NAMES.get(
                level_name, level_name.replace("_", " ").title()
            ),
        )
        for level_name in levels.LEVELS
    )

    def __init__(self, initial_money=None, level="containership", tools: list = []):
        self.level_name = level
        self.player = Player(clothed=level != "tutorial")
        globs["player"] = self.player
        
        self.tilemap, self.group = load_tilemap("assets/levels/"+level+".tmx", self.player)
        self.interaction_manager = InteractionManager()
        self.interaction_manager.initialize_doors(self.tilemap)
        self.tool_manager = MissionToolManager(self.group, self.tilemap)
        self.tool_manager.money = (
            globs.get("money", 0) if initial_money is None else initial_money
        )
        globs["money"] = self.tool_manager.money
        self.enemy_manager = EnemyManager(
            self.tilemap,
            self.group,
            self.tool_manager,
        )
        self.traffic_manager = None
        
        self.level_meta = levels.LEVELS[level]
        self.ambience_sound = None
        self.boss_ending_started = False
        self.boss_ending_elapsed = 0
        self.traffic_ending_started = False
        self.antarctica_ending_started = False
        
        #load ambience sound if existing
        self.ambience_sound = None
        if self.level_meta.AMBIENCE:
            self.ambience_sound = audio.play_sfx(self.level_meta.AMBIENCE, loops=-1, fade_ms=1000)
        
        self.tilemap.zoom_to(0.85 if level == "traffic" else 4)
        
        spawnPoint = self.tilemap.get_object("Spawns", "PlayerSpawn")
        self.player.goto((spawnPoint.x, spawnPoint.y))
        if level == "traffic":
            self.traffic_manager = TrafficManager(
                self.tilemap,
                self.group,
                self.player,
            )

        self.tool_manager.spawn_tools_from_map()
        self.tool_manager.add_starting_tools(tools, self.player)

        self.stamina_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((20, 20), (200, 25)),
            manager=get_ui_manager(),
            object_id=pygame_gui.core.ObjectID(class_id="@stamina_bar")
        )
        self.health_bar = pygame_gui.elements.UIProgressBar(
            relative_rect=pygame.Rect((20, screen.get_screen_size()[1] - 45), (200 , 25)),
            manager=get_ui_manager(),
        )
        self.boss_health_bar = None
        self.boss_health_label = None
        if self.enemy_manager.boss is not None:
            screen_width = screen.get_screen_size()[0]
            self.boss_health_label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    (screen_width - 360) // 2, 18, 360, 28
                ),
                text="",
                manager=get_ui_manager(),
            )
            self.boss_health_bar = pygame_gui.elements.UIProgressBar(
                relative_rect=pygame.Rect(
                    (screen_width - 400) // 2, 48, 400, 24
                ),
                manager=get_ui_manager(),
            )
        screen_size = screen.get_screen_size()
        ammo_label_size = (300, 42)
        ammo_label_margin = 24
        self.ammo_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(
                (
                    max(0, round(screen_size.x) - ammo_label_size[0] - ammo_label_margin),
                    max(0, round(screen_size.y) - ammo_label_size[1] - ammo_label_margin),
                ),
                ammo_label_size,
            ),
            text="",
            manager=get_ui_manager(),
            object_id=pygame_gui.core.ObjectID(class_id="@ammo_label")
        )

        self.ammo_label.hide()
        self.interaction_feedback = ""
        self.interaction_feedback_timer = 0
        self.hint_active = False
        self.hint_image = pygame.image.load(
            "tiled/tilesets/Hint.png"
        ).convert_alpha()
        self.money_font = pygame.font.Font("assets/fonts/PixelifySans-Medium.ttf", 22)
        self.small_font = pygame.font.Font("assets/fonts/PixelifySans-Medium.ttf", 26)
        self.tutorial_trigger_radius = 48
        self.shown_tutorials = set()
        self.completion_started = False
        self.completion_elapsed = 0
        self.completion_rewarded = False
        self.pause_menu_active = False
        self.pause_page = "main"
        self.pause_menu_selected_index = 0
        self.pause_buttons = []
        self.shop_message = ""
        self.death_screen_active = False
        self.god_mode_key_presses = 0
        self.continue_button = pygame.Rect(0, 0, 0, 0)
        self.tutorial_points = {
            name: point
            for name in (*self.level_meta.MESSAGES, self.level_meta.COMPLETION_TUTORIAL_NAME)
            if (point := self.tilemap.get_object("Tutorial", name)) is not None
        }
        self.interaction_feedback_font = pygame.font.Font(
            "assets/fonts/PixelifySans-Medium.ttf", 22
        )
        self.dialogue_font = pygame.font.SysFont("serif", 25, italic=True)
        self.dialogue_speaker_font = pygame.font.SysFont("serif", 18, bold=True)
        self.dialogue_lines = self.level_meta.DIALOGUE
        self.dialogue_index = 0
        self.dialogue_active = bool(self.dialogue_lines)
        self.dialogue_phase = 1 if self.dialogue_active else None
        self.observed_boss_phase = (
            self.enemy_manager.boss.phase
            if self.enemy_manager.boss is not None
            else None
        )
        self._update_boss_hud()
        self.reload_hint_font = pygame.font.Font(
            "assets/fonts/PixelifySans-Medium.ttf", 20
        )
        self.ammo_counter_font = pygame.font.Font(
            "assets/fonts/PixelifySans-Medium.ttf", 24
        )

    def exit(self):
        globs["money"] = self.tool_manager.money
        if self.ambience_sound is not None:
            self.ambience_sound.stop()
        self.stamina_bar.kill()
        self.health_bar.kill()
        self.ammo_label.kill()
        if self.boss_health_bar is not None:
            self.boss_health_bar.kill()
        if self.boss_health_label is not None:
            self.boss_health_label.kill()
        
        if self.ambience_sound:
            self.ambience_sound.stop()
            self.ambience_sound = None
            
        audio.stop_all()
    
    def update(self, dt, events):
        if self.boss_ending_started:
            self.boss_ending_elapsed += dt
            if self.boss_ending_elapsed >= 0.75:
                state_manager.replace(
                    Gameplay(
                        initial_money=self.tool_manager.money,
                        level="hq_lobby",
                        tools=[AK47(), Pistol()],
                    )
                )
            return

        if self.dialogue_active:
            self._update_dialogue(events)
            return

        if self.player.dead:
            if not self.death_screen_active:
                self.death_screen_active = True
                self.pause_menu_active = False
                self.stamina_bar.hide()
                self.health_bar.hide()
                self.ammo_label.hide()
                if self.boss_health_bar is not None:
                    self.boss_health_bar.hide()
                if self.boss_health_label is not None:
                    self.boss_health_label.hide()
            self._update_death_screen(events)
            return

        if self.pause_menu_active:
            self._update_pause_menu(events)
            return

        if self.completion_started:
            self._update_completion(dt, events)
            return

        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.pause_menu_active = True
                self.pause_page = "main"
                self.pause_menu_selected_index = 0
                self._layout_pause_buttons(pygame.display.get_surface().get_size())
                return
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_i
                and not self.player.god_mode
            ):
                self.god_mode_key_presses += 1
                if self.god_mode_key_presses == 5:
                    self.player.god_mode = True
                    hints.display("God Mode activated", display_time=3)

        if self.hint_active:
            if any(
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_SPACE
                for event in events
            ):
                hint = self.interaction_manager.get_interactible_instance("Hint")
                if isinstance(hint, Hint):
                    hint.close()
                self.hint_active = False
            return

        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.pause_menu_active = True
                self.pause_menu_selected_index = 0
                self._layout_pause_buttons(pygame.display.get_surface().get_size())
                return

        self.interaction_feedback_timer = max(
            0, self.interaction_feedback_timer - dt
        )
        if self.interaction_feedback_timer == 0:
            self.interaction_feedback = ""

        self.enemy_manager.update(dt)
        if self.traffic_manager is None:
            self.player.update(dt, self.tilemap)
        elif self.traffic_manager.update(dt):
            self._start_traffic_ending()
            return

        if self._update_tutorial_feedback() or self.completion_started:
            return

        self.interaction_manager.update(dt, self.player, self.tilemap)

        self.stamina_bar.set_current_progress(self.player.get_stamina_percent() * 100.0)
        self.health_bar.set_current_progress(self.player.get_health_percent() * 100.0)
        
        self.tool_manager.update(dt, self.player)
        if self._check_boss_phase_dialogue():
            return
        if self._check_bossfight_cleared():
            self._start_bossfight_ending()
            return
        if self.level_name == "antarctica" and any(
            scientist.tased for scientist in self.enemy_manager.characters
        ):
            self._start_antarctica_ending()
            return
        self._update_ammo_label()
        self._update_boss_hud()
        
        self.tilemap.teleport_player_from_out_of_bounds(self.player)
        
        for event in events:
            held_tool = self.tool_manager.current_tool
            handled = self.tool_manager.handle_event(event, self.player)
            if (
                event.type == pygame.KEYDOWN
                and event.key == settings.TOOL_PICKUP
                and self.tool_manager.nearby_tools
            ):
                pickup = self.tool_manager.nearby_tools[0]
                if handled:
                    self.interaction_feedback = f"Picked up {pickup.name}."
                elif len(self.tool_manager.inventory) >= self.tool_manager.max_inventory_slots:
                    self.interaction_feedback = "Inventory full."
                elif getattr(pickup, "refill_tool_name", None):
                    self.interaction_feedback = (
                        f"Equip {pickup.refill_tool_name} to collect this."
                    )
                else:
                    self.interaction_feedback = f"Can't pick up {pickup.name} right now."
                self.interaction_feedback_timer = 2
            if (
                event.type == pygame.KEYDOWN
                and event.key == settings.TOOL_RELOAD
                and held_tool
                and getattr(held_tool, "reload_item_name", None)
                and getattr(held_tool, "amount", 0)
                < getattr(held_tool, "max_amount", getattr(held_tool, "amount", 0))
                and not handled
            ):
                self.interaction_feedback = "No ammo"
                self.interaction_feedback_timer = 2
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_SPACE
                and self._is_hint_nearby()
            ):
                self.interaction_manager.try_interact()
                hint = self.interaction_manager.get_interactible_instance("Hint")
                self.hint_active = isinstance(hint, Hint) and hint.opened
            elif (
                event.type == pygame.KEYDOWN
                and event.key == settings.INTERACT
                and not self._is_hint_nearby()
            ):
                held_tool = self.tool_manager.current_tool
                self.interaction_manager.try_interact(held_tool)
                if self.interaction_manager.feedback_message:
                    self.interaction_feedback = (
                        self.interaction_manager.feedback_message
                    )
                    self.interaction_feedback_timer = 2

    def _update_boss_hud(self):
        boss = self.enemy_manager.boss
        if (
            boss is None
            or self.boss_health_bar is None
            or self.boss_health_label is None
        ):
            return

        if boss.dead or getattr(boss, "allied", False):
            self.boss_health_bar.hide()
            self.boss_health_label.hide()
            return

        self.boss_health_bar.show()
        self.boss_health_label.show()
        self.boss_health_bar.set_current_progress(
            boss.health / boss.max_health * 100.0
        )
        self.boss_health_label.set_text(
            f"Agent M - Phase {boss.phase} - "
            f"{int(boss.health)} / {int(boss.max_health)}"
        )

    def _check_bossfight_cleared(self):
        boss = self.enemy_manager.boss
        return (
            self.level_name == "bossbattle"
            and boss is not None
            and boss.dead
            and not self.boss_ending_started
            and all(
                enemy is boss or enemy.dead
                for enemy in self.enemy_manager.enemies
            )
        )

    def _start_bossfight_ending(self):
        self.boss_ending_started = True
        if self.ambience_sound is not None:
            self.ambience_sound.stop()
        self.boss_ending_elapsed = 0

    def _start_traffic_ending(self):
        if self.traffic_ending_started:
            return
        self.traffic_ending_started = True
        if self.ambience_sound is not None:
            self.ambience_sound.stop()

        state_manager.replace(
            Gameplay(
                initial_money=self.tool_manager.money,
                level="bossbattle",
            )
        )

    def _start_antarctica_ending(self):
        if self.antarctica_ending_started:
            return
        self.antarctica_ending_started = True
        if self.ambience_sound is not None:
            self.ambience_sound.stop()

        state_manager.replace(
            ArcticLabEndingVideo()
        )

    def _complete_antarctica_mission(self):
        self._start_completion()

    def _is_hint_nearby(self):
        nearest = self.interaction_manager.get_nearest_interaction()
        return (
            nearest is not None
            and nearest["properties"].get("InteractibleClass") == "Hint"
        )

    def _is_tutorial_triggered(self, obj, player_position):
        width = getattr(obj, "width", 0) or 0
        height = getattr(obj, "height", 0) or 0
    
        # Rectangle object: trigger when the player's center is inside it
        if width > 0 and height > 0:
            rect = pygame.Rect(obj.x, obj.y, width, height)
            return rect.collidepoint(player_position)
    
        # Point object: trigger when the player is within the trigger radius
        return player_position.distance_to((obj.x, obj.y)) <= self.tutorial_trigger_radius

    def _update_tutorial_feedback(self):
        player_position = pygame.Vector2(self.player.rect.center)
        for name, area in self.tutorial_points.items():
            if name in self.shown_tutorials:
                continue
            if not self._is_tutorial_triggered(area, player_position):
                continue

            self.shown_tutorials.add(name)
            if name == self.level_meta.COMPLETION_TUTORIAL_NAME:
                self.completion_started = True
                self.interaction_feedback_timer = 0
                return True
            self.interaction_feedback = ""
            self.interaction_feedback_timer = 0
            hints.display(self.level_meta.MESSAGES[name], should_pause_game=True)
            return True
        return False

    def _start_completion(self):
        if self.completion_started:
            return
        self.completion_started = True
        self.completion_elapsed = 0
        self.completion_rewarded = False
        self.interaction_feedback_timer = 0

    def _update_completion(self, dt, events):
        self.completion_elapsed += dt
        if (
            self.completion_elapsed >=self.level_meta.COMPLETION_FADE_DURATION
            and not self.completion_rewarded
        ):
            self.tool_manager.money += self.level_meta.COMPLETION_REWARD
            self.completion_rewarded = True

        if (
            self.completion_elapsed
            >= self.level_meta.COMPLETION_FADE_DURATION
            + self.level_meta.COMPLETION_MESSAGE_DURATION
            and any(
                event.type == pygame.KEYDOWN
                and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
                for event in events
            )
        ):
            #TODO this is very hacky...
            if self.level_name == "containership":
                state_manager.replace(ArcticLabBriefingVideo())
            elif self.level_name == "antarctica":
                state_manager.replace(FinalMissionBriefingM())
            elif self.level_name == "traffic":
                state_manager.replace(
                    Gameplay(
                        initial_money=self.tool_manager.money,
                        level="bossbattle",
                    )
                )
            else:
                state_manager.replace(
                    Gameplay(initial_money=self.tool_manager.money, level=self.level_name)
                )
    
    def draw(self, screen, dt):
        render_world(
            0 if self.hint_active else dt,
            self.tilemap,
            self.group,
            self.player,
        )
        self._draw_money_counter(screen)
        self._draw_reload_hint(screen)
        self._draw_ammo_magazine(screen)
        if self.tool_manager.weapon_wheel_open:
            self._draw_weapon_wheel(screen)
        if self.pause_menu_active:
            self._draw_pause_menu(screen)
        if self.completion_started:
            self._draw_completion(screen)
        if self.death_screen_active:
            self._draw_death_screen(screen)
        if self.hint_active:
            self._draw_hint(screen)
        elif (
            not hints._is_active()
            and not self.pause_menu_active
            and not self.completion_started
        ):
            prompt_rect = self._draw_interaction_prompt(screen)
            if self.interaction_feedback_timer > 0:
                feedback_bottom = (
                    prompt_rect.top - 8
                    if prompt_rect is not None
                    else screen.get_height() - 32
                )
                self._draw_interaction_feedback(screen, feedback_bottom)
        elif self._is_hint_nearby() and not self.tutorial_active:
            self._draw_hint_prompt(screen)
        if self.dialogue_active:
            self._draw_dialogue(screen)
        if self.boss_ending_started:
            screen.fill((0, 0, 0))

    def _update_dialogue(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
            ):
                if self.dialogue_index + 1 < len(self.dialogue_lines):
                    self.dialogue_index += 1
                else:
                    self.dialogue_active = False
                    completed_phase = self.dialogue_phase
                    self.dialogue_phase = None
                    if completed_phase == 4:
                        self.enemy_manager.respawn_map_enemies()
                return

    def _check_boss_phase_dialogue(self):
        boss = self.enemy_manager.boss
        if boss is None:
            return False

        phase = 4 if boss.dead else boss.phase
        if phase == self.observed_boss_phase:
            return False

        self.observed_boss_phase = phase
        dialogue = self.level_meta.PHASE_DIALOGUES.get(phase, ())
        if not dialogue:
            return False

        self.dialogue_lines = dialogue
        self.dialogue_index = 0
        self.dialogue_active = True
        self.dialogue_phase = phase
        self._update_boss_hud()
        return True

    def _draw_dialogue(self, screen):
        speaker, message = self.dialogue_lines[self.dialogue_index]
        panel_height = min(190, max(130, screen.get_height() // 3))
        panel_top = screen.get_height() - panel_height
        panel = pygame.Surface((screen.get_width(), panel_height), pygame.SRCALPHA)
        panel.fill((5, 7, 11, 225))
        screen.blit(panel, (0, panel_top))

        portrait = None
        if speaker == "AGENT M" and self.enemy_manager.boss is not None:
            portrait = self.enemy_manager.boss.image
        portrait_width = 0
        if portrait is not None:
            portrait_height = panel_height + 36
            portrait_width = round(
                portrait.get_width() * portrait_height / portrait.get_height()
            )
            portrait = pygame.transform.scale(
                portrait, (portrait_width, portrait_height)
            )
            screen.blit(
                portrait,
                portrait.get_rect(bottomright=(screen.get_width() - 24, screen.get_height())),
            )

        left = 48
        right = screen.get_width() - 48 - portrait_width
        speaker_text = self.dialogue_speaker_font.render(
            speaker, True, (190, 195, 205)
        )
        screen.blit(speaker_text, (left, panel_top + 15))

        max_text_width = max(1, right - left)
        lines = []
        current_line = ""
        for word in message.split():
            candidate = f"{current_line} {word}".strip()
            if (
                current_line
                and self.dialogue_font.size(candidate)[0] > max_text_width
            ):
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)

        line_height = self.dialogue_font.get_linesize()
        for index, line in enumerate(lines):
            rendered_line = self.dialogue_font.render(
                line, True, (248, 246, 244)
            )
            screen.blit(rendered_line, (left, panel_top + 43 + index * line_height))

        rule_y = screen.get_height() - 26
        pygame.draw.line(screen, (205, 205, 205), (42, rule_y), (screen.get_width() - 42, rule_y), 2)
        for x in (42, screen.get_width() - 42):
            pygame.draw.polygon(
                screen,
                (220, 220, 220),
                ((x, rule_y - 8), (x + 8, rule_y), (x, rule_y + 8), (x - 8, rule_y)),
            )
        center = screen.get_width() // 2
        pygame.draw.polygon(
            screen,
            (220, 220, 220),
            ((center - 8, rule_y - 4), (center + 8, rule_y - 4), (center, rule_y + 6)),
        )

    def _update_pause_menu(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if (
                    self.pause_page == "settings"
                    and self.pause_menu_selected_index == 0
                    and event.key in (pygame.K_LEFT, pygame.K_a)
                ):
                    self._change_difficulty(-1)
                elif (
                    self.pause_page == "settings"
                    and self.pause_menu_selected_index == 0
                    and event.key in (pygame.K_RIGHT, pygame.K_d)
                ):
                    self._change_difficulty(1)
                elif (
                    self.pause_page == "settings"
                    and event.key in (pygame.K_LEFT, pygame.K_a)
                ):
                    audio.set_master_volume(audio.master_volume - 0.1)
                elif (
                    self.pause_page == "settings"
                    and event.key in (pygame.K_RIGHT, pygame.K_d)
                ):
                    audio.set_master_volume(audio.master_volume + 0.1)
                elif event.key in (pygame.K_UP, pygame.K_w):
                    self.pause_menu_selected_index = (self.pause_menu_selected_index - 1) % len(self.pause_buttons)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.pause_menu_selected_index = (self.pause_menu_selected_index + 1) % len(self.pause_buttons)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._activate_pause_option(self.pause_menu_selected_index)
                elif event.key == pygame.K_ESCAPE:
                    if self.pause_page == "main":
                        self.pause_menu_active = False
                    else:
                        self.pause_page = "main"
                        self.pause_menu_selected_index = 0
                        self._layout_pause_buttons(pygame.display.get_surface().get_size())
            elif event.type == pygame.MOUSEMOTION:
                for index, rect in enumerate(self.pause_buttons):
                    if rect.collidepoint(event.pos):
                        self.pause_menu_selected_index = index
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for index, rect in enumerate(self.pause_buttons):
                    if rect.collidepoint(event.pos):
                        self._activate_pause_option(index)
                        break

    def _layout_pause_buttons(self, screen_size):
        width, height = screen_size
        button_width = min(420, width - 80)
        labels = self._pause_labels()
        spacing = min(76, (height - 120) / max(1, len(labels) - 1))
        button_height = min(56, spacing - 8)
        x = (width - button_width) // 2
        start_y = max(30, (height - (len(labels) - 1) * spacing - button_height) / 2)
        if self.pause_page == "settings":
            start_y = min(220, height * 0.35)
            spacing = min(76, (height - start_y - 40) / max(1, len(labels) - 1))
            button_height = min(56, spacing - 8)
        self.pause_buttons = [
            pygame.Rect(x, round(start_y + offset * spacing), button_width, button_height)
            for offset in range(len(labels))
        ]

    def _activate_pause_option(self, index):
        if self.pause_page == "main":
            if index == 0:
                self.pause_menu_active = False
            elif index == 1:
                self.pause_page = "shop"
                self.pause_menu_selected_index = 0
            elif index == 2:
                self.pause_page = "settings"
                self.pause_menu_selected_index = 0
            elif index == 3:
                self.pause_page = "levels"
                self.pause_menu_selected_index = 0
            elif index == 4:
                state_manager.replace(
                    Gameplay(
                        initial_money=self.tool_manager.money,
                        level=self.level_name,
                    )
                )
        elif self.pause_page == "shop":
            if index == 0:
                success = self.tool_manager.purchase_ammo()
                self.shop_message = (
                    "Ammo purchased." if success
                    else "Not enough coins or inventory space."
                )
            elif index in (1, 2, 3):
                from world.tools.pistol import Pistol

                if index == 1:
                    weapon = Pistol(self.player.rect.center)
                    cost = 400
                elif index == 2:
                    weapon = Pistol(
                        self.player.rect.center,
                        name="Pistol+",
                        shot_cooldown=settings.PISTOL_COOLDOWN / 2,
                    )
                    cost = 1000
                else:
                    weapon = Pistol(
                        self.player.rect.center,
                        name="Pistol+max",
                        max_ammo=25,
                        shot_cooldown=settings.PISTOL_COOLDOWN / 2,
                    )
                    cost = 5000
                success = self.tool_manager.purchase_weapon(self.player, weapon, cost)
                self.shop_message = (
                    f"{weapon.name} purchased." if success
                    else "Not enough coins or inventory space."
                )
            elif index in (4, 5, 6, 7):
                if index == 4:
                    from world.tools.healing import Healing

                    success = self.tool_manager.purchase_stackable_tool(
                        Healing((0, 0)), 150
                    )
                    name = "Healing"
                elif index == 5:
                    from world.tools.magic_powder import MagicPowder

                    success = self.tool_manager.purchase_stackable_tool(
                        MagicPowder((0, 0)), 400
                    )
                    name = "Magic Powder"
                elif index == 6:
                    success = self.tool_manager.purchase_energy()
                    name = "Energy"
                else:
                    from world.tools.smoke_bomb import SmokeBomb

                    success = self.tool_manager.purchase_stackable_tool(
                        SmokeBomb((0, 0)), 200
                    )
                    name = "Smoke Bomb"
                self.shop_message = (
                    f"{name} purchased." if success
                    else "Not enough coins, inventory space, or stack space."
                )
            else:
                self.pause_page = "main"
                self.pause_menu_selected_index = 0
        elif self.pause_page == "levels":
            if index < len(self.LEVEL_OPTIONS):
                level_key, _ = self.LEVEL_OPTIONS[index]
                state_manager.replace(
                    Gameplay(
                        initial_money=self.tool_manager.money,
                        level=level_key,
                    )
                )
            else:
                self.pause_page = "main"
                self.pause_menu_selected_index = 0
        elif self.pause_page == "settings" and index == 0:
            self._change_difficulty(1)
        elif self.pause_page == "settings" and index == 1:
            audio.set_master_volume(audio.master_volume - 0.1)
        elif self.pause_page == "settings" and index == 2:
            audio.set_master_volume(audio.master_volume + 0.1)
        else:
            self.pause_page = "main"
            self.pause_menu_selected_index = 0

        self._layout_pause_buttons(pygame.display.get_surface().get_size())

    def _change_difficulty(self, direction):
        difficulties = tuple(settings.DIFFICULTY_PRESETS)
        current_index = difficulties.index(settings.DIFFICULTY)
        difficulty = difficulties[(current_index + direction) % len(difficulties)]
        settings.set_difficulty(difficulty)
        self.player.set_max_health(settings.PLAYER_HEALTH)

    def _pause_labels(self):
        if self.pause_page == "shop":
            return (
                "Ammo - 300 Coins",
                "Pistol - 400 Coins",
                "Pistol+ - 1000 Coins",
                "Pistol+max - 5000 Coins",
                "Healing - 150 Coins",
                "Magic Powder - 400 Coins",
                "Energy - 150 Coins",
                "Smoke Bomb - 200 Coins",
                "Back",
            )
        if self.pause_page == "levels":
            return tuple(label for _, label in self.LEVEL_OPTIONS) + ("Back",)
        if self.pause_page == "settings":
            return (
                f"Difficulty: {settings.DIFFICULTY.title()} (A/D)",
                "Volume -",
                "Volume +",
                "Back",
            )
        return ("Resume", "Shop", "Settings", "Levels", "Restart Level")

    def _draw_pause_menu(self, screen):
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        title_text = {
            "main": "Pause",
            "shop": "Shop",
            "settings": "Settings",
            "levels": "Select Level",
        }[
            self.pause_page
        ]
        title = self.interaction_feedback_font.render(title_text, True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(screen.get_width() // 2, 120)))

        if self.pause_page == "shop":
            money = self.money_font.render(
                f"Coins: {self.tool_manager.money}", True, (255, 219, 88)
            )
            screen.blit(money, money.get_rect(center=(screen.get_width() // 2, 165)))
        elif self.pause_page == "settings":
            difficulty = self.money_font.render(
                f"Health: {int(settings.PLAYER_HEALTH)}  |  Enemy accuracy: "
                f"{round(settings.ENEMY_AIM_ACCURACY * 100)}%",
                True,
                (255, 219, 88),
            )
            screen.blit(
                difficulty,
                difficulty.get_rect(center=(screen.get_width() // 2, 165)),
            )
            volume = self.money_font.render(
                f"Volume: {round(audio.master_volume * 100)}%",
                True,
                (255, 219, 88),
            )
            screen.blit(volume, volume.get_rect(center=(screen.get_width() // 2, 195)))

        for index, rect in enumerate(self.pause_buttons):
            selected = index == self.pause_menu_selected_index
            color = (230, 181, 76) if selected else (235, 235, 235)
            pygame.draw.rect(screen, (35, 40, 48, 220) if selected else (18, 22, 28, 220), rect, border_radius=6)
            pygame.draw.rect(screen, color, rect, 3 if selected else 1, border_radius=6)
            label = self.small_font.render(self._pause_labels()[index], True, color)
            screen.blit(label, label.get_rect(center=rect.center))
        if self.pause_page == "shop" and self.shop_message:
            message = self.interaction_feedback_font.render(
                self.shop_message, True, (255, 255, 255)
            )
            screen.blit(
                message,
                message.get_rect(
                    center=(screen.get_width() // 2, screen.get_height() - 55)
                ),
            )

    def _update_death_screen(self, events):
        screen = pygame.display.get_surface()
        self.continue_button = pygame.Rect(
            (screen.get_width() - 320) // 2,
            screen.get_height() // 2 + 60,
            320,
            60,
        )
        for event in events:
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                self._continue_after_death()
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.continue_button.collidepoint(event.pos)
            ):
                self._continue_after_death()

    def _continue_after_death(self):
        state_manager.replace(
            Gameplay(initial_money=self.tool_manager.money, level=self.level_name)
        )

    def _draw_death_screen(self, screen):
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 220))
        screen.blit(overlay, (0, 0))
        title = self.interaction_feedback_font.render(
            "You are dead", True, (255, 255, 255)
        )
        screen.blit(
            title,
            title.get_rect(
                center=(screen.get_width() // 2, screen.get_height() // 2 - 45)
            ),
        )
        pygame.draw.rect(screen, (35, 40, 48), self.continue_button, border_radius=6)
        pygame.draw.rect(
            screen, (230, 181, 76), self.continue_button, 2, border_radius=6
        )
        label = self.small_font.render("Continue", True, (255, 255, 255))
        screen.blit(label, label.get_rect(center=self.continue_button.center))

    def _draw_hint_prompt(self, screen):
        text = self.interaction_feedback_font.render(
            "Press SPACE to read.", True, (255, 255, 255)
        )
        for index, prompt in enumerate(prompts):
            rendered_prompt = self.interaction_feedback_font.render(
                prompt, True, (255, 255, 255)
            )
            text.blit(rendered_prompt, (0, index * line_height))

        padding = 16
        panel = pygame.Surface(
            (text.get_width() + padding * 2, text.get_height() + 16),
            pygame.SRCALPHA,
        )
        pygame.draw.rect(panel, (20, 25, 29, 225), panel.get_rect(), border_radius=5)
        pygame.draw.rect(panel, (95, 205, 145), panel.get_rect(), 2, border_radius=5)
        panel_rect = panel.get_rect(
            midbottom=(screen.get_width() // 2, screen.get_height() - 32)
        )
        screen.blit(panel, panel_rect)
        screen.blit(text, text.get_rect(center=panel_rect.center))
        
    def _draw_interaction_prompt(self, screen):
        prompts = []
        interaction = self.interaction_manager.get_nearest_interaction()
        if interaction is not None:
            is_hint = interaction["properties"].get("InteractibleClass") == "Hint"
            key = "ENTER" if is_hint else pygame.key.name(settings.INTERACT).upper()
            action = "to read" if is_hint else "to interact"
            prompts.append(f"Press [{key}] {action}")

        if self.tool_manager.nearby_tools and not self.tool_manager.weapon_wheel_open:
            tool = self.tool_manager.nearby_tools[0]
            key = pygame.key.name(settings.TOOL_PICKUP).upper()
            prompts.append(f"Press [{key}] to pick up {tool.name or 'item'}")

        if not prompts:
            return None

        line_height = self.interaction_feedback_font.get_linesize()
        text = pygame.Surface(
            (
                max(self.interaction_feedback_font.size(prompt)[0] for prompt in prompts),
                line_height * len(prompts),
            ),
            pygame.SRCALPHA,
        )
        for index, prompt in enumerate(prompts):
            rendered_prompt = self.interaction_feedback_font.render(
                prompt, True, (255, 255, 255)
            )
            text.blit(rendered_prompt, (0, index * line_height))

        padding = 16
        panel = pygame.Surface(
            (text.get_width() + padding * 2, text.get_height() + 16),
            pygame.SRCALPHA,
        )
        pygame.draw.rect(panel, (20, 25, 29, 225), panel.get_rect(), border_radius=5)
        pygame.draw.rect(panel, (95, 205, 145), panel.get_rect(), 2, border_radius=5)
        panel_rect = panel.get_rect(
            midbottom=(screen.get_width() // 2, screen.get_height() - 32)
        )
        screen.blit(panel, panel_rect)
        screen.blit(text, text.get_rect(center=panel_rect.center))
        return panel_rect

    def _draw_hint(self, screen):
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 225))
        screen.blit(overlay, (0, 0))

        max_width = max(1, screen.get_width() - 80)
        max_height = max(1, screen.get_height() - 150)
        scale = min(
            max_width / self.hint_image.get_width(),
            max_height / self.hint_image.get_height(),
        )
        image_size = (
            max(1, round(self.hint_image.get_width() * scale)),
            max(1, round(self.hint_image.get_height() * scale)),
        )
        image = pygame.transform.scale(self.hint_image, image_size)
        screen.blit(
            image,
            image.get_rect(
                center=(screen.get_width() // 2, screen.get_height() // 2 - 24)
            ),
        )

        instruction = self.interaction_feedback_font.render(
            "Press SPACE to continue", True, (255, 255, 255)
        )
        screen.blit(
            instruction,
            instruction.get_rect(
                center=(screen.get_width() // 2, screen.get_height() - 48)
            ),
        )

    def _draw_completion(self, screen):
        alpha = min(255, round(255 * self.completion_elapsed /self.level_meta.COMPLETION_FADE_DURATION))
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        screen.blit(overlay, (0, 0))

        if self.completion_elapsed >=self.level_meta.COMPLETION_FADE_DURATION:
            message = self.interaction_feedback_font.render(
                "Mission Accomplished...", True, (255, 255, 255)
            )
            reward = self.money_font.render(
                f"+{self.level_meta.COMPLETION_REWARD} Gold", True, (255, 219, 88)
            )
            screen.blit(message, message.get_rect(center=screen.get_rect().center))
            screen.blit(
                reward,
                reward.get_rect(
                    center=(screen.get_width() // 2, screen.get_height() // 2 + 48)
                ),
            )
            if self.completion_elapsed >= (
                self.level_meta.COMPLETION_FADE_DURATION
                + self.level_meta.COMPLETION_MESSAGE_DURATION
            ):
                prompt = self.small_font.render(
                    "Press ENTER to continue", True, (255, 255, 255)
                )
                screen.blit(
                    prompt,
                    prompt.get_rect(
                        center=(screen.get_width() // 2, screen.get_height() // 2 + 100)
                    ),
                )

    def _draw_money_counter(self, screen):
        money_text = self.money_font.render(f"$ {self.tool_manager.money}", True, (255, 219, 88))
        panel = pygame.Surface((money_text.get_width() + 24, money_text.get_height() + 14), pygame.SRCALPHA)
        pygame.draw.rect(panel, (20, 25, 29, 200), panel.get_rect(), border_radius=6)
        pygame.draw.rect(panel, (255, 219, 88), panel.get_rect(), 2, border_radius=6)
        panel_rect = panel.get_rect(topright=(screen.get_width() - 20, 20))
        screen.blit(panel, panel_rect)
        screen.blit(money_text, money_text.get_rect(center=panel_rect.center))

    def _draw_interaction_feedback(self, screen, bottom=None):
        max_text_width = max(1, min(900, screen.get_width() - 64))
        lines = []
        current_line = ""
        for word in self.interaction_feedback.split():
            candidate = f"{current_line} {word}".strip()
            if (
                current_line
                and self.interaction_feedback_font.size(candidate)[0] > max_text_width
            ):
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)
        line_height = self.interaction_feedback_font.get_linesize()
        text = pygame.Surface(
            (
                max(self.interaction_feedback_font.size(line)[0] for line in lines),
                line_height * len(lines),
            ),
            pygame.SRCALPHA,
        )
        for index, line in enumerate(lines):
            rendered_line = self.interaction_feedback_font.render(
                line, True, (255, 255, 255)
            )
            text.blit(rendered_line, (0, index * line_height))

        padding = 18
        panel = pygame.Surface(
            (text.get_width() + padding * 2, text.get_height() + 16),
            pygame.SRCALPHA,
        )
        pygame.draw.rect(
            panel, (20, 25, 29, 225), panel.get_rect(), border_radius=5
        )
        if "locked" in self.interaction_feedback.casefold():
            accent = (240, 180, 75)
        elif self.interaction_feedback == "No ammo" or "full" in self.interaction_feedback.casefold():
            accent = (220, 85, 85)
        else:
            accent = (95, 205, 145)
        pygame.draw.rect(panel, accent, panel.get_rect(), 2, border_radius=5)
        panel_rect = panel.get_rect(
            midbottom=(
                screen.get_width() // 2,
                screen.get_height() - 32 if bottom is None else bottom,
            )
        )
        screen.blit(panel, panel_rect)
        screen.blit(text, text.get_rect(center=panel_rect.center))

    def _draw_reload_hint(self, screen):
        held_tool = self.tool_manager.current_tool
        if not held_tool or not getattr(held_tool, "reload_item_name", None):
            return

        key = pygame.key.name(settings.TOOL_RELOAD).upper()
        text = self.reload_hint_font.render(
            f"{key} to reload", True, (255, 255, 255)
        )
        padding = 10
        panel = pygame.Surface(
            (text.get_width() + padding * 2, text.get_height() + padding),
            pygame.SRCALPHA,
        )
        pygame.draw.rect(
            panel, (20, 25, 29, 225), panel.get_rect(), border_radius=5
        )
        pygame.draw.rect(
            panel, (95, 205, 145), panel.get_rect(), 2, border_radius=5
        )
        panel_rect = panel.get_rect(
            bottomright=(screen.get_width() - 24, screen.get_height() - 72)
        )
        screen.blit(panel, panel_rect)
        screen.blit(text, text.get_rect(center=panel_rect.center))

    def _update_ammo_label(self):
        held_tool = self.tool_manager.current_tool
        if held_tool and getattr(held_tool, "reload_item_name", None) == "Ammo":
            if settings.AMMO_MAGAZINE_HUD_ENABLED:
                self.ammo_label.hide()
            else:
                self.ammo_label.set_text(f"{held_tool.amount} Bullets")
                self.ammo_label.show()
        elif held_tool and held_tool.name == "Taser":
            self.ammo_label.set_text(f"{held_tool.amount} Energy")
            self.ammo_label.show()
        else:
            self.ammo_label.hide()

    def _draw_ammo_magazine(self, screen):
        held_tool = self.tool_manager.current_tool
        if (
            not settings.AMMO_MAGAZINE_HUD_ENABLED
            or self.death_screen_active
            or not held_tool
            or getattr(held_tool, "reload_item_name", None) != "Ammo"
        ):
            return

        capacity = max(1, int(getattr(held_tool, "max_amount", held_tool.amount)))
        amount = max(0, min(int(held_tool.amount), capacity))
        magazine = pygame.Surface((136, 48), pygame.SRCALPHA)
        outline = [
            (3, 3), (96, 3), (96, 9), (132, 9),
            (132, 39), (96, 39), (96, 45), (3, 45),
        ]
        pygame.draw.polygon(magazine, (28, 34, 37, 235), outline)
        pygame.draw.polygon(magazine, (190, 198, 190), outline, 2)

        window = pygame.Rect(10, 10, 78, 28)
        pygame.draw.rect(magazine, (12, 17, 18), window)
        fill_width = round((window.width - 2) * amount / capacity)
        if fill_width:
            fill = pygame.Rect(window.x + 1, window.y + 1, fill_width, window.height - 2)
            fill_color = (
                (96, 174, 112)
                if amount / capacity > 0.25
                else (205, 112, 62)
            )
            pygame.draw.rect(magazine, fill_color, fill)

        for segment in range(1, 10):
            x = window.x + round((window.width - 1) * segment / 10)
            pygame.draw.line(
                magazine,
                (26, 34, 31),
                (x, window.y + 1),
                (x, window.bottom - 2),
            )

        text_color = (245, 240, 216)
        count = self.ammo_counter_font.render(str(amount), False, text_color)
        count_rect = count.get_rect(center=window.center)
        shadow = self.ammo_counter_font.render(str(amount), False, (8, 10, 10))
        magazine.blit(shadow, count_rect.move(1, 1))
        magazine.blit(count, count_rect)
        magazine_rect = magazine.get_rect(
            bottomright=(screen.get_width() - 24, screen.get_height() - 24)
        )
        screen.blit(magazine, magazine_rect)

    def _draw_weapon_wheel(self, screen):
        center = pygame.Vector2(screen.get_rect().center)
        radius = 125
        slot_radius = 34
        font = pygame.font.Font(None, 18)
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 90))
        screen.blit(overlay, (0, 0))

        for slot in range(self.tool_manager.max_inventory_slots):
            angle = slot * (2 * math.pi / self.tool_manager.max_inventory_slots)
            position = center + pygame.Vector2(0, -radius).rotate(
                -math.degrees(angle)
            )
            active = slot == self.tool_manager.selected_slot
            color = (80, 180, 110) if active else (55, 60, 70)
            pygame.draw.circle(screen, color, position, slot_radius)
            pygame.draw.circle(screen, (220, 225, 230), position, slot_radius, 2)

            if slot < len(self.tool_manager.inventory):
                tool = self.tool_manager.inventory[slot]
                name = font.render(tool.name or "Tool", True, (255, 255, 255))
                name_rect = name.get_rect(center=(position.x, position.y + 48))
                screen.blit(name, name_rect)
                count = font.render(str(tool.amount), True, (255, 230, 120))
                screen.blit(count, count.get_rect(center=position))

        