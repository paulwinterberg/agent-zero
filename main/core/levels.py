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
            "You are being chased by 2 enemy cars. Make it safely to MI6 Headquarters. "
        ),
    }
    AMBIENCE = "storegraphic-traffic-in-city-309236.mp3"

class BossBattleLevel(Level):
    MESSAGES = {}
    AMBIENCE = "city_sounds.mp3"
    PHASE_DIALOGUES = {
        2: (
            ("AGENT M", "I see you have grown strong."),
            ("AGENT 0", "Are all the things Agent X said true?"),
            (
                "AGENT M",
                "Not so fast. You've been manipulated by him.",
            ),
            ("AGENT 0", "I dont think so. You want to continue the fight?"),
            ("AGENT M", "Consider it a test."),
        ),
        3: (
            ("AGENT 0", "Enough! What is this all about?"),
            ("AGENT M", "About you changing the sides."),
            (
                "AGENT 0",
                "You are bad people, the people from Tarsovia are suffuring!",
            ),
            ("AGENT M", "That's exactly what he wanted you to believe."),
            ("AGENT 0", "What are you talking about?"),
            (
                "AGENT M",
                "All Agent X told you is not true.",
            ),
            ("AGENT 0", "Then why does it make sense? Why does it all fit into the puzzle?"),
            (
                "AGENT M",
                "He made you to believe lies.",
            ),
            ("AGENT 0", "Why would Agent X lie?"),
            (
                "AGENT M",
                "He used you. They wanted the truth buried.",
            ),
            ("AGENT 0", "I don't believe you."),
            ("AGENT M", "Because I'm the only one telling you the truth."),
            ("AGENT 0", "Then prove it!"),
            ("AGENT M", "I was hoping you'd say that."),
        ),
        4: (
            ("MI6 RADIO", "Attention. Agent M was eliminated by Agent Zero. All Uits move in and kill him."),
            ("AGENT 0", "This is going to be fun!"),
        ),
    }
    DIALOGUE = (
        ("AGENT 0", "What's this?"),
        (
            "MI6 RADIO",
            "Attention. All available agents. We have found Agent Zero in the area. His Car was destroyed and he is by foot. Keep your eyes open. Do not approach without authorization.",
        ),
        ("AGENT 0", "Agent M?"),
        ("AGENT M", "I see you found my equipment."),
        ("AGENT 0", "Who is this?"),
        ("AGENT M", "Someone who has been trying to find you."),
        ("AGENT 0", "Where are you?"),
        ("AGENT M", "Look around. I'm closer than you think."),
        (
            "AGENT M",
            "Before we talk, there's something you need to remember. Your mission in the Compound. Agent X.",
        ),
        ("AGENT 0", "What about him?"),
        (
            "AGENT M",
            "You were told he was dangerous. But you did not kill Him!",
        ),
        (
            "AGENT M",
            "And for that you will die. Lets test your Skills.",
        ),
    )
    
class FinalMissionLevel(Level):
    MESSAGES = {

    }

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