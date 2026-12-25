<img src="assets/icon.svg" width="96" alt="">

# SongSnitch

Names any song playing on your PC, and the movie, show or game it's from.

SongSnitch listens to your computer's sound output, so it works with anything you can hear: videos, streams, games, music players. There's no microphone involved.

## Features

- Shows the title, artist, album, year, genre and label
- Finds the movie, show or game a song is known from, when there is one
- Keeps the last 12 seconds in memory, so you can press the button just after a song ends
- Can keep naming songs in the background as they play
- Tells you which app the song was playing in
- Saves a history of everything it has caught
- Opens the song in Spotify, YouTube or Shazam

## Requirements

- Windows 10 or 11 (64-bit)
- Python 3.11 or newer from [python.org](https://www.python.org/downloads/)
- [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), already included in Windows 11

## Install

```
git clone https://github.com/llmandres/songsnitch.git
cd songsnitch
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Usage

Double-click `SongSnitch.cmd`, or run:

```
.venv\Scripts\python -m songsnitch
```

Play something and press **Name this song**.

## Privacy

Audio never leaves your computer. SongSnitch turns a few seconds of sound into a fingerprint and sends that to Shazam. The title and artist of a match are then sent to the iTunes Search API to find where the song is from. History is stored in `.songsnitch` in your user folder.

## Limitations

- Shazam limits how many lookups you can make in a short time. If it says it's busy, wait a minute.
- Talking or other sounds over the music make a match less likely.
- If several apps play sound at once, SongSnitch hears all of them together.

## Tests

```
.venv\Scripts\python -m unittest discover -s tests -t .
```

## Credits

Built with [ShazamIO](https://github.com/shazamio/ShazamIO), [SoundCard](https://github.com/bastibe/SoundCard) and [pywebview](https://github.com/r0x0r/pywebview). SongSnitch is an unofficial project and isn't affiliated with Shazam or Apple.
