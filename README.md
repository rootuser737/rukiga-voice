# rukiga-voice

Data collection and (later) an Android service for Runyankole/Rukiga voice commands.

## Collect data

On Android (Termux): install Termux + Termux:API, then run `sh setup_termux.sh`.
On a laptop: `pip install sounddevice numpy`.

```
pip install sounddevice numpy
# fill in the TODO phrases in commands.csv first
python collect.py record --speaker S001 --dialect Rukiga --reps 5 --device "Phone model"
python collect.py stats
python collect.py sync
```

Clips are saved to `dataset/<label>/<speaker>_<nnn>.wav` (16 kHz, mono, 16-bit, 1.5 s) with a row per clip in `dataset/metadata.csv`.
Use anonymous speaker IDs and get consent from every speaker. Keep this repo private.

## Roadmap
1. Data collection (this script)
2. Train a small command-spotting model, export to TFLite
3. Android foreground service + action mapper
