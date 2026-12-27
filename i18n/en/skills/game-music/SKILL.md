---
name: game-music
description: Compose background music for a game or app in code, measure its loudness and loop point, have an AI that can hear listen to it, and fix what it finds. Use when asked for background music, another track, or a fix for clicks or gaps when a song loops.
---

# Making game background music

## 1. Decide

First settle where the song plays, its mood, its length (usually a 1 to 2 minute loop), and the sound effects it plays under. If the project has a music tool, use it. Before using someone else's music, samples, or a composing service, check with `data-license` that it may ship in a commercial game.

## 2. Compose

- Keep the score (pitch, length, strength) apart from the instruments, so later songs match in sound. Fix the random seed so the same song comes out every time.
- Write melodies in the same scale as the sound effects. Changing the tonic, rhythm pattern, and tempo makes songs differ without clashing with the effects.
- Do not cut off notes that ring past the end. Add their tails to the start of the song, which makes the loop seamless.
- Phone speakers barely reproduce low sounds. Keep the melody between 400 Hz and 3 kHz, and avoid piercing high notes that go on for long.
- Match the loudness of the songs already in use.

## 3. Measure

```
python <skill folder>/scripts/song_check.py song.ogg --loop 0.25,101.05 --clips new-folder
```

It measures loudness and any jump or silence at the loop point, and writes two short clips of the seam. One is deliberately broken, and only the console says which. Leave out `--loop` if the game loops the whole file.

## 4. Listen

An AI that cannot hear must not claim it listened. Ask a person or an AI that accepts audio files, such as a Gemini model in Antigravity.

1. Put only the audio files in a new folder and grant read access to that folder alone. Do not let file names give away the answer.
2. Play both seam clips and ask which one is cut. If it picks wrong, disregard its other judgments too.
3. Mix in the song currently in use and score all of them by the same standard. Scores drift from one request to the next, so compare only scores given together.
4. Fix only specific complaints (which second, which sound), then have it listen again.

## 5. Put it in the app

- Ogg and MP3 files can gain silence at either end. Save a little continuing sound before and after the loop, and set the loop start and end at playback.
- Decoded audio takes about 23 MB per stereo minute (48 kHz). Do not keep every song decoded.
- Check the music switch, pausing when the app is left, playback after the first touch, and the crossfade between songs.

Send the user files to listen to and let them choose. Say that AI scores are only a guide.
