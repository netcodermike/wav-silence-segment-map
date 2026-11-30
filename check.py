"""Run the real command on the example and check failure behavior."""

import json
from pathlib import Path
import subprocess
import sys


def invoke(*arguments):
    result = subprocess.run([sys.executable, "app.py", *arguments], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


from io import BytesIO
import struct
import wave

from app import demo_recording, find_silence

report = invoke("--demo")
expected = [(0.0, 0.4), (1.0, 1.3), (1.8, 2.4)]
assert [(s["start_seconds"], s["end_seconds"]) for s in report["quiet_intervals"]] == expected, report
assert len(invoke("--demo", "--min-ms", "500")["quiet_intervals"]) == 1

stereo = BytesIO()
with wave.open(stereo, "wb") as recording:
    recording.setparams((2, 2, 1000, 0, "NONE", "not compressed"))
    recording.writeframes(struct.pack("<400h", *([0, 29000] * 200)))
stereo.seek(0)
assert not find_silence(stereo)["quiet_intervals"], "A loud right channel was ignored"

unsigned = BytesIO()
with wave.open(unsigned, "wb") as recording:
    recording.setparams((1, 1, 1000, 0, "NONE", "not compressed"))
    recording.writeframes(bytes([128]) * 250)
unsigned.seek(0)
assert find_silence(unsigned)["quiet_intervals"][0]["end_frame"] == 250

try:
    find_silence(BytesIO(demo_recording().getvalue()[:-8]))
except ValueError:
    pass
else:
    raise AssertionError("Accepted truncated PCM data")

invalid = subprocess.run([sys.executable, "app.py", "--demo", "--threshold", "nan"],
                         capture_output=True, text=True)
assert invalid.returncode == 2 and invalid.stderr, invalid
print("Sample and edge cases passed.")
