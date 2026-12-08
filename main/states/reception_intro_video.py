from core import state_manager
from states.video_state import VideoState


class ReceptionIntroVideo(VideoState):
    def __init__(self):
        super().__init__("assets/videos/AgentZeroReceptionScene.mp4", start_delay=5)

    def on_finished(self):
        from states.get_hired_intro_video import GetHiredIntroVideo
        state_manager.replace(GetHiredIntroVideo())