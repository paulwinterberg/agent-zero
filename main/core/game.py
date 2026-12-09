from pygame import Vector2

import core.state_manager as state_manager
import core.game_data as game_data

from core import renderer, audio, hints
from globals import globs
from states.gameplay import Gameplay
from states.intro_video import IntroVideo

def start():
    renderer.init()
    audio.init_audio()
    globs["money"] = 0
    
    if not game_data.load_game_data()["has_played"]:
        game_data.save_game_data({"has_played": True})
        state_manager.push(IntroVideo())
    else:
        state_manager.push(Gameplay(level="tutorial"))
        

    renderer.start_loop(tick)

def tick(dt, events):
    if not hints._update(dt, events):
        state_manager.update(dt, events)
    state_manager.draw(renderer.screen, dt)