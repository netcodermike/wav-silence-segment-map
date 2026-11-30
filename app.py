"""Find quiet intervals in an uncompressed PCM WAV."""

import argparse
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import wave


def samples(payload, width):
    if width == 1:
        return (value - 128 for value in payload)
    if width == 2:
        return (value for value, in struct.iter_unpack("<h", payload))
    if width == 4:
        return (value for value, in struct.iter_unpack("<i", payload))
    return (int.from_bytes(payload[i:i + 3], "little", signed=True)
            for i in range(0, len(payload), 3))


def find_silence(source, threshold=-38.0, window_ms=50.0, minimum_ms=200.0):
    if not all(math.isfinite(value) for value in (threshold, window_ms, minimum_ms)):
        raise ValueError("Threshold and durations must be finite")
    if not -120 <= threshold <= 0 or not 1 <= window_ms <= 10_000 or minimum_ms <= 0:
        raise ValueError("Use a threshold from -120 to 0 dBFS, a 1–10000 ms window and a positive minimum")
    with wave.open(source, "rb") as recording:
        rate = recording.getframerate()
        channels = recording.getnchannels()
        width = recording.getsampwidth()
        if rate <= 0 or channels <= 0 or width not in (1, 2, 3, 4):
            raise ValueError("WAV must have a positive sample rate and 8-, 16-, 24-, or 32-bit samples")
        frame_count = recording.getnframes()
        window = max(1, round(rate * window_ms / 1000))
        full_scale = 2 ** (8 * width - 1)
        threshold_energy = (full_scale * 10 ** (threshold / 20)) ** 2
        spans = []
        quiet_start = None

        def close_quiet(stop):
            if quiet_start is not None and (stop - quiet_start) * 1000 >= minimum_ms * rate:
                spans.append({
                    "start_frame": quiet_start,
                    "end_frame": stop,
                    "start_seconds": round(quiet_start / rate, 6),
                    "end_seconds": round(stop / rate, 6),
                })

        for start in range(0, frame_count, window):
            count = min(window, frame_count - start)
            payload = recording.readframes(count)
            if len(payload) != count * channels * width:
                raise ValueError("WAV audio data is shorter than declared")
            energy = [0] * channels
            for index, value in enumerate(samples(payload, width)):
                energy[index % channels] += value * value
            if max(energy) <= threshold_energy * count:
                if quiet_start is None:
                    quiet_start = start
            else:
                close_quiet(start)
                quiet_start = None
        close_quiet(frame_count)
    return {"sample_rate": rate, "channels": channels, "duration_seconds": round(frame_count / rate, 6),
            "quiet_intervals": spans}


def demo_recording():
    rate = 8_000
    buffer = BytesIO()
    with wave.open(buffer, "wb") as recording:
        recording.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for duration, audible in ((.4, False), (.6, True), (.3, False), (.5, True), (.6, False)):
            frames = round(duration * rate)
            signal = [int(12_000 * math.sin(index * 2 * math.pi * 220 / rate)) if audible else 0
                      for index in range(frames)]
            recording.writeframes(struct.pack(f"<{frames}h", *signal))
    buffer.seek(0)
    return buffer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--threshold", type=float, default=-38.0, metavar="DBFS")
    parser.add_argument("--window-ms", type=float, default=50.0)
    parser.add_argument("--min-ms", type=float, default=200.0)
    args = parser.parse_args()
    if bool(args.input) == args.demo:
        parser.error("Supply one WAV path or --demo")
    try:
        source = demo_recording() if args.demo else str(args.input)
        report = find_silence(source, args.threshold, args.window_ms, args.min_ms)
    except (OSError, ValueError, wave.Error, EOFError) as error:
        parser.exit(2, f"{error or 'Invalid WAV header'}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
