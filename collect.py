#!/usr/bin/env python3
"""
Runyankole/Rukiga voice-command data collector.
Works on a laptop (sounddevice) and on Android in Termux (termux-microphone-record + ffmpeg).

Termux setup:   sh setup_termux.sh
Laptop setup:   pip install sounddevice numpy

Usage:
    python collect.py record --speaker S001 --dialect Rukiga --reps 5 --device "Phone model"
    python collect.py stats
    python collect.py sync          # git add + commit + push the dataset

Output layout:
    dataset/<label>/<speaker>_<nnn>.wav     16 kHz, mono, 16-bit, 1.5 s
    dataset/metadata.csv                    one row per clip
"""
import argparse
import csv
import random
import shutil
import subprocess
import tempfile
import time
import wave
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

IS_TERMUX = bool(shutil.which("termux-microphone-record"))
if not IS_TERMUX:
    import sounddevice as sd

SR = 16000
DUR = 1.5
N = int(SR * DUR)
DATA = Path("dataset")
META = DATA / "metadata.csv"
COMMANDS = Path("commands.csv")

DEFAULT_COMMANDS = """label,phrase
torch_on,TODO
torch_off,TODO
open_camera,TODO
open_whatsapp,TODO
call,TODO
volume_up,TODO
volume_down,TODO
go_home,TODO
stop,TODO
_unknown,TODO
_unknown,TODO
_unknown,TODO
_silence,(stay quiet)
"""


def load_commands():
    if not COMMANDS.exists():
        COMMANDS.write_text(DEFAULT_COMMANDS, encoding="utf-8")
        print(f"Created {COMMANDS}. Replace every TODO with the real "
              "Runyankole/Rukiga phrase, then run again.")
        raise SystemExit(0)
    with COMMANDS.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if any(r["phrase"].strip() == "TODO" for r in rows):
        print(f"Fill in the TODO phrases in {COMMANDS} first.")
        raise SystemExit(1)
    return rows


def save_wav(path, clip):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(clip.tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def crop(clip, silent):
    """Cut a long recording down to DUR seconds."""
    if len(clip) <= N:
        return np.pad(clip, (0, N - len(clip)))
    if silent:
        start = min(SR // 2, len(clip) - N)  # skip mic start-up noise
        return clip[start:start + N]
    # Otherwise take the loudest window (where the speech is).
    sq = np.concatenate(([0.0], np.cumsum(clip.astype(np.float64) ** 2)))
    energy = sq[N:] - sq[:-N]
    start = int(np.argmax(energy))
    return clip[start:start + N]


def record_laptop():
    audio = sd.rec(N, samplerate=SR, channels=1, dtype="int16")
    sd.wait()
    return audio[:, 0]


def record_termux(silent):
    tmp = Path(tempfile.gettempdir())
    raw, wav = tmp / "rec_raw.m4a", tmp / "rec_clip.wav"
    for f in (raw, wav):
        f.unlink(missing_ok=True)
    subprocess.run(["termux-microphone-record", "-q"], capture_output=True)
    subprocess.run(["termux-microphone-record", "-f", str(raw), "-l", "3",
                    "-r", "16000", "-c", "1"],
                   check=True, capture_output=True)
    time.sleep(3.4)
    subprocess.run(["termux-microphone-record", "-q"], capture_output=True)
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                        "-ar", "16000", "-ac", "1", "-f", "wav", str(wav)],
                       capture_output=True)
    if r.returncode != 0 or not wav.exists():
        raise RuntimeError("Recording failed. Is the Termux:API app installed "
                           "and microphone permission allowed?")
    return crop(read_wav(wav), silent)


def record_clip(silent):
    return record_termux(silent) if IS_TERMUX else record_laptop()


def next_index(label, speaker):
    folder = DATA / label
    return len(list(folder.glob(f"{speaker}_*.wav"))) + 1 if folder.exists() else 1


def append_meta(row):
    new = not META.exists()
    META.parent.mkdir(parents=True, exist_ok=True)
    with META.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "label", "phrase", "speaker", "dialect",
                        "device", "timestamp"])
        w.writerow(row)


def cmd_record(args):
    rows = load_commands()
    ok = input("Has the speaker agreed that their voice clips may be used to "
               "train the model? (y/n): ").strip().lower()
    if ok != "y":
        print("No consent, stopping.")
        return

    queue = [r for _ in range(args.reps) for r in rows]
    random.shuffle(queue)
    total = len(queue)
    print(f"\n{total} clips to record. Enter = record, q = quit.")
    if IS_TERMUX:
        print("Termux mode: say the phrase within ~2 s after 'speak now'.\n")

    done = 0
    while queue:
        r = queue.pop()
        label, phrase = r["label"], r["phrase"]
        silent = label == "_silence"
        while True:
            print(f"[{done + 1}/{total}]  Say:  {phrase}")
            if input("  press Enter to record > ").strip().lower() == "q":
                return
            print("  ...speak now")
            clip = record_clip(silent)
            peak = np.abs(clip).max() / 32768
            if not silent and peak < 0.05:
                print(f"  too quiet (peak {peak:.2f}), try again")
                continue
            if peak > 0.98:
                print("  clipped (too loud), move back a little and retry")
                continue
            choice = input("  Enter = keep, r = redo > ").strip().lower()
            if choice == "r":
                continue
            break

        idx = next_index(label, args.speaker)
        path = DATA / label / f"{args.speaker}_{idx:03d}.wav"
        save_wav(path, clip)
        append_meta([path.as_posix(), label, phrase, args.speaker,
                     args.dialect, args.device,
                     datetime.now().isoformat(timespec="seconds")])
        done += 1
        print("  saved\n")
    print("Session complete. Run `python collect.py sync` to upload.")


def cmd_stats(_):
    if not META.exists():
        print("No data yet.")
        return
    with META.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"Total clips: {len(rows)}")
    print("\nPer label:")
    for k, v in sorted(Counter(r["label"] for r in rows).items()):
        print(f"  {k:15s} {v}")
    print(f"\nSpeakers: {len({r['speaker'] for r in rows})}")
    for k, v in sorted(Counter(r["dialect"] for r in rows).items()):
        print(f"  {k}: {v} clips")


def cmd_sync(_):
    subprocess.run(["git", "add", "dataset", "commands.csv"], check=True)
    msg = f"data: {datetime.now():%Y-%m-%d %H:%M}"
    res = subprocess.run(["git", "commit", "-m", msg])
    if res.returncode != 0:
        print("Nothing new to commit.")
        return
    subprocess.run(["git", "push"], check=True)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("record")
    r.add_argument("--speaker", required=True, help="anonymous ID, e.g. S001")
    r.add_argument("--dialect", default="Runyankole",
                   choices=["Runyankole", "Rukiga"])
    r.add_argument("--reps", type=int, default=5)
    r.add_argument("--device", default="termux-phone" if IS_TERMUX else "laptop-mic",
                   help="mic or phone used, e.g. 'Tecno Spark 10'")
    r.set_defaults(fn=cmd_record)

    sub.add_parser("stats").set_defaults(fn=cmd_stats)
    sub.add_parser("sync").set_defaults(fn=cmd_sync)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
