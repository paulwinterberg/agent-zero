from pygame import Vector2

import core.state_manager as state_manager
import core.game_data as game_data

from core import renderer, audio, hints
from states.final_mission_convo_x_0 import FinalMissionConvoX0
from world.tools.ak47 import AK47
from world.tools.healing import Healing
from world.tools.munition import Munition
from world.tools.pistol import Pistol
from states.final_mission_briefing_q import FinalMissionBriefingQ
from states.reception_intro_video import ReceptionIntroVideo, GetHiredIntroVideo
from states.gameplay import Gameplay
from states.intro_video import IntroVideo

def start():
    renderer.init()
    audio.init_audio()
    
    if not game_data.load_game_data()["has_played"]:
        game_data.save_game_data({"has_played": True})
        state_manager.push(IntroVideo())
    else:
        #state_manager.push(Gameplay(level="containership"))
        state_manager.push(FinalMissionConvoX0())
        

    renderer.start_loop(tick)

def tick(dt, events):
    if not hints._update(dt, events):
        state_manager.update(dt, events)
    state_manager.draw(renderer.screen, dt)