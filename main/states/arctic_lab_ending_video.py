from core import state_manager
from states.final_mission_briefing_m import FinalMissionBriefingM
from states.video_state import VideoState


class ArcticLabEndingVideo(VideoState):
    def __init__(self):
        super().__init__("assets/videos/AntarcticaLabEnding.mp4", start_delay=0, hold_time=5)

    def on_finished(self):
        state_manager.replace(FinalMissionBriefingM())