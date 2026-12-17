#!/data/data/com.termux/files/usr/bin/sh
# One-time setup for rukiga-voice data collection in Termux.
# Install the "Termux:API" app (same source as Termux, e.g. F-Droid) BEFORE running this.

set -e
pkg update -y
pkg install -y python python-numpy termux-api ffmpeg git

# Optional: lets you access phone storage (~/storage) to copy files in/out.
termux-setup-storage || true

echo
echo "Next:"
echo "  1. Android Settings > Apps > Termux:API > Permissions > allow Microphone"
echo "  2. git clone https://github.com/rootuser737/rukiga-voice.git"
echo "  3. cd rukiga-voice && python collect.py record --speaker S001 --dialect Rukiga"
echo
echo "Quick mic test:"
echo "  termux-microphone-record -f /data/data/com.termux/files/usr/tmp/t.m4a -l 2"
