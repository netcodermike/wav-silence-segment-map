# WAV Silence Segment Map

Find sustained quiet intervals in an uncompressed PCM WAV. Use the resulting frame and time ranges as edit markers in an audio editor.

![Sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer.

```sh
python app.py --demo
python app.py recording.wav --threshold -38 --window-ms 50 --min-ms 200
python check.py
```

The demo generates a PCM recording with two tones separated by silence. The tool measures RMS in each channel window. A window is quiet when every channel is at or below the threshold in dBFS. Adjacent quiet windows merge, and only spans that meet the minimum duration appear in the report. A shorter window produces finer boundaries.

The reader supports 8-, 16-, 24-, and 32-bit integer PCM. End frames are exclusive. The original WAV stays intact.
