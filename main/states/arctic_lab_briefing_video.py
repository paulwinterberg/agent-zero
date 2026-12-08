from core import state_manager
from states.gameplay import Gameplay
from states.video_state import VideoState


class ArcticLabBriefingVideo(VideoState):
    def __init__(self):
        super().__init__("assets/videos/AgentZeroAfterContainershipBriefing.mp4", start_delay=7)

    def on_finished(self):
        state_manager.replace(Gameplay(level="antarctica"))