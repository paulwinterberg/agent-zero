"""Build AgentZero as a Zip with an exe inside it with PyInstaller and zip it into local-artifacts/AgentZero.zip.

Lives in tools/ and works from any directory. The project root (the folder
that contains main/, assets/ and tiled/) is found automatically:
    python tools/build.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "AgentZero"
ENTRY = "main/main.py"
ICON = "assets/icon.ico"
ARTIFACTS_DIR = "local-artifacts"

# This script lives in tools/, so the project root is one level up
ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)  # make all relative paths resolve from the project root


def main():
    # 1) Run PyInstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        ENTRY,
        "--name", APP_NAME,        # makes the exe AgentZero.exe
        "--icon", ICON,            # exe icon
        "--windowed",
        "--onedir",
        "--noconfirm",             # overwrite old dist/AgentZero without asking
        "--clean",                 # clear PyInstaller's cache
        "--add-data", "assets;assets",
        "--add-data", "tiled;tiled",
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)

    # 2) Zip dist/AgentZero into local-artifacts/AgentZero.zip
    dist_folder = ROOT / "dist" / APP_NAME
    if not (dist_folder / f"{APP_NAME}.exe").exists():
        sys.exit(f"Build failed: {dist_folder / (APP_NAME + '.exe')} not found")

    out_dir = ROOT / ARTIFACTS_DIR
    out_dir.mkdir(exist_ok=True)
    zip_base = out_dir / APP_NAME  # make_archive appends .zip

    # root_dir=dist + base_dir=AgentZero -> zip contains a top-level AgentZero/ folder
    zip_path = shutil.make_archive(
        str(zip_base), "zip", root_dir=ROOT / "dist", base_dir=APP_NAME
    )
    print(f"\nDone: {zip_path}")


if __name__ == "__main__":
    main()