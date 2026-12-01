from core import state_manager
from states.gameplay import Gameplay
from states.video_state import VideoState


class IntroVideo(VideoState):
    def __init__(
        self,
        path="assets/videos/intro.mp4",
        on_complete=None,
        hold_time=10,
    ):
        super().__init__(path, hold_time=hold_time)
        self.on_complete = on_complete

    def on_finished(self):
        if self.on_complete is not None:
            self.on_complete()
        else:
            state_manager.replace(Gameplay(level="tutorial"))
