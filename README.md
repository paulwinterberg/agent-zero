<img width="1280" height="720" alt="title_screen" src="https://github.com/user-attachments/assets/e27202dc-341d-444b-9fa5-43b9a8424a64" />

# Installation

## Installation via GitHub Releases (Windows Only):
### 1. Download ZIP
Go to [the latest release](https://github.com/paulwinterberg/agent-zero/releases/latest) and download the AgentZero.zip file. You can also download the ZIP from our official [website](https://paulwinterberg.github.io/agent-zero).

### 2. Extract ZIP
Extract the ZIP to its own folder somewhere using 'Extract All.'

### 3. Run the EXE
Run `AgentZero.exe` to launch the game. You may get a warning from Microsoft Defender because the exe is unsigned. You can safely ignore it. <br>
Have fun playing!

## Installation & Building via Git
### 1. Clone the Repository
Clone the agent-zero repository to your local machine using `git clone https://github.com/paulwinterberg/agent-zero.git`

### 2. Create Virtual Environment & Install Dependencies 
Run `python -m venv .venv` <br>
Run `.venv/scripts/activate` <br>
Run `pip install -r requirements.txt`

### 3. Run the Project
Run `python main/main.py`

### 4. Build the project (Optional)
*Note: this will only work on Windows. If you're on Linux or iOS, you can run the project using python main/main.py* <br> <br>
If you'd like to build the project into a native executable, run `python tools/build.py`. The build will
be located in the local-artifacts folder as AgentZero.zip

# In-game menus
Press ESC to open the pause menu, where you can access the shop and volume settings.
Enemy kills earn 50 coins. The shop sells ammunition for 300 coins, Pistol for
400 coins, Pistol+ for 1,000 coins, Pistol+max for 5,000 coins, Healing for 150
coins, Magic Powder for 400 coins, Energy for 150 coins, and Smoke Bombs for 200
coins. Healing, Magic Powder, and Smoke Bombs stack up to five. Use them with
right-click; Healing restores up to 50 health per use. Select Levels in the
ESC menu to load another level.

# How to Move and Interact
| Key / Input | Action |
|---|---|
| W | Move forward |
| A | Move left |
| S | Move backward |
| D | Move right |
| Q | Drop the current item |
| Hold Tab | Open the weapon wheel and select an item |
| 1-5 | Select the matching inventory slot |
| Mouse wheel | Cycle through inventory slots |
| E | Pick up a nearby item |
| F | Interact with a nearby door, container, or button |
| Left mouse button | Fire or use the equipped tool |
| Right mouse button | Use the equipped tool's secondary action, if available (Healing, Magic Powder) |
| Shift | Sprint |
| Strg | Slide while sprinting |
| R | Reload your pistol if you have ammunition in your inventory |
| Esc | Open the pause menu |
| 5x I | TESTING ONLY, activates "God Mode" |

# Important Links

https://trello.com/b/JXelqW3A/game #Projektideen
https://www.pixilart.com/draw #Assets erstellen


# To merge main branch into current branch:
Run `python tools/merge_main.py` to merge `origin/main` into the current branch.
Optionally pass a branch name to check it out first: `python tools/merge_main.py <branchname>`.
On Linux, use `python3` if `python` does not point to Python 3.

# To run the code
open new codespace in browser: <br>
type "pip install -r requirements.txt" into terminal <br>
run code by inputting "python main/main.py" into terminal <br>
