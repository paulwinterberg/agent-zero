from core import state_manager
from states.final_mission_briefing_q import FinalMissionBriefingQ
from states.video_state import VideoState


class FinalMissionBriefingM(VideoState):
    def __init__(self):
        super().__init__("assets/videos/FinalMissionBriefing.mp4", start_delay=5)

    def on_finished(self):
        state_manager.replace(FinalMissionBriefingQ())