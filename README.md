<img src="assets/icon.svg" width="96" alt="">

# SongSnitch

Names any song playing on your PC, and the movie, show or game it's from.

SongSnitch listens to your computer's sound output, so it works with anything you can hear: videos, streams, games, music players. There's no microphone involved.

## Features

- Shows the title, artist, album, year, genre and label
- Finds the movie, show or game a song is known from, when there is one
- Only listens from the moment you press the button, so the previous video never gets in the way
- Lives in the system tray, using about 85 MB of memory while the window is closed
- Can keep naming songs in the background as they play
- Tells you which app the song was playing in, and can pause or resume it there
- Saves a history of everything it has caught
- Opens the song in Spotify, YouTube, YouTube Music, Apple Music, SoundCloud, Deezer or Shazam

## Download

Get `SongSnitch-1.2.0-windows-x64.zip` from the [latest release](https://github.com/llmandres/songsnitch/releases/latest), extract it anywhere and run `SongSnitch.exe`. Keep the `_internal` folder next to it.

The app isn't code signed, so Windows SmartScreen may warn you the first time.

Requires 64-bit Windows 10 or 11 and [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), which Windows 11 already includes.

## Usage

Play something and press **Name this song**.

Closing the window keeps SongSnitch in the system tray, next to the clock. Click the icon to open it again, or right-click for more:

- **Name this song** shows the result as a notification
- **Keep naming songs** identifies music as it plays
- **Quit** closes the app completely

With the window closed, SongSnitch only listens while it's naming a song or when **Keep naming songs** is on.

## Run from source

Needs Python 3.11 or newer from [python.org](https://www.python.org/downloads/).

```
git clone https://github.com/llmandres/songsnitch.git
cd songsnitch
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m songsnitch
```

After that, `SongSnitch.cmd` starts it without a console window.

To build the executable:

```
.venv\Scripts\python -m pip install -r requirements-build.txt
.venv\Scripts\pyinstaller SongSnitch.spec
```

## Privacy

Audio never leaves your computer. When Spotify or Apple Music is the only thing playing, SongSnitch reads the song name from it. Otherwise it turns a few seconds of sound into a fingerprint and sends that to Shazam. The title and artist of a match are then sent to the iTunes Search API to find where the song is from. History is stored in `.songsnitch` in your user folder.

## Limitations

- Shazam only answers about three lookups a minute. After that SongSnitch keeps the clip and waits its turn, usually less than a minute. Songs in Spotify and Apple Music usually don't need Shazam at all.
- Talking or other sounds over the music make a match less likely.
- The play/pause button appears when SongSnitch can tell which app the song came from and that app supports Windows media controls, like browsers and Spotify. Most games don't.
- If several apps play sound at once, SongSnitch hears all of them together.

## Tests

```
.venv\Scripts\python -m unittest discover -s tests -t .
```

## Credits

Built with [ShazamIO](https://github.com/shazamio/ShazamIO), [SoundCard](https://github.com/bastibe/SoundCard), [pywebview](https://github.com/r0x0r/pywebview) and [pystray](https://github.com/moses-palmer/pystray). SongSnitch is an unofficial project and isn't affiliated with Shazam or Apple.

## License

[MIT](LICENSE)
