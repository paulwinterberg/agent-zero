class Level:
    COMPLETION_TUTORIAL_NAME = ""
    COMPLETION_FADE_DURATION = 1.0
    COMPLETION_MESSAGE_DURATION = 3.0
    COMPLETION_REWARD = 800
    
    AMBIENCE = None

    MESSAGES = {}
    DIALOGUE = ()

class TutorialIslandLevel(Level):
    COMPLETION_TUTORIAL_NAME = "TutorialEnd"
    
    AMBIENCE = "island_sounds.mp3"

    MESSAGES = {
       "1": (
           "You've been stranded in enemy territory. Find your way out of this island."
       ),
       "2": (
            "There are enemies lurking nearby. Pick up the gun and be quick to not alert them."
        ),
       "3": (
           "Press E to pick up the gun."
        ),
       "4": (
           "Enemies drop their weapons when killed. Hold TAB to see your inventory, press a number key to select a slot, or use the mouse wheel to cycle through slots."
        ),
       "5": (
           "Sometimes it's better to not be spotted at all. Press CONTROL while sprinting to slide past the enemies."
        ),
        "6": (
            "Looks like there's no other way. You'll need to get through here..."
        ),
        "7": (
            "The house ahead looks promising. The door is locked, though. I need to find a key."
        ),
        "8": (
            "I'll need to find a way to contact someone to escape. Maybe I'll find a radio tower somewhere up ahead?"
        )
    }

class ContainershipLevel(Level):
    COMPLETION_TUTORIAL_NAME = "End"

    MESSAGES = {
        "ContainermapStart": (
            "Welcome aboard the container ship. Find the Magic Powder the smugglers "
            "are smuggling here and escape with the evidence. Head left to the first "
            "intersection and look for the green container at the edge."
        ),
        "OpenContainer": (
            "Press F to open a container if it isn't locked. Locked containers "
            "require a key, which you can find in a yellow container. There are "
            "8 containers you can open. Then look for the button that opens the "
            "iron door to the command center. Hint: The nearby yellow cranes will "
            "give you a clue about where the containers are. Good luck!"
        ),
        "PressTheButton": (
            "Press the button to unlock the iron door to the command center."
        ),
        "Komandostelle": (
            "Find the 2 hidden buttons to unlock the penultimate area. Good luck!"
        ),
        "NextStep": (
            "Almost there! You only need to find 2 more buttons. Try not to get killed."
        ),
        "Brücke": (
            "The entire ship is controlled from the bridge. Find the button hidden here."
        ),
        "FindExit": (
            "Just one last step. You're almost there. Take out the guards and climb "
            "into the container to leave the ship as a stowaway."
        ),
    }

class HQLobbyLevel(Level):
    MESSAGES = {
        "1": (
            "Plant the bomb in the room farthest down the hall."
        )
    }

class TestLevel(Level):
    MESSAGES = {}

class AntarcticaLevel(Level):
    MESSAGES = {
        "AntarcticaStart": (
            "Your mission is to locate Dr. Edward Frost inside the research facility. "
            "Find his laboratory and bring him in for questioning. Do not let him escape. "
            "Good luck, Agent 0."
        ),
        "AgentXhint": (
            "You shouldn't be here, Agent. Some things are better left undiscovered. "
            "Be careful who you trust... and think twice before following your orders. "
            "You still have time to turn back. -AgentX"
        ),
        "Siencentist": (
            "Dr. Frost has been located. Use your taser to incapacitate him and secure "
            "the scientist. Once he is secured, place the MI6 device inside the "
            "laboratory to destroy the research. Don't let him escape. Complete your "
            "objectives and get out of there!"
        ),
    }

class TrafficLevel(Level):
    MESSAGES = {
        "TrafficStart": (
            "You are being chased by MI6. Outrun them and make it to MI6 Headquarters. "
        ),
    }
    AMBIENCE = "storegraphic-traffic-in-city-309236.mp3"

class BossBattleLevel(Level):
    MESSAGES = {}
    AMBIENCE = "city_sounds.mp3"
    PHASE_DIALOGUES = {
        2: (
            ("AGENT 0", "Are all the things Agent X said true?"),
            (
                "M",
                "You've been manipulated by him. Don't believe anything he told you.",
            ),
            ("AGENT 0", "I dont think so. Fight me!"),
            ("M", "Zero! Think about it."),
        ),
        3: (
            ("AGENT 0", "Enough! Why didn't you tell me the truth?"),
            ("M", "We gave you a home, Zero. A family. And you want to blow all that because of some lunatic?"),
            (
                "AGENT 0",
                "The people of Tarsovia are suffering! How can you do this??",
            ),
            ("M", "That's exactly what he wanted you to believe."),
            ("AGENT 0", "What are you talking about?"),
            (
                "M",
                "Zero. Stop fighting. Let's talk about this.",
            ),
            ("AGENT 0", "Then why does it make sense? Why does it all fit into the puzzle?"),
            (
                "M",
                "He made you to believe lies.",
            ),
            ("AGENT 0", "Why would Agent X lie?"),
            (
                "M",
                "He used you. They wanted the truth buried.",
            ),
            ("AGENT 0", "I don't believe you."),
            ("M", "Because I'm the only one telling you the truth."),
            ("AGENT 0", "Then prove it!"),
            ("M", "I was hoping you'd say that."),
        ),
        4: (
            ("MI6 RADIO", "Attention. M has been eliminated. Move in to eliminate former Agent Zero."),
            ("AGENT 0", "I'm sorry it had to come to this."),
        ),
    }
    DIALOGUE = (
        ("AGENT 0", "What's this?"),
        (
            "MI6 RADIO",
            "Attention. All available agents. We have located Agent Zero in the area. He is considered dangerous. Keep your eyes open and do not approach without authorization.",
        ),
        ("AGENT 0", "M?"),
        ("M", "Finally! We've been looking for you Zero!."),
        ("AGENT 0", "You can stop lying, M. I know."),
        ("M", "Lie? I've never lied to you, Zero."),
        ("AGENT 0", "Talk to me face to face, M."),
        ("M", "I'm right here."),
        (
            "M",
            "What happened at the compound, Zero?",
        ),
        ("AGENT 0", "Agent X told me the truth. You were using me the entire time."),
        (
            "M",
            "You were told he was dangerous and to follow mission protocol. You didn't kill him!",
        ),
        (
            "M",
            "I'm sorry it had to come to this, Zero. You can still reconsider...",
        ),
    )
    
class FinalMissionLevel(Level):
    MESSAGES = {}

LEVELS = {
    "tutorial": TutorialIslandLevel,
    "containership": ContainershipLevel,
    "hq_lobby": HQLobbyLevel,
    "testlevel": TestLevel,
    "antarctica": AntarcticaLevel,
    "traffic": TrafficLevel,
    "bossbattle": BossBattleLevel,
    "final_mission_compound": FinalMissionLevel
}