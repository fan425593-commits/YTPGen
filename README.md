```markdown
# YTPGen - YouTube Poop / Glitch Generator (moviepy 1.0.1)

Lightweight Visual Studio Code + Python project scaffold for Windows 8.1 using moviepy 1.0.1.
This repo provides a small toolkit (ytpgen.py + effects) to apply several common "YTP"-style effects:
- Stutter Loop
- Stutter Loop Plus (variable speed/pulse)
- Scrambling / Random Chopping
- Dance / Rave (color/scale jitter)
- Reverse
- Meme Replacements (overlay images/text at times)
- Stare Down / Mysterious Zoom
- Ear-Rape (short audio volume bursts)
- Add Bleep / Censor Beeps
- Add Random Audio SFX
- Panning (stereo pan)
- Random Tech Text & Random "SpaDinner" (random words/phrases overlays)

This is a code generator scaffold — you'll need to provide your own media files (videos, images, sfx) in the `assets/` folder.

Requirements
- Python 3.6+ (compatible with Windows 8.1 setups)
- moviepy==1.0.1
- numpy, pillow, imageio-ffmpeg

Installation
1. Create and activate a virtualenv (recommended).
2. pip install -r requirements.txt
3. Put a source video into assets/input.mp4 and optional assets/sfx/ and assets/memes/
4. Run examples in the usage section.

Notes
- This project aims to be a starting point. Some effects rely on loading whole audio into memory (small clips recommended).
- Tested against moviepy 1.0.1 (the API used here matches that release).
- You can run via VS Code debug configuration included (.vscode/launch.json).

Usage examples
- Apply a stutter loop:
  python ytpgen.py --input assets/input.mp4 --out out_stutter.mp4 --effect stutter_loop --start 2.0 --duration 0.2 --repeats 8

- Scramble a clip by chopping into 0.5s segments and shuffling:
  python ytpgen.py --input assets/input.mp4 --out out_scramble.mp4 --effect scramble --segment 0.5

- Add random meme overlays:
  python ytpgen.py --input assets/input.mp4 --out out_meme.mp4 --effect meme_replace --memedir assets/memes --count 6

- Add bleep censor between 3s and 3.6s:
  python ytpgen.py --input assets/input.mp4 --out out_bleep.mp4 --effect bleep --bleeps 3.0:0.6

See `ytpgen.py --help` for all options.

License
- MIT. Code presented here is original (no copyrighted assets).
```