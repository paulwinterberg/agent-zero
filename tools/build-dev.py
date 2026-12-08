"""Build AgentZero with PyInstaller and zip it into local-artifacts/AgentZero.zip.

Lives in tools/ and works from any directory. The project root (the folder
that contains main/, assets/ and tiled/) is found automatically:
    python tools/build.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "AgentZero-DEBUG"
ENTRY = "main/main.py"
ICON = "assets/icon.ico"
ARTIFACTS_DIR = "local-artifacts"
FOLDERS_TO_COPY = ["assets", "tiled"]  # copied next to the exe, not bundled

README_TEXT = f"""{APP_NAME}
{'=' * len(APP_NAME)}

How to run:
1. Extract the whole zip into its own folder (right-click the zip > Extract All).
   Do not run the game from inside the zip file.
2. Open the extracted folder and double-click {APP_NAME}.exe.

Keep the {APP_NAME}.exe, the assets folder, the tiled folder and the
_internal folder together. The game will not work if they are separated.
"""

# This script lives in tools/, so the project root is one level up
ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)  # make all relative paths resolve from the project root


def main():
    # 1) Run PyInstaller (no --add-data; folders are copied manually below)
    cmd = [
        sys.executable, "-m", "PyInstaller",
        ENTRY,
        "--name", APP_NAME,        # makes the exe AgentZero.exe
        "--icon", ICON,            # exe icon
        "--console", # this is what makes the console show too
        "--onedir",
        "--noconfirm",             # overwrite old dist/AgentZero without asking
        "--clean",                 # clear PyInstaller's cache
        "--collect-submodules", "world.interactibles", # include interactibles, which are dynamically lazy-loaded
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)

    dist_folder = ROOT / "dist" / APP_NAME
    exe_path = dist_folder / f"{APP_NAME}.exe"
    if not exe_path.exists():
        sys.exit(f"Build failed: {exe_path} not found")

    # 2) Copy asset folders next to the exe
    for folder in FOLDERS_TO_COPY:
        src = ROOT / folder
        dst = dist_folder / folder
        if not src.is_dir():
            sys.exit(f"Missing folder: {src}")
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        print(f"Copied {folder}/ -> {dst}")

    # 3) Write the README
    (dist_folder / "README.txt").write_text(README_TEXT, encoding="utf-8")

    # 4) Zip dist/AgentZero into local-artifacts/AgentZero.zip
    out_dir = ROOT / ARTIFACTS_DIR
    out_dir.mkdir(exist_ok=True)
    zip_base = out_dir / APP_NAME  # make_archive appends .zip

    # root_dir=the build folder itself -> AgentZero.exe sits at the zip's top level
    zip_path = shutil.make_archive(str(zip_base), "zip", root_dir=dist_folder)
    print(f"\nDone: {zip_path}")


if __name__ == "__main__":
    main()