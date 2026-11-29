import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from enemies.perception import Perception
from states.gameplay import Gameplay


class AntarcticaEndAndAimTests(unittest.TestCase):
    def test_enemy_target_position_uses_player_hitbox(self):
        target = SimpleNamespace(
            rect=pygame.Rect(100, 50, 32, 64),
            hitbox=pygame.Rect(106, 108, 20, 8),
        )

        position = Perception(None).center_of(target)

        self.assertEqual(position, pygame.Vector2(target.hitbox.center))

    def test_tased_scientist_ending_plays_video_before_completion(self):
        gameplay = Gameplay.__new__(Gameplay)
        gameplay.antarctica_ending_started = False
        gameplay.ambience_sound = None
        gameplay.completion_started = False
        gameplay.completion_elapsed = 5
        gameplay.completion_rewarded = True
        gameplay.interaction_feedback_timer = 3

        with (
            patch("states.intro_video.IntroVideo") as intro_video,
            patch("core.state_manager.push") as push_state,
        ):
            gameplay._start_antarctica_ending()

            intro_video.assert_called_once_with(
                "assets/videos/AntarcticaLabEnding.mp4",
                on_complete=gameplay._complete_antarctica_mission,
            )
            push_state.assert_called_once_with(intro_video.return_value)
            self.assertTrue(gameplay.antarctica_ending_started)

            gameplay._start_antarctica_ending()
            intro_video.assert_called_once()

            intro_video.call_args.kwargs["on_complete"]()

        self.assertTrue(gameplay.completion_started)
        self.assertEqual(gameplay.completion_elapsed, 0)
        self.assertFalse(gameplay.completion_rewarded)
        self.assertEqual(gameplay.interaction_feedback_timer, 0)


if __name__ == "__main__":
    unittest.main()
