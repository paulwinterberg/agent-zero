from core import state_manager
from world.tools.pistol import Pistol
from world.tools.ak47 import AK47
from states.get_hired_intro_video import GetHiredIntroVideo
from states.gameplay import Gameplay
from states.video_state import VideoState


class FinalMissionConvoX0(VideoState):
    def __init__(self):
        super().__init__("assets/videos/ZeroAndXConvo.mp4", start_delay=0, hold_time=5)

    def on_finished(self):
        state_manager.replace(Gameplay(level="hq_lobby", tools=[AK47(), Pistol()]))