"""단색 배경 동작 시트를 투명 띠 그림으로 자르고, 여러 그림을 한 장에 늘어놓는다. Cut a flat-background sprite sheet into transparent strips, and lay pictures side by side.

사용 · usage (Pillow가 필요하다 · needs Pillow):
  python sheet.py cut sheet.png OUT --names hero_a,hero_b --columns 4 [--cell 176x144] [--body 120] [--key ff00ff]
  python sheet.py board board.png a.png b.png ... [--columns 4] [--zoom 2]

cut: 행마다 이름 하나, 열마다 동작 하나. 첫 동작의 키를 --body에 맞추고 발을 바닥에 맞춘다
     one name per row, one pose per column; the first pose sets the scale and the feet share one ground line
"""
import argparse
import os
import pathlib
import sys

try:
    from PIL import Image, ImageChops, ImageFilter
except ImportError:
    Image = None


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv("AI_SETUP_HOME") or pathlib.Path.home()) / ".ai-setup" / "lang"
    return (os.getenv("MADF_LANG") or (saved.read_text(encoding="utf-8") if saved.is_file() else "ko")).strip().lower().startswith("ko")


KO = korean()


def m(ko, en):
    return ko if KO else en


def cutout(im, key):
    """Opaque where the picture differs from the key colour."""
    far = [ch.point(lambda v, k=k: min(255, abs(v - k))) for ch, k in zip(im.split(), key)]
    distance = ImageChops.lighter(ImageChops.lighter(far[0], far[1]), far[2])
    return distance.point(lambda v: 255 if v > 90 else 0)


def cut(a):
    names = a.names.split(",")
    key = tuple(int(a.key[i:i + 2], 16) for i in (0, 2, 4))
    cw, ch = map(int, a.cell.lower().split("x"))
    im = Image.open(a.sheet).convert("RGB")
    whole, bad = cutout(im, key), False
    mask = whole.filter(ImageFilter.MinFilter(3))  # pull the edge in one pixel to drop the coloured fringe
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clear = Image.new("RGB", im.size)
    clear.paste(im, mask=mask)
    for row, name in enumerate(names):
        poses, note = [], []
        for col in range(a.columns):
            x, y = im.width * col // a.columns, im.height * row // len(names)
            box = (x, y, im.width * (col + 1) // a.columns, im.height * (row + 1) // len(names))
            part = mask.crop(box)
            b = part.getbbox()
            if not b:
                sys.exit(m("%s %d번째 동작이 비어 있습니다.", "%s: pose %d is empty.") % (name, col + 1))
            edge = whole.crop(box).getbbox()
            if edge[0] == 0 or edge[1] == 0 or edge[2] == part.width or edge[3] == part.height:
                note.append(m("%d번째 동작이 칸 끝에 닿음", "pose %d touches its cell edge") % (col + 1))
            feet = part.crop((0, b[3] - max(1, (b[3] - b[1]) // 4), part.width, b[3])).getbbox()
            poses.append((clear.crop(box).crop(b), part.crop(b), (feet[0] + feet[2]) / 2 - b[0]))
        left = max(p[2] for p in poses)
        right = max(p[1].width - p[2] for p in poses)
        scale = min(a.body / poses[0][1].height, (ch - 2) / max(p[1].height for p in poses), (cw / 2 - 1) / max(left, right))
        strip = Image.new("RGBA", (cw * a.columns, ch))
        for col, (colour, alpha, foot) in enumerate(poses):
            size = max(1, round(alpha.width * scale)), max(1, round(alpha.height * scale))
            small = Image.merge("RGBA", (*colour.split(), alpha)).convert("RGBa").resize(size, Image.BOX).convert("RGBA")
            small.putalpha(small.getchannel("A").point(lambda v: 255 if v > 127 else 0))
            strip.paste(small, (cw * col + round(cw / 2 - foot * scale), ch - 1 - size[1]))
        strip.save(out / (name + ".png"))
        print(("NG " if note else "OK ") + name + ".png", ", ".join(note))
        bad |= bool(note)
    sys.exit(1 if bad else 0)


def board(a):
    pictures = [Image.open(p).convert("RGBA") for p in a.pictures]
    pictures = [p.resize((p.width * a.zoom, p.height * a.zoom), Image.NEAREST) for p in pictures]
    w, h, gap = max(p.width for p in pictures), max(p.height for p in pictures), 8
    columns = min(a.columns, len(pictures))
    out = Image.new("RGBA", (columns * (w + gap) + gap, -(-len(pictures) // columns) * (h + gap) + gap), "#e8e8e8")
    for i, p in enumerate(pictures):
        out.alpha_composite(p, (gap + i % columns * (w + gap), gap + i // columns * (h + gap)))
    out.convert("RGB").save(a.out)
    print(a.out, out.size)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    c = sub.add_parser("cut")
    c.add_argument("sheet")
    c.add_argument("out")
    c.add_argument("--names", required=True)
    c.add_argument("--columns", type=int, default=4)
    c.add_argument("--cell", default="176x144")
    c.add_argument("--body", type=int, default=120)
    c.add_argument("--key", default="ff00ff")
    b = sub.add_parser("board")
    b.add_argument("out")
    b.add_argument("pictures", nargs="+")
    b.add_argument("--columns", type=int, default=4)
    b.add_argument("--zoom", type=int, default=1)
    a = p.parse_args()
    if not Image:
        sys.exit(m("Pillow가 없습니다. 설치해도 되는지 먼저 물어보세요: python -m pip install Pillow", "Pillow is missing. Ask before installing it: python -m pip install Pillow"))
    (cut if a.action == "cut" else board)(a)


if __name__ == "__main__":
    main()
