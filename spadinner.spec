# PyInstaller spec file for building spadinner (onedir build).
# Usage:
#   pyinstaller --clean spadinner.spec
#
# Notes:
# - This spec bundles the local "assets" directory into the dist folder.
# - It sets the name to "spadinner" so the exe will be dist/spadinner/spadinner.exe
# - Use onedir (default) for easier ffmpeg bundling and fewer runtime issues.
# - To produce one-file (--onefile) change EXE(..., bundle_files=1) and test ffmpeg handling.

# -*- mode: python ; coding: utf-8 -*-

import sys
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT
import os

# adjust these paths as needed
project_root = os.path.abspath(os.path.dirname(__file__))
assets_dir = os.path.join(project_root, "assets")

# include all data files under assets (memes, sfx, etc.)
datas = []
if os.path.isdir(assets_dir):
    # recursively add files preserving folder structure under assets
    for root, _, files in os.walk(assets_dir):
        for f in files:
            src = os.path.join(root, f)
            # destination path inside the bundle should keep folder structure relative to assets
            dest = os.path.join("assets", os.path.relpath(root, assets_dir))
            datas.append((src, dest))

# Optionally include a local ffmpeg.exe if you have it and want it bundled:
ffmpeg_local = os.path.join(project_root, "ffmpeg.exe")
if os.path.isfile(ffmpeg_local):
    datas.append((ffmpeg_local, "."))  # place ffmpeg.exe in the root of dist/app/

# Collect hooks for moviepy dependencies if needed
hiddenimports = collect_submodules('moviepy')

block_cipher = None

a = Analysis(
    ['spadinner_launcher.py'],
    pathex=[project_root],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='spadinner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,   # set True if you want a console window for debug
    icon=None,       # set path to .ico if you have one, e.g. 'assets/spadinner.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='spadinner'
)