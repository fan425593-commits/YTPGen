#!/usr/bin/env python3
"""
ytpgen.py - small CLI wrapper for YTP-style effects using moviepy 1.0.1.

Example:
  python ytpgen.py --input assets/input.mp4 --out out.mp4 --effect stutter_loop --start 2 --duration 0.2 --repeats 6
"""

import argparse
import os
from moviepy.editor import VideoFileClip, AudioFileClip
from effects import (
    stutter_loop,
    stutter_loop_plus,
    scramble_clip,
    dance_rave,
    reverse_clip,
    meme_replacements,
    stare_zoom,
    ear_rape,
    add_bleeps,
    add_random_sfx,
    pan_audio,
    random_tech_text,
)

def parse_bleeps_arg(s):
    # expects forms like "3.0:0.6,7.5:0.4" pairs start:duration
    parts = s.split(",")
    res = []
    for p in parts:
        if not p.strip():
            continue
        a,b = p.split(":")
        res.append((float(a), float(b)))
    return res

def main():
    p = argparse.ArgumentParser(description="YTPGen - apply YTP-style effects")
    p.add_argument("--input", "-i", required=True, help="Input video file")
    p.add_argument("--out", "-o", required=True, help="Output video file")
    p.add_argument("--effect", "-e", required=True, help="Effect name")
    p.add_argument("--start", type=float, default=0.0)
    p.add_argument("--duration", type=float, default=0.25)
    p.add_argument("--repeats", type=int, default=6)
    p.add_argument("--segment", type=float, default=0.5)
    p.add_argument("--memedir", default="assets/memes")
    p.add_argument("--count", type=int, default=5)
    p.add_argument("--bleeps", type=str, default="")
    p.add_argument("--sfxdir", default="assets/sfx")
    p.add_argument("--pan-start", type=float, default=0.0)
    p.add_argument("--pan-end", type=float, default=3.0)
    p.add_argument("--tech-count", type=int, default=10)
    args = p.parse_args()

    clip = VideoFileClip(args.input)

    effect = args.effect.lower()
    out_clip = clip

    if effect == "stutter_loop":
        out_clip = stutter_loop(clip, args.start, args.duration, args.repeats)
    elif effect == "stutter_loop_plus":
        out_clip = stutter_loop_plus(clip, args.start, args.duration, args.repeats)
    elif effect == "scramble":
        out_clip = scramble_clip(clip, args.segment)
    elif effect == "dance_rave":
        out_clip = dance_rave(clip)
    elif effect == "reverse":
        out_clip = reverse_clip(clip)
    elif effect == "meme_replace":
        out_clip = meme_replacements(clip, args.memedir, count=args.count)
    elif effect == "stare_zoom":
        out_clip = stare_zoom(clip, zoom_time=args.start, zoom_duration=args.duration)
    elif effect == "ear_rape":
        out_clip = ear_rape(clip, bursts=args.repeats)
    elif effect == "bleep":
        if not args.bleeps:
            p.error("bleep effect needs --bleeps like 3.0:0.6,7.5:0.3")
        beeps = parse_bleeps_arg(args.bleeps)
        out_clip = add_bleeps(clip, beeps)
    elif effect == "random_sfx":
        out_clip = add_random_sfx(clip, args.sfxdir, count=args.count)
    elif effect == "pan":
        # pan audio between --pan-start and --pan-end (seconds)
        out_clip = pan_audio(clip, args.pan_start, args.pan_end)
    elif effect == "tech_text":
        out_clip = random_tech_text(clip, count=args.tech_count)
    elif effect == "stutter_plus_demo":
        out_clip = stutter_loop_plus(clip, args.start, args.duration, args.repeats)
    else:
        p.error(f"Unknown effect: {effect}")

    # write result
    print("Writing output to", args.out)
    # keep codec defaults; for Windows you may need codec=libx264 and audio_codec=aac installed via ffmpeg
    out_clip.write_videofile(args.out, threads=4, codec="libx264", audio_codec="aac")
    clip.close()
    out_clip.close()

if __name__ == "__main__":
    main()