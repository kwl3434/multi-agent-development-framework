"""반복 재생할 곡의 크기, 이음새, 빈 곳을 숫자로 재고, 귀로 확인할 이음새 소리를 만든다. Measure a looping song and cut clips of its loop point.

사용 · usage: python song_check.py song.ogg [more.wav ...] [--loop 0.25,101.05] [--clips folder]

wav(16비트)는 그냥 되고, 그 밖의 형식과 크기(LUFS)는 ffmpeg가 필요하다 · 16-bit wav works alone; other formats and LUFS need ffmpeg
--loop: 게임이 파일의 일부만 반복하면 그 시작과 끝(초) · start and end in seconds when the game loops only part of the file
--clips: 이어지는 곳을 담은 소리 둘을 만든다. 하나는 일부러 끊은 것이다. 어느 쪽인지는 화면에만 나온다
         writes two clips per song, one deliberately broken; only the console says which
"""
import argparse
from array import array
import math
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import wave


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv("AI_SETUP_HOME") or pathlib.Path.home()) / ".ai-setup" / "lang"
    return (os.getenv("MADF_LANG") or (saved.read_text(encoding="utf-8") if saved.is_file() else "ko")).strip().lower().startswith("ko")


KO = korean()
FFMPEG = shutil.which("ffmpeg")


def m(ko, en):
    return ko if KO else en


def load(path):
    """Mono 16-bit samples and the sample rate."""
    if path.suffix.lower() == ".wav":
        with wave.open(str(path)) as w:
            if w.getsampwidth() == 2:
                data, n, rate = array("h", w.readframes(w.getnframes())), w.getnchannels(), w.getframerate()
                return (data if n == 1 else array("h", (sum(data[i:i + n]) // n for i in range(0, len(data), n)))), rate
    if not FFMPEG:
        sys.exit(m("이 형식을 읽으려면 ffmpeg가 필요합니다: ", "ffmpeg is needed to read: ") + path.name)
    r = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "44100", "-f", "s16le", "-"], stdout=subprocess.PIPE)
    if r.returncode or not r.stdout:
        sys.exit(m("읽지 못함: ", "Could not read: ") + path.name)
    return array("h", r.stdout), 44100


def level(part):
    return 20 * math.log10(max(math.sqrt(sum(v * v for v in part) / max(1, len(part))), 1) / 32768)


def save(path, data, rate):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def check(path, clips, loop):
    x, rate = load(path)
    if loop:
        x = x[round(loop[0] * rate):round(loop[1] * rate)]
    if len(x) < rate * 2:
        sys.exit(m("2초보다 짧습니다: ", "Shorter than 2 seconds: ") + path.name)
    print("== %s  %.2f%s" % (path.name, len(x) / rate, m("초", "s")))
    if FFMPEG:
        r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
        tail = r.stderr[r.stderr.rfind("Summary:"):]
        print("  " + "  ".join("%s %s" % (k, v) for k, v in zip(("I", "LRA", "Peak"), re.findall(r"(?:I|LRA|Peak):\s+(-?[\d.]+|-inf) \S+", tail))), "(LUFS, LU, dBFS)")
    loud = sum(abs(v) >= 32700 for v in x)
    bad = []
    if loud > len(x) / 100000:
        bad.append(m("소리가 찢어질 수 있음: 최대치에 닿은 곳 %d", "possible clipping: %d samples at full scale") % loud)
    # A loop point clicks when the jump from the last sample to the first is unlike the jumps inside the song.
    steps = sorted(abs(x[i + 1] - x[i]) for i in range(0, len(x) - 1, max(1, len(x) // 200000)))
    usual, seam = steps[int(len(steps) * .999)], abs(x[0] - x[-1])
    print("  " + m("이음새 %d (곡 안의 큰 변화 %d)", "seam jump %d (large jumps inside: %d)") % (seam, usual))
    if seam > max(usual, 300):
        bad.append(m("이음새에서 딸깍할 수 있음", "the loop point may click"))
    quiet = 10 ** (-60 / 20) * 32768
    head = next((i for i, v in enumerate(x) if abs(v) > quiet), len(x)) / rate
    tail = next((i for i, v in enumerate(reversed(x)) if abs(v) > quiet), len(x)) / rate
    if head + tail > .08:
        bad.append(m("이음새에 빈 곳 %.2f초", "%.2fs of silence at the loop point") % (head + tail))
    before, after = level(x[-rate:]), level(x[:rate])
    print("  " + m("이음새 앞 1초 %.1f dB, 뒤 1초 %.1f dB", "1s before the seam %.1f dB, 1s after %.1f dB") % (before, after))
    if abs(before - after) > 9:
        bad.append(m("이음새 앞뒤 크기 차이가 큼", "the level jumps at the loop point"))
    if clips:
        clips.mkdir(parents=True, exist_ok=True)
        n = min(rate * 8, len(x) // 2)
        good, broken = x[-n:] + x[:n], x[-n:-int(rate * .35)] + array("h", bytes(2 * int(rate * .12))) + x[:n]
        names = random.sample("AB", 2)
        for name, data in zip(names, (good, broken)):
            save(clips / ("%s_%s.wav" % (path.stem, name)), data, rate)
        print("  " + m("이음새 소리: %s가 진짜, %s는 일부러 끊은 것", "clips: %s is real, %s is deliberately broken") % tuple(names))
    for b in bad:
        print("  NG " + b)
    return not bad


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("songs", nargs="+", type=pathlib.Path)
    p.add_argument("--loop", type=lambda v: tuple(map(float, v.split(","))))
    p.add_argument("--clips", type=pathlib.Path)
    a = p.parse_args()
    if a.loop and (len(a.loop) != 2 or not 0 <= a.loop[0] < a.loop[1]):
        p.error(m("--loop는 시작,끝(초)입니다.", "--loop takes start,end in seconds."))
    sys.exit(0 if all([check(s, a.clips, a.loop) for s in a.songs]) else 1)


if __name__ == "__main__":
    main()
