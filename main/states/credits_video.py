from core import state_manager
from states.video_state import VideoState


class CreditsVideo(VideoState):
    def __init__(self):
        super().__init__("assets/videos/AgentZeroEnding.mp4", start_delay=5, can_skip=False)

    def on_finished(self):
        state_manager.pop_all()
        #game is done