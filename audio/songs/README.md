# Songs for Zoomies

Drop an audio file in this folder (`.mp3`, `.m4a`, `.aac`, `.wav` or `.ogg`) and it appears in Zoomies after the next build.
Nothing else is needed: the build (`python3 build.py`) copies every audio file here to `docs/audio/songs/`,
writes `docs/audio/songs/songs.json` for you, and adds the list to the offline cache.

## Naming a song (optional)

Without any extra file, `my-cool_song.mp3` is shown as **My Cool Song**. To pick the title (and an artist), edit
`titles.txt` in this folder, one line per song:

```
# lines starting with # are ignored
my-cool_song.mp3 = The Real Title
other.mp3 = Another Title / Some Artist
```

* The part before `=` is the file name (upper/lower case does not matter), the part after is the title.
* Add ` / Artist` after the title if you want an artist line.
* The file is UTF-8, so Japanese titles work: `kimi.mp3 = 君の歌 / どこかのバンド`.
* Songs that are not listed keep the title made from their file name.

## Tempo overrides (optional, rarely needed)

The game listens to the song the first time it is opened (a few seconds, once per device) and finds the tempo, the beat grid
and the loud / quiet parts by itself. If a song has a tricky intro, a tempo change or a half-time feel, you can force the values in an optional
hand-written `songs.json` next to the audio files. It only needs the songs you want to change:

```json
[
  { "file": "my-cool_song.mp3", "bpm": 128, "offset": 0.32 },
  { "file": "other.mp3", "title": "Title here too", "artist": "Someone", "bpm": 90 }
]
```

* `bpm`: beats per minute (leave it out to detect it).
* `offset`: the time in seconds of any beat (for example the first kick drum). Leave it out to detect it.
* `title` / `artist` here win over `titles.txt`.

## Notes

* Songs are cached on the phone after the first time the app is online, so they also play offline. A 10 MB song is fine.
* Players can fine-tune the audio delay (Bluetooth speakers, headphones) with **Calibrate** on the Zoomies song list.
* Please only add music you have the right to use.
