#!/usr/bin/env python3
import array
import json
import math
import os
import subprocess
import sys


INTERVAL_MS = 50
SAMPLE_RATE = 8000


def decode_mono_samples(path):
    result = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", path, "-ac", "1",
            "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1",
        ],
        check=True,
        capture_output=True,
    )
    samples = array.array("f")
    samples.frombytes(result.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def create_profile(samples):
    """Loudness envelope with real dynamics for the Adhan visualiser.

    The previous profile normalised linear RMS to its 95th percentile and
    compressed it twice, so almost the whole recording sat between 0.8 and
    1.0 and the ornament barely moved. This version works in decibels and
    spreads the range between quiet passages (15th percentile)
    and the loudest syllables (99th percentile) over 0..1 and mixes in the
    contrast to the surrounding 3 seconds, so single syllables stand out.
    """
    frame_size = SAMPLE_RATE * INTERVAL_MS // 1000
    decibels = []
    for start in range(0, len(samples), frame_size):
        frame = samples[start:start + frame_size]
        if not frame:
            break
        rms = math.sqrt(sum(value * value for value in frame) / len(frame))
        decibels.append(20 * math.log10(max(rms, 1e-5)))
    audible = sorted(value for value in decibels if value > -60)
    if not audible:
        return [0.0] * len(decibels)
    floor = audible[round((len(audible) - 1) * 0.15)]
    peak = audible[round((len(audible) - 1) * 0.99)]
    span = max(peak - floor, 1.0)
    global_level = [min(1.0, max(0.0, (value - floor) / span)) for value in decibels]

    # Local contrast: compare each frame with its +-1.5 s neighbourhood so
    # the syllables of a long, evenly loud phrase still stand out.
    window = max(1, 1500 // INTERVAL_MS)
    local_level = []
    for index, value in enumerate(decibels):
        neighbourhood = sorted(decibels[max(0, index - window):index + window + 1])
        low = neighbourhood[round((len(neighbourhood) - 1) * 0.1)]
        high = neighbourhood[round((len(neighbourhood) - 1) * 0.95)]
        local = (value - low) / max(high - low, 3.0)
        local_level.append(min(1.0, max(0.0, local)) if value > floor else 0.0)
    normalized = [
        (0.55 * g + 0.45 * l) ** 1.3 for g, l in zip(global_level, local_level)
    ]

    # Fast attack so every syllable is visible, moderate release so the
    # light flickers with the voice instead of flashing on and off.
    smoothed = []
    current = 0.0
    for target in normalized:
        factor = 0.8 if target > current else 0.35
        current += (target - current) * factor
        smoothed.append(round(current, 3))
    return smoothed


def main():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    audio_directory = os.path.join(project_root, "src", "AudioFiles")
    output_directory = os.path.join(project_root, "src", "AudioProfiles")
    os.makedirs(output_directory, exist_ok=True)
    for filename in ("adhan.mp3", "fajr_adhan.mp3"):
        source = os.path.join(audio_directory, filename)
        values = create_profile(decode_mono_samples(source))
        target = os.path.join(output_directory, f"{os.path.splitext(filename)[0]}.json")
        with open(target, "w", encoding="utf-8") as profile_file:
            json.dump({"intervalMs": INTERVAL_MS, "values": values}, profile_file, separators=(",", ":"))
            profile_file.write("\n")
        print(f"{filename}: {len(values)} values -> {target}")


if __name__ == "__main__":
    main()
