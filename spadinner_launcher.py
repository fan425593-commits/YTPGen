#!/usr/bin/env python3
"""
Launcher for building spadinner.exe with PyInstaller.

This wrapper ensures that if the app is run from a PyInstaller bundle, the
assets folder and a bundled ffmpeg binary (if included) are found and used.

Usage (development):
    python spadinner_launcher.py

When bundled by PyInstaller, the executable will be named spadinner.exe
(as configured in spadinner.spec).
"""
import os
import sys

def prepare_runtime_paths():
    """
    When running in a PyInstaller bundled app, sys._MEIPASS points to a
    temporary folder where data files live. Adjust environment so moviepy
    can find ffmpeg if you bundle ffmpeg.exe in the dist folder.
    """
    if getattr(sys, "frozen", False):
        # running in bundle
        base_path = sys._MEIPASS  # pyinstaller temp dir
        # If you included assets (assets/...), adjust application working dir
        assets_src = os.path.join(base_path, "assets")
        if os.path.isdir(assets_src):
            # ensure relative references in code use the bundled assets
            os.environ["YTPGEN_ASSETS_BUNDLED"] = "1"
            # Set a canonical path for your code to read from if you use it:
            os.environ["YTPGEN_ASSETS_PATH"] = assets_src
        # If you bundled ffmpeg binary (ffmpeg.exe) into the dist, point moviepy to it
        ffmpeg_candidate = os.path.join(base_path, "ffmpeg.exe")
        if os.path.isfile(ffmpeg_candidate):
            # moviepy (imageio-ffmpeg) respects IMAGEIO_FFMPEG_EXE environment var
            os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_candidate
    else:
        # development mode: prefer a local assets folder next to this script
        here = os.path.dirname(os.path.abspath(__file__))
        local_assets = os.path.join(here, "assets")
        if os.path.isdir(local_assets):
            os.environ.setdefault("YTPGEN_ASSETS_PATH", local_assets)

def main():
    prepare_runtime_paths()

    # Import and run the GUI; adjust import if your GUI file is named differently.
    try:
        # prefer to import gui from same folder
        import gui
        gui.main()
    except Exception as e:
        # Fall back to running ytpgen CLI if GUI fails
        print("Failed to start GUI:", e)
        import traceback
        traceback.print_exc()
        print("Attempting to run ytpgen.py CLI as fallback...")
        try:
            import ytpgen
            ytpgen.main()
        except Exception as e2:
            print("Failed to run CLI fallback:", e2)
            traceback.print_exc()
            raise

if __name__ == "__main__":
    main()