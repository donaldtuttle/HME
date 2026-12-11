"""Render the listening guide from audio_input.json using FFmpeg with flite and libmp3lame."""

import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

SAMPLE_RATE = 44100
TAIL = 0.23


def struck_note(pitch, duration):
    frequency = 440.0 * 2.0 ** ((pitch - 69.0) / 12.0)
    t = np.arange(round((duration + TAIL) * SAMPLE_RATE), dtype=float) / SAMPLE_RATE
    signal = np.zeros_like(t)
    for ratio, gain, decay in [(1.0, 0.82, 0.62), (3.0, 0.14, 0.19),
                               (4.04, 0.19, 0.11), (6.15, 0.045, 0.075)]:
        if frequency * ratio < SAMPLE_RATE / 2:
            signal += gain * np.exp(-t / decay) * np.sin(2 * np.pi * frequency * ratio * t)
    signal *= 1 - np.exp(-t / 0.003)
    released = np.clip((t - duration) / TAIL, 0, 1)
    signal *= 0.5 * (1 + np.cos(np.pi * released))
    return signal


def narration(text):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "flite=voice=slt:text=" + text,
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-f", "f32le", "-",
    ])
    speech = np.frombuffer(raw, dtype="<f4")
    sounded = np.flatnonzero(np.abs(speech) > 0.003)
    if not len(sounded):
        raise ValueError("FFmpeg produced no audible narration")
    margin = round(0.045 * SAMPLE_RATE)
    speech = speech[max(0, sounded[0] - margin):sounded[-1] + margin]
    return speech * (0.80 / float(np.max(np.abs(speech))))


def play_phrase(notes):
    tones = []
    for pitch, onset, duration, velocity in notes:
        if not (0 <= pitch <= 127 and onset >= 0 and duration > 0 and 0 < velocity <= 127):
            raise ValueError(f"Invalid note event: {[pitch, onset, duration, velocity]}")
        signal = struck_note(pitch, duration) * 0.76 * (velocity / 100) ** 1.25
        tones.append((round(onset * SAMPLE_RATE), signal))
    audio = np.zeros(max(start + len(tone) for start, tone in tones))
    for start, tone in tones:
        audio[start:start + len(tone)] += tone
    return audio


def render(trials, output):
    chunks = []

    def append(clip, gap):
        chunks.extend([clip, np.zeros(round(gap * SAMPLE_RATE))])

    def say(text):
        append(narration(text), 0.12)

    endings = {"A": "high G", "B": "low A"}
    say("These are simulated keyboard takes. Listen for which ending comes back.")
    for i, trial in enumerate(trials, 1):
        expected = trial["target"]
        say(f"Take {i}. The intended ending is {endings[expected]}.")
        append(play_phrase(trial["reference"]), 0.24)
        say("Only these first three notes were given as the cue.")
        append(play_phrase(trial["cue"]), 0.24)
        for method, name in (("hme", "H M E"), ("nn", "Nearest neighbor")):
            recalled = trial[method]
            picked = recalled["label"]
            if picked is None:
                say(f"{name} had a tie.")
                continue
            outcome = "correct" if picked == expected else "incorrect"
            say(f"{name}. {endings[picked]}. {outcome}.")
            append(play_phrase(recalled["notes"]), 0.24)

    audio = np.concatenate(chunks)
    audio *= 0.90 / max(1.0, np.max(np.abs(audio)))
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "f32le", "-ar", str(SAMPLE_RATE),
        "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", "-id3v2_version", "3",
        "-metadata", "title=Keyboard recall: guided comparison", str(output),
    ], input=audio.astype("<f4").tobytes(), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial_file", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(json.loads(args.trial_file.read_text(encoding="utf-8"))["trials"], args.output)
