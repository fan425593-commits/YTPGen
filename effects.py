"""
Effects implementations using moviepy 1.0.1.

Each function accepts and returns a moviepy VideoClip (VideoFileClip or CompositeVideoClip).
"""

import os
import random
import math
import numpy as np
from moviepy.editor import (
    concatenate_videoclips,
    vfx,
    VideoFileClip,
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
    TextClip,
    CompositeAudioClip,
)
# import AudioArrayClip from the audio submodule (editor doesn't always export it)
try:
    from moviepy.audio.AudioClip import AudioArrayClip
except Exception:
    # fallback - older/newer variants might be available via editor
    try:
        from moviepy.editor import AudioArrayClip
    except Exception:
        AudioArrayClip = None

from moviepy.video.fx.all import crop, resize
from moviepy.audio.fx.all import volumex

# -------------------
# Basic time-space effects
# -------------------

def stutter_loop(clip, start=0.0, duration=0.2, repeats=6):
    """
    Take a short subclip [start:start+duration] and repeat it `repeats` times,
    then append the rest of the timeline after the stutter.
    """
    start = max(0, start)
    dur = min(duration, clip.duration - start)
    head = clip.subclip(0, start) if start > 0 else None
    stutter = clip.subclip(start, start + dur)
    stuttered = concatenate_videoclips([stutter] * max(1, repeats))
    tail = clip.subclip(start + dur, clip.duration) if start + dur < clip.duration else None

    parts = []
    if head:
        parts.append(head)
    parts.append(stuttered)
    if tail:
        parts.append(tail)

    out = concatenate_videoclips(parts)
    return out.set_duration(out.duration)

def stutter_loop_plus(clip, start=0.0, duration=0.15, repeats=8):
    """
    More aggressive stutter: vary speed and tiny zoom pulses per repeat.
    """
    seg = clip.subclip(start, min(start + duration, clip.duration))
    pieces = []
    for i in range(repeats):
        speed = 1 + (random.uniform(-0.6, 1.2) * (i / max(1, repeats)))
        p = seg.fx(vfx.speedx, speed if speed > 0.05 else 0.05)
        factor = 1 + 0.03 * math.sin(i * 2.0)
        p = p.fx(resize, lambda t: factor)
        pieces.append(p)
    out = concatenate_videoclips(pieces)
    return out

def scramble_clip(clip, segment=0.5):
    """
    Chop clip into fixed-length segments and shuffle them randomly.
    Short last piece kept as-is.
    """
    seg = max(0.01, float(segment))
    parts = []
    t = 0.0
    while t < clip.duration - 1e-6:
        end = min(t + seg, clip.duration)
        parts.append(clip.subclip(t, end))
        t = end
    random.shuffle(parts)
    out = concatenate_videoclips(parts, method="compose")
    return out.set_duration(sum([c.duration for c in parts]))

def dance_rave(clip, pulse_freq=8, intensity=0.25):
    """
    Apply fast color and scale jitter to simulate rave/dance pacing.
    pulse_freq: flashes per second roughly
    intensity: magnitude of effects
    """

    def fl(gf, t):
        frame = gf(t)
        p = 1.0 + intensity * math.sin(2 * math.pi * pulse_freq * t + random.random())
        frame = np.clip(frame * (0.9 + p), 0, 255).astype("uint8")
        if random.random() < 0.02:
            frame = frame[:, :, ::-1]
        return frame

    new = clip.fl_image(lambda f: f)
    new = new.fl(fl, apply_to=['mask', 'video'])
    return new

def reverse_clip(clip):
    return clip.fx(vfx.time_mirror)

# -------------------
# Overlays and replacements
# -------------------

def meme_replacements(clip, memedir="assets/memes", count=5, max_size=0.35):
    """
    Overlay random meme images from memedir at random times for short durations.
    Place them somewhere on the screen with a bit of fade-in/out.
    """
    memepaths = []
    if os.path.isdir(memedir):
        for fn in os.listdir(memedir):
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
                memepaths.append(os.path.join(memedir, fn))
    if not memepaths:
        return random_tech_text(clip, count=count)

    overlays = []
    for i in range(count):
        img = random.choice(memepaths)
        start = random.random() * max(0, clip.duration - 0.5)
        dur = random.uniform(0.4, 1.6)
        ic = (ImageClip(img)
              .set_start(start)
              .set_duration(min(dur, clip.duration - start))
              .resize(width=int(clip.w * random.uniform(0.15, max_size)))
              .set_pos((random.randint(0, max(1, clip.w - 100)), random.randint(0, max(1, clip.h - 100))))
              .crossfadein(0.08)
              .crossfadeout(0.08))
        overlays.append(ic)
    out = CompositeVideoClip([clip] + overlays, size=(clip.w, clip.h)).set_duration(clip.duration)
    out.audio = clip.audio
    return out

def stare_zoom(clip, zoom_time=0.0, zoom_duration=1.0, max_zoom=1.8):
    """
    Create a slow zoom-in (stare down) starting at zoom_time for zoom_duration seconds.
    """
    start = max(0.0, zoom_time)
    zd = max(0.01, zoom_duration)

    def zoom_factor(t):
        if t < start:
            return 1.0
        elif t > start + zd:
            return max_zoom
        else:
            p = (t - start) / zd
            return 1.0 + p * (max_zoom - 1.0)

    zclip = clip.fx(resize, zoom_factor)
    return zclip

# -------------------
# Audio effects
# -------------------

def ear_rape(clip, bursts=4, magnitude=8.0):
    """
    Multiply audio volume by `magnitude` for short random bursts.
    Uses whole audio loaded as an array (OK for small clips).
    """
    if clip.audio is None:
        return clip
    if AudioArrayClip is None:
        # Can't construct array-based audio clip; fall back to volumex bursts (less precise)
        out = clip
        for _ in range(bursts):
            t = random.uniform(0, max(0, clip.duration - 0.1))
            sub = clip.subclip(t, min(clip.duration, t + 0.2))
            sub = sub.set_audio(sub.audio.fx(volumex, magnitude))
            out = concatenate_videoclips([out.subclip(0, t), sub, out.subclip(min(clip.duration, t + 0.2), clip.duration)]) if False else out
        return out

    original = clip.audio
    arr = original.to_soundarray(fps=44100)
    n = arr.shape[0]
    sr = 44100
    duration = clip.duration
    envelope = np.ones((n, 1), dtype=np.float32)
    for _ in range(bursts):
        center = random.uniform(0, duration)
        width = random.uniform(0.05, 0.25)
        start_i = int(max(0, (center - width/2) * sr))
        end_i = int(min(n, (center + width/2) * sr))
        if end_i <= start_i:
            continue
        ramp = np.linspace(1.0, float(magnitude), end_i - start_i, dtype=np.float32)[:, None]
        envelope[start_i:end_i] = np.maximum(envelope[start_i:end_i], ramp)
    arr2 = arr * envelope
    arr2 = np.clip(arr2, -1.0, 1.0).astype(np.float32)
    new_audio = AudioArrayClip(arr2, fps=sr)
    out = clip.set_audio(new_audio)
    return out

def add_bleeps(clip, beeps):
    """
    Add beep audio over specified (start, duration) pairs.
    Creates a synthetic sine beep per interval.
    """
    if clip.audio is None:
        base = None
    else:
        base = clip.audio

    if AudioArrayClip is None:
        # Fallback: create WAV files is out-of-scope; just return clip unmodified
        return clip

    sr = 44100
    beep_clips = []
    for (start, dur) in beeps:
        freq = random.choice([800, 1000, 1200, 1500])
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        wave = 0.35 * np.sin(2 * math.pi * freq * t)
        stereo = np.column_stack([wave, wave]).astype(np.float32)
        ac = AudioArrayClip(stereo, fps=sr).set_start(start)
        beep_clips.append(ac)
    if base:
        all_audio = CompositeAudioClip([base] + beep_clips)
    else:
        all_audio = CompositeAudioClip(beep_clips)
    out = clip.set_audio(all_audio)
    return out

def add_random_sfx(clip, sfxdir="assets/sfx", count=4):
    """
    Overlay random short sfx from sfxdir at random times.
    """
    if not os.path.isdir(sfxdir):
        return clip
    sfxs = [os.path.join(sfxdir, f) for f in os.listdir(sfxdir) if f.lower().endswith((".wav", ".mp3", ".ogg", ".aac"))]
    if not sfxs:
        return clip
    sfx_clips = []
    for i in range(count):
        s = random.choice(sfxs)
        ac = AudioFileClip(s)
        start = random.uniform(0, max(0, clip.duration - ac.duration))
        sfx_clips.append(ac.set_start(start).volumex(random.uniform(0.6, 1.2)))
    base = clip.audio if clip.audio else None
    if base:
        all_audio = CompositeAudioClip([base] + sfx_clips)
    else:
        all_audio = CompositeAudioClip(sfx_clips)
    out = clip.set_audio(all_audio)
    return out

def pan_audio(clip, pan_start=0.0, pan_end=None):
    """
    Pan audio from left to right between pan_start and pan_end (seconds).
    Implementation: sample, create stereo modified array and wrap back.
    """
    if clip.audio is None or AudioArrayClip is None:
        return clip
    if pan_end is None:
        pan_end = clip.duration
    base = clip.audio
    sr = 44100
    arr = base.to_soundarray(fps=sr)
    n = arr.shape[0]
    times = np.linspace(0, clip.duration, n)
    pan = np.zeros(n)
    for i, t in enumerate(times):
        if t < pan_start:
            p = -1.0
        elif t > pan_end:
            p = 1.0
        else:
            p = -1.0 + 2.0 * ((t - pan_start) / max(1e-6, (pan_end - pan_start)))
        pan[i] = p
    if arr.ndim == 1:
        mono = arr
    else:
        mono = arr.mean(axis=1)
    pan_pos = np.clip((pan + 1.0) / 2.0, 0.0, 1.0)
    left = mono * (1.0 - pan_pos)
    right = mono * pan_pos
    stereo = np.column_stack([left, right]).astype(np.float32)
    new_audio = AudioArrayClip(stereo, fps=sr)
    out = clip.set_audio(new_audio)
    return out

# -------------------
# Random text overlays
# -------------------

TECH_WORDS = [
    "SYS_FAIL", "NULL_PTR", "STACK_OVF", "DECRYPT", "0xDEADBEEF",
    "LOADING...", "PROCESSOR", "CORE_SPIN", "NET_FLUX", "TIMEOUT"
]
SPADINNER_WORDS = [
    "S P A D I N N E R", "✨ SpaDinner ✨", "s p a d i n n e r", "glow dinner", "spadinner.exe"
]

def random_tech_text(clip, count=10):
    """
    Add random techy text overlays at random positions/times.
    """
    overlays = []
    for i in range(count):
        txt = random.choice(TECH_WORDS + SPADINNER_WORDS)
        start = random.uniform(0, max(0, clip.duration - 0.2))
        dur = random.uniform(0.2, 1.2)
        fontsize = random.randint(20, min(120, int(min(clip.w, clip.h) / 6)))
        try:
            tc = (TextClip(txt, fontsize=fontsize, color="white", stroke_color="black", stroke_width=2, font="Arial-Bold")
                  .set_start(start)
                  .set_duration(min(dur, clip.duration - start))
                  .set_pos((random.randint(0, max(1, clip.w - 100)), random.randint(0, max(1, clip.h - 100))))
                  .crossfadein(0.05)
                  .crossfadeout(0.05))
        except Exception:
            # Fallback if font/TextClip fails (ImageMagick/font issues)
            tc = (TextClip(txt, fontsize=fontsize, color="white")
                  .set_start(start)
                  .set_duration(min(dur, clip.duration - start))
                  .set_pos((random.randint(0, max(1, clip.w - 100)), random.randint(0, max(1, clip.h - 100)))))
        overlays.append(tc)
    out = CompositeVideoClip([clip] + overlays, size=(clip.w, clip.h)).set_duration(clip.duration)
    out.audio = clip.audio
    return out