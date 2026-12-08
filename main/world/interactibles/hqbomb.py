from core import state_manager, game_data, time
from states.credits_video import CreditsVideo
from world.interactibles.interactible import Interactible


class HQBomb(Interactible):
    
    def __init__(self):
        super().__init__()

    def on_interact(self, tool):
        data = game_data.load_game_data()
        data["completed_levels"]["hq_lobby"] = True
        game_data.save_game_data(data)
        
        self.tilemap.show_object_group("BombPlanted")
        
        time.delay(3, self._goto_video)
        
    def _goto_video(self):
        state_manager.replace(CreditsVideo())