#!/usr/bin/env python3
"""
gui.py - Simple Tkinter GUI for YTPGen effects.

Usage:
  python gui.py

This GUI imports the functions from effects.py and creates a simple interface
to select an effect and parameters, then runs the transformation and writes
the output file in a background thread.

Fixes included:
- UI updates (status/messageboxes/widget state changes) are scheduled on the main thread
  using self.after(...) to avoid thread-safety issues.
- Removed use of self.attributes("-disabled", ...) which can be unsupported on some platforms.
- Robust widget state toggling that ignores widgets that don't accept 'state'.
"""

import threading
import traceback
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Import moviepy and effects; ensure effects.py is in the same folder.
try:
    from moviepy.editor import VideoFileClip
    import effects
except Exception as e:
    # If imports fail, show a helpful message box and re-raise
    tk_root = tk.Tk()
    tk_root.withdraw()
    messagebox.showerror(
        "Import error",
        "Failed to import moviepy or effects module.\n"
        "Make sure requirements are installed and effects.py is next to gui.py.\n\n"
        f"Error: {e}"
    )
    raise

# List of supported effects and their user-friendly names
EFFECTS = [
    ("stutter_loop", "Stutter Loop"),
    ("stutter_loop_plus", "Stutter Loop Plus"),
    ("scramble", "Scrambling / Random Chopping"),
    ("dance_rave", "Dance / Rave"),
    ("reverse", "Reverse"),
    ("meme_replace", "Meme Replacements"),
    ("stare_zoom", "Stare Down / Mysterious Zoom"),
    ("ear_rape", "Ear-Rape (audio bursts)"),
    ("bleep", "Add audio Bleep Censors"),
    ("random_sfx", "Add random audio SFX"),
    ("pan", "Panning (left-right)"),
    ("tech_text", "Random Tech Text / SpaDinner")
]

class YTPGenGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("YTPGen GUI")
        self.geometry("680x420")
        self.resizable(False, False)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar(value="out.mp4")
        self.effect = tk.StringVar(value=EFFECTS[0][0])

        # Common params
        self.start = tk.DoubleVar(value=0.0)
        self.duration = tk.DoubleVar(value=0.25)
        self.repeats = tk.IntVar(value=6)
        self.segment = tk.DoubleVar(value=0.5)
        self.memedir = tk.StringVar(value="assets/memes")
        self.count = tk.IntVar(value=5)
        self.bleeps = tk.StringVar(value="")  # e.g. "3.0:0.6,7.5:0.3"
        self.sfxdir = tk.StringVar(value="assets/sfx")
        self.pan_start = tk.DoubleVar(value=0.0)
        self.pan_end = tk.DoubleVar(value=3.0)
        self.tech_count = tk.IntVar(value=10)

        self._build_ui()
        self.render_thread = None

    def _build_ui(self):
        pad = 8

        # File selection frame
        file_frame = ttk.LabelFrame(self, text="Files")
        file_frame.place(x=10, y=10, width=660, height=90)

        ttk.Label(file_frame, text="Input:").place(x=8, y=8)
        e_in = ttk.Entry(file_frame, textvariable=self.input_path, width=78)
        e_in.place(x=56, y=8)
        ttk.Button(file_frame, text="Browse...", command=self.browse_input).place(x=570, y=5)

        ttk.Label(file_frame, text="Output:").place(x=8, y=40)
        e_out = ttk.Entry(file_frame, textvariable=self.output_path, width=78)
        e_out.place(x=56, y=40)
        ttk.Button(file_frame, text="Browse...", command=self.browse_output).place(x=570, y=37)

        # Effect selection
        effect_frame = ttk.LabelFrame(self, text="Effect & Parameters")
        effect_frame.place(x=10, y=110, width=660, height=220)

        ttk.Label(effect_frame, text="Effect:").place(x=8, y=8)
        effect_names = [name for (name, label) in EFFECTS]
        effect_labels = {name: label for (name, label) in EFFECTS}
        combo = ttk.Combobox(effect_frame, values=[label for (_, label) in EFFECTS], state="readonly", width=34)
        combo.current(0)
        combo.place(x=60, y=6)

        # Map combobox selection to internal effect name
        def on_effect_change(event=None):
            sel_label = combo.get()
            for key, label in EFFECTS:
                if label == sel_label:
                    self.effect.set(key)
                    break
            self._update_param_visibility()

        combo.bind("<<ComboboxSelected>>", on_effect_change)

        # Parameter widgets
        xcol = 8
        y = 40
        ttk.Label(effect_frame, text="Start (s):").place(x=xcol, y=y)
        ttk.Entry(effect_frame, textvariable=self.start, width=10).place(x=xcol + 70, y=y)

        ttk.Label(effect_frame, text="Duration (s):").place(x=200, y=y)
        ttk.Entry(effect_frame, textvariable=self.duration, width=10).place(x=200 + 100, y=y)

        ttk.Label(effect_frame, text="Repeats:").place(x=400, y=y)
        ttk.Entry(effect_frame, textvariable=self.repeats, width=8).place(x=470, y=y)

        y += 32
        ttk.Label(effect_frame, text="Segment (s):").place(x=xcol, y=y)
        ttk.Entry(effect_frame, textvariable=self.segment, width=10).place(x=xcol + 90, y=y)

        ttk.Label(effect_frame, text="Memedir:").place(x=200, y=y)
        ttk.Entry(effect_frame, textvariable=self.memedir, width=28).place(x=200 + 70, y=y)
        ttk.Button(effect_frame, text="Browse", command=self.browse_memedir).place(x=200 + 300, y=y - 2)

        y += 32
        ttk.Label(effect_frame, text="Count:").place(x=xcol, y=y)
        ttk.Entry(effect_frame, textvariable=self.count, width=8).place(x=xcol + 50, y=y)

        ttk.Label(effect_frame, text="Bleeps:").place(x=140, y=y)
        ttk.Entry(effect_frame, textvariable=self.bleeps, width=28).place(x=190, y=y)
        ttk.Label(effect_frame, text="(e.g. 3.0:0.6,7.5:0.3)").place(x=420, y=y)

        y += 32
        ttk.Label(effect_frame, text="SFX Dir:").place(x=xcol, y=y)
        ttk.Entry(effect_frame, textvariable=self.sfxdir, width=28).place(x=xcol + 70, y=y)
        ttk.Button(effect_frame, text="Browse", command=self.browse_sfxdir).place(x=xcol + 320, y=y - 2)

        ttk.Label(effect_frame, text="Pan start (s):").place(x=360, y=y)
        ttk.Entry(effect_frame, textvariable=self.pan_start, width=8).place(x=450, y=y)
        ttk.Label(effect_frame, text="Pan end (s):").place(x=520, y=y)
        ttk.Entry(effect_frame, textvariable=self.pan_end, width=8).place(x=600, y=y)

        y += 32
        ttk.Label(effect_frame, text="Tech Text Count:").place(x=xcol, y=y)
        ttk.Entry(effect_frame, textvariable=self.tech_count, width=8).place(x=xcol + 120, y=y)

        # Start / Cancel buttons and status
        self.btn_start = ttk.Button(self, text="Start", command=self.start_render, width=12)
        self.btn_start.place(x=480, y=350)
        self.btn_cancel = ttk.Button(self, text="Close", command=self.on_close, width=12)
        self.btn_cancel.place(x=580, y=350)

        self.status = tk.StringVar(value="Idle")
        ttk.Label(self, textvariable=self.status).place(x=12, y=350)

        self._param_widgets = {
            "start": (self.start,),
            "duration": (self.duration,),
            "repeats": (self.repeats,),
            "segment": (self.segment,),
            "memedir": (self.memedir,),
            "count": (self.count,),
            "bleeps": (self.bleeps,),
            "sfxdir": (self.sfxdir,),
            "pan": (self.pan_start, self.pan_end),
            "tech_count": (self.tech_count,)
        }

        # initial param visibility update
        self._update_param_visibility()

    def _update_param_visibility(self):
        # For simplicity this implementation doesn't hide widgets, but updates the status message
        eff = self.effect.get()
        self._set_status(f"Selected effect: {eff}")

    def browse_input(self):
        p = filedialog.askopenfilename(title="Select input video",
                                       filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi *.webm"), ("All files", "*.*")])
        if p:
            self.input_path.set(p)

    def browse_output(self):
        p = filedialog.asksaveasfilename(title="Select output file", defaultextension=".mp4",
                                         filetypes=[("MP4", "*.mp4"), ("All files", "*.*")])
        if p:
            self.output_path.set(p)

    def browse_memedir(self):
        p = filedialog.askdirectory(title="Select memes directory")
        if p:
            self.memedir.set(p)

    def browse_sfxdir(self):
        p = filedialog.askdirectory(title="Select sfx directory")
        if p:
            self.sfxdir.set(p)

    def start_render(self):
        input_path = self.input_path.get().strip()
        out_path = self.output_path.get().strip()
        if not input_path or not os.path.isfile(input_path):
            messagebox.showwarning("Missing input", "Please select a valid input video file.")
            return
        if not out_path:
            messagebox.showwarning("Missing output", "Please select an output filename.")
            return

        if self.render_thread and self.render_thread.is_alive():
            messagebox.showinfo("Rendering", "A render is already in progress.")
            return

        # Disable UI while rendering (schedule on main thread)
        self._set_widgets_state("disabled")
        self._set_status("Starting render...")

        # Start background thread to avoid blocking UI
        self.render_thread = threading.Thread(target=self._render_worker, args=(input_path, out_path), daemon=True)
        self.render_thread.start()
        # Poll for completion
        self.after(500, self._poll_thread)

    def _set_widgets_state(self, state):
        """
        Attempt to set 'state' on all descendant widgets that accept it.
        Do not use platform-specific window attributes. Use try/except to ignore widgets
        that don't accept 'state'.
        """
        def recurse(widget):
            # try to set state on this widget
            try:
                widget.configure(state=state)
            except Exception:
                pass
            for child in widget.winfo_children():
                recurse(child)

        # Always ensure Start/Close buttons are also toggled
        try:
            recurse(self)
        except Exception:
            pass
        # Make sure the Start/Close buttons exist and are updated
        try:
            self.btn_start.configure(state=state)
            self.btn_cancel.configure(state=state)
        except Exception:
            pass

        # Update status so user sees that UI is disabled/enabled
        if state == "disabled":
            self._set_status("UI disabled - rendering in background")
        else:
            self._set_status("UI enabled")

    def _poll_thread(self):
        if self.render_thread and self.render_thread.is_alive():
            # still running
            self.after(500, self._poll_thread)
        else:
            # finished
            # Re-enable UI on main thread to avoid race
            self._set_widgets_state("normal")
            self._set_status("Idle")

    def _render_worker(self, input_path, out_path):
        try:
            clip = VideoFileClip(input_path)
            eff = self.effect.get()

            # Map the effect key to a function call with parameters
            # Note: effects functions expect a clip and parameters; this GUI supports most common params.
            if eff == "stutter_loop":
                out_clip = effects.stutter_loop(clip, start=self.start.get(), duration=self.duration.get(), repeats=self.repeats.get())
            elif eff == "stutter_loop_plus":
                out_clip = effects.stutter_loop_plus(clip, start=self.start.get(), duration=self.duration.get(), repeats=self.repeats.get())
            elif eff == "scramble":
                out_clip = effects.scramble_clip(clip, segment=self.segment.get())
            elif eff == "dance_rave":
                out_clip = effects.dance_rave(clip)
            elif eff == "reverse":
                out_clip = effects.reverse_clip(clip)
            elif eff == "meme_replace":
                out_clip = effects.meme_replacements(clip, memedir=self.memedir.get(), count=self.count.get())
            elif eff == "stare_zoom":
                out_clip = effects.stare_zoom(clip, zoom_time=self.start.get(), zoom_duration=self.duration.get())
            elif eff == "ear_rape":
                out_clip = effects.ear_rape(clip, bursts=self.repeats.get())
            elif eff == "bleep":
                beeps_raw = self.bleeps.get().strip()
                if not beeps_raw:
                    # schedule UI warning on main thread and re-enable UI
                    self.after(0, lambda: messagebox.showwarning("Bleep error", "Please set the bleep times, e.g. 3.0:0.6,7.5:0.3"))
                    self.after(0, lambda: self._set_widgets_state("normal"))
                    return
                beeps = []
                for p in beeps_raw.split(","):
                    if not p.strip():
                        continue
                    s, d = p.split(":")
                    beeps.append((float(s), float(d)))
                out_clip = effects.add_bleeps(clip, beeps)
            elif eff == "random_sfx":
                out_clip = effects.add_random_sfx(clip, sfxdir=self.sfxdir.get(), count=self.count.get())
            elif eff == "pan":
                out_clip = effects.pan_audio(clip, pan_start=self.pan_start.get(), pan_end=self.pan_end.get())
            elif eff == "tech_text":
                out_clip = effects.random_tech_text(clip, count=self.tech_count.get())
            else:
                self.after(0, lambda: messagebox.showwarning("Unknown effect", f"Effect `{eff}` is not implemented in the GUI."))
                self.after(0, lambda: self._set_widgets_state("normal"))
                return

            # Write result - moviepy will use ffmpeg; this may take time.
            self._set_status("Rendering... (this may take a while)")
            # Use recommended codecs for compatibility on Windows: libx264 + aac (if ffmpeg supports it)
            out_clip.write_videofile(out_path, threads=4, codec="libx264", audio_codec="aac")

            # schedule success notification on main thread
            self.after(0, lambda: messagebox.showinfo("Done", f"Render complete: {out_path}"))

            self._set_status("Render finished successfully.")
            try:
                clip.close()
            except Exception:
                pass
            try:
                out_clip.close()
            except Exception:
                pass
        except Exception as exc:
            tb = traceback.format_exc()
            print(tb, file=sys.stderr)
            self._set_status("Error during render")
            # schedule the error message on main thread
            self.after(0, lambda: messagebox.showerror("Render error", f"An error occurred during rendering:\n{exc}\n\nSee console for traceback."))
        finally:
            # Ensure UI gets re-enabled in main thread
            self.after(100, lambda: self._set_widgets_state("normal"))

    def _set_status(self, txt):
        # Schedule status set on the main thread to ensure UI updates happen there.
        try:
            self.after(0, lambda: self.status.set(txt))
        except Exception:
            # If scheduling fails for some reason, fall back to direct set (best-effort).
            try:
                self.status.set(txt)
            except Exception:
                pass
        print(txt)

    def on_close(self):
        if self.render_thread and self.render_thread.is_alive():
            if not messagebox.askyesno("Quit", "A render is in progress. Quit anyway?"):
                return
        self.destroy()

def main():
    app = YTPGenGUI()
    app.mainloop()

if __name__ == "__main__":
    main()