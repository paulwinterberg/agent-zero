from core import state_manager
from states.get_hired_intro_video import GetHiredIntroVideo
from states.gameplay import Gameplay
from states.video_state import VideoState


class FinalMissionBriefingQ(VideoState):
    def __init__(self):
        super().__init__("assets/videos/FinalBriefingWithQ.mp4", start_delay=5)

    def on_finished(self):
        state_manager.replace(GetHiredIntroVideo())