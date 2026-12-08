import math
import os
import tempfile

import pygame
from moviepy import VideoFileClip

from core import renderer
from states.game_state import GameState


class VideoState(GameState):
    """
    Base state that plays a video file, synced to its audio track.

    Args:
        path:            Path to the video file.
        hold_time:       Seconds to stay on this state after the video ends.
        hold_last_frame: Keep the last frame on screen during hold_time
                         (otherwise the screen goes black).
        start_delay:     Seconds of black screen before playback begins.

    Subclasses typically override:
        on_start()      - called once when the delay is over and playback begins
        on_video_end()  - called once, as soon as the last frame has been decoded
        on_finished()   - called once, `hold_time` seconds after the video ends
    """

    SKIP_HOLD_DURATION = 4.0

    def __init__(self, path: str, hold_time: float = 0.0, hold_last_frame: bool = False,
                 start_delay: float = 0.0, can_skip: bool = True):
        self.clip = VideoFileClip(path)
        self.fps = self.clip.fps
        self.duration = self.clip.duration
        self.has_audio = self.clip.audio is not None
        self.audio_path = None
        self.can_skip = can_skip

        self.start_delay = start_delay
        self.hold_last_frame = hold_last_frame
        self.end_time = self.duration + hold_time

        if self.has_audio:
            # unique temp file, so it can't collide with another run or leftover file
            fd, self.audio_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            self.clip.audio.write_audiofile(self.audio_path, fps=44100, logger=None)
            pygame.mixer.music.load(self.audio_path)

        self.frames = self.clip.iter_frames(fps=self.fps, dtype="uint8")
        self.frame_idx = -1
        self.frame_surf = None
        self.video_done = False
        self.finished = False

        self.started = False
        self.delay_elapsed = 0.0   # time spent waiting before playback
        self.elapsed = 0.0         # time since playback began
        self.skip_hold_elapsed = 0.0

    # ------------------------------------------------------------------ hooks

    def on_start(self):
        """Called once, when the start delay is over and playback begins."""

    def on_video_end(self):
        """Called once when the last frame has been decoded."""

    def on_finished(self):
        """Called once when elapsed time reaches duration + hold_time."""

    # --------------------------------------------------------------- internals

    def close(self):
        """Stop audio, release the file handle, delete the temp WAV. Safe to call twice."""
        if self.has_audio:
            pygame.mixer.music.stop()
            try:
                pygame.mixer.music.unload()  # releases the file (required on Windows), pygame 2.0+
            except AttributeError:
                pass
            self.has_audio = False

        if self.audio_path:
            try:
                os.remove(self.audio_path)
            except OSError:
                pass  # already gone or still locked; not worth crashing over
            self.audio_path = None

        if self.clip is not None:
            self.clip.close()
            self.clip = None

    def _video_time(self):
        if self.has_audio:
            pos = pygame.mixer.music.get_pos()
            if pos >= 0:
                return pos / 1000.0
        return self.elapsed

    def _scale_to_screen(self, frame):
        surf = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        tw, th = renderer.screen.get_size()
        vw, vh = surf.get_size()
        scale = min(tw / vw, th / vh)
        return pygame.transform.smoothscale(surf, (int(vw * scale), int(vh * scale)))

    def _advance_frames(self):
        target = int(self._video_time() * self.fps)
        last = None
        while self.frame_idx < target:
            try:
                last = next(self.frames)
            except StopIteration:
                self.video_done = True
                break
            self.frame_idx += 1

        if last is not None:
            self.frame_surf = self._scale_to_screen(last)

        if self.video_done:
            # audio has nothing left to play, so clean up early
            self.close()
            self.on_video_end()

    # ---------------------------------------------------------- GameState API

    def update(self, dt, events):
        if self.finished:
            return

        if not self.started:
            self.delay_elapsed += dt
            if self.delay_elapsed >= self.start_delay:
                self.started = True
                if self.has_audio:
                    pygame.mixer.music.play()
                self.on_start()
            return

        if not self.video_done and self.can_skip:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_RETURN] or keys[pygame.K_KP_ENTER] :
                self.skip_hold_elapsed = min(
                    self.SKIP_HOLD_DURATION,
                    self.skip_hold_elapsed + max(0.0, dt),
                )
                if self.skip_hold_elapsed >= self.SKIP_HOLD_DURATION:
                    self.finished = True
                    self.close()
                    self.on_finished()
                    return
            else:
                self.skip_hold_elapsed = 0.0
        else:
            self.skip_hold_elapsed = 0.0

        self.elapsed += dt

        if self.elapsed >= self.end_time:
            self.finished = True
            self.close()
            self.on_finished()
            return

        if not self.video_done:
            self._advance_frames()

    def draw(self, screen: pygame.Surface, dt):
        target = renderer.screen
        target.fill((0, 0, 0))

        show = self.frame_surf is not None and (not self.video_done or self.hold_last_frame)
        if show:
            tw, th = target.get_size()
            sw, sh = self.frame_surf.get_size()
            target.blit(self.frame_surf, ((tw - sw) // 2, (th - sh) // 2))

        if self.started and not self.video_done and not self.finished and self.can_skip:
            self._draw_skip_prompt(target)

        pygame.display.flip()

    def _draw_skip_prompt(self, screen: pygame.Surface):
        is_holding = self.skip_hold_elapsed > 0
        progress = min(1.0, self.skip_hold_elapsed / self.SKIP_HOLD_DURATION)
        panel_width = 58 if is_holding else 32
        panel_height = 28
        panel = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        pygame.draw.rect(
            panel, (12, 16, 22, 72), panel.get_rect(), border_radius=8
        )
        pygame.draw.rect(
            panel, (255, 255, 255, 68), panel.get_rect(), 1, border_radius=8
        )

        accent = (240, 180, 75)
        key_width, key_height = 22, 16
        key_x = panel_width - key_width - 4
        key_y = (panel_height - key_height) // 2
        key_face_y = key_y + (1 if is_holding else 0)
        shadow_rect = pygame.Rect(
            key_x, key_face_y + (1 if is_holding else 2), key_width, key_height
        )
        pygame.draw.rect(
            panel, (5, 8, 12, 150), shadow_rect, border_radius=4
        )

        key_rect = pygame.Rect(key_x, key_face_y, key_width, key_height)
        pygame.draw.rect(
            panel,
            (180, 132, 55, 235) if is_holding else (226, 232, 240, 225),
            key_rect,
            border_radius=4,
        )
        pygame.draw.rect(
            panel,
            (255, 220, 155, 150) if is_holding else (255, 255, 255, 100),
            key_rect,
            1,
            border_radius=4,
        )
        if progress:
            center = (14, panel_height // 2)
            radius = 9
            pygame.draw.circle(panel, (255, 255, 255, 50), center, radius, 2)
            points = []
            point_count = max(2, math.ceil(48 * progress))
            for index in range(point_count + 1):
                angle = -math.pi / 2 + 2 * math.pi * progress * index / point_count
                points.append(
                    (
                        round(center[0] + radius * math.cos(angle)),
                        round(center[1] + radius * math.sin(angle)),
                    )
                )
            pygame.draw.lines(panel, accent, False, points, 2)

        icon_color = (42, 34, 20) if is_holding else (47, 55, 66)
        center_x, center_y = key_rect.center
        pygame.draw.lines(
            panel,
            icon_color,
            False,
            [
                (center_x + 4, center_y - 4),
                (center_x + 4, center_y + 2),
                (center_x - 4, center_y + 2),
            ],
            2,
        )
        pygame.draw.polygon(
            panel,
            icon_color,
            [
                (center_x - 5, center_y + 2),
                (center_x - 2, center_y),
                (center_x - 2, center_y + 4),
            ],
        )

        margin = 16
        screen.blit(
            panel,
            (
                screen.get_width() - panel_width - margin,
                screen.get_height() - panel_height - margin,
            ),
        )