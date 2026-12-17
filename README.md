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

## Recorder web page (hosted on Render)
`web/index.html` is a phone-friendly recorder (preview, retake, back/next, auto-named files).
`render.yaml` publishes only the `web/` folder as a static site, so `dataset/` and `raw/` stay private.

Deploy: Render dashboard > New > Blueprint > pick this repo > Apply.
Manual alternative: New > Static Site, publish directory `web`, no build command.

Phrases live in `phrases.csv` (id,label,english,rr,reps) and are embedded in `web/index.html`.
After editing `phrases.csv`, load it in the page (Phrase list > Use this list) or re-embed it.
Exported ZIPs unpack into `dataset/<label>/<speaker>_<id>_r<take>.wav` plus `dataset/metadata_<speaker>.csv`.
