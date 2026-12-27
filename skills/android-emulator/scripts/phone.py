"""가상 휴대폰 하나만 골라 켜고, 누르고, 화면을 한 장에 모은다. Drive one Android emulator and collect screenshots on one board.

사용 · usage:
  python phone.py list
  python phone.py start AVD [--port 5610]
  python phone.py run SERIAL AVD --app com.a.b [--out board.png] [--shrink 3] [--columns 5] STEP ...
  python phone.py stop SERIAL AVD

STEP: install:app.apk open close tap:540,1200 swipe:540,1800,540,600,300 key:back text:hello wait:1.5 shot
실제 휴대폰은 AVD 자리에 real을 적는다 · for a real phone, write real in place of AVD
"""
import argparse
import os
import pathlib
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import time
import zlib


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv("AI_SETUP_HOME") or pathlib.Path.home()) / ".ai-setup" / "lang"
    return (os.getenv("MADF_LANG") or (saved.read_text(encoding="utf-8") if saved.is_file() else "ko")).strip().lower().startswith("ko")


KO = korean()


def m(ko, en):
    return ko if KO else en


def tool(folder, name):
    """Find an SDK program without assuming it is on PATH."""
    home = pathlib.Path.home()
    roots = [os.getenv("ANDROID_HOME"), os.getenv("ANDROID_SDK_ROOT"), os.path.join(os.getenv("LOCALAPPDATA", ""), "Android", "Sdk"),
             home / "Library/Android/sdk", home / "Android/Sdk"]
    for root in filter(None, roots):
        path = pathlib.Path(root) / folder / (name + (".exe" if os.name == "nt" else ""))
        if path.is_file():
            return str(path)
    return shutil.which(name) or sys.exit(m("안드로이드 SDK에서 찾지 못함: ", "Not found in the Android SDK: ") + name)


def adb(*args, serial=None, raw=False, limit=120):
    command = [tool("platform-tools", "adb"), *(["-s", serial] if serial else []), *args]
    r = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit)
    return r.stdout if raw else r.stdout.decode("utf-8", "replace").strip()


def devices():
    return re.findall(r"^(\S+)\t(\w+)", adb("devices"), re.M)


def avd_of(serial):
    return adb("emu", "avd", "name", serial=serial).split("\n")[0].strip() if serial.startswith("emulator-") else "real"


def guard(serial, avd):
    """Other work may own the other devices, so the name has to match before anything is touched."""
    if serial not in dict(devices()):
        sys.exit(m("연결되지 않음: ", "Not connected: ") + serial)
    found = avd_of(serial)
    if found != avd:
        sys.exit(m("%s는 %s입니다. %s가 아니라서 건드리지 않습니다.", "%s is %s, not %s. Left alone.") % (serial, found, avd))


def free(port):
    for p in (port, port + 1):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) == 0:
                return False
    return True


def start(a):
    emulator = tool("emulator", "emulator")
    known = subprocess.run([emulator, "-list-avds"], stdout=subprocess.PIPE, encoding="utf-8").stdout.split()
    if a.avd not in known:
        sys.exit(m("없는 가상 휴대폰입니다. 있는 것: ", "No such AVD. Available: ") + ", ".join(known))
    for serial, _ in devices():
        if serial.startswith("emulator-") and avd_of(serial) == a.avd:
            sys.exit(m("이미 켜져 있음: ", "Already running: ") + serial)
    port = next((p for p in ([a.port] if a.port else range(5610, 5680, 2)) if p % 2 == 0 and free(p)), None)
    if not port:
        sys.exit(m("쓸 수 있는 번호가 없습니다(짝수만 됩니다).", "No free port (even numbers only)."))
    detach = {"creationflags": 0x00000208} if os.name == "nt" else {"start_new_session": True}  # detached, own process group
    child = subprocess.Popen([emulator, "-avd", a.avd, "-port", str(port), "-no-window", "-no-audio", "-no-snapshot", "-no-boot-anim", "-gpu", "host"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detach)
    serial, began = "emulator-%d" % port, time.time()
    while adb("shell", "getprop", "sys.boot_completed", serial=serial) != "1":
        if child.poll() is not None or time.time() - began > a.wait:
            sys.exit(m("켜지지 않았습니다: ", "Did not start: ") + serial)
        time.sleep(2)
    print(serial, a.avd, "%ds" % (time.time() - began))


def stop(a):
    guard(a.serial, a.avd)
    if a.avd == "real":
        sys.exit(m("실제 휴대폰은 끄지 않습니다.", "Real phones are not turned off."))
    print(adb("emu", "kill", serial=a.serial).split("\n")[0])


def screen(serial, step):
    """Raw RGBA frame, thinned by an integer step. Avoids needing an image library."""
    data = adb("exec-out", "screencap", serial=serial, raw=True)
    width, height = struct.unpack_from("<II", data)
    pixels = memoryview(data)[len(data) - width * height * 4:].cast("I")
    return [pixels[y * width:(y + 1) * width:step].tobytes() for y in range(0, height, step)]


def board(shots, columns, path):
    """Place the frames side by side on white and write a PNG."""
    gap, white = 8, b"\xff\xff\xff\xff"
    wide = max(len(s[0]) // 4 for s in shots)
    tall = max(len(s) for s in shots)
    columns = min(columns, len(shots))
    blank = white * ((wide + gap) * columns + gap)
    rows = [blank] * gap
    for at in range(0, len(shots), columns):
        group = shots[at:at + columns]
        for y in range(tall):
            line = b"".join(white * gap + (s[y] if y < len(s) else b"").ljust(wide * 4, b"\xff") for s in group)
            rows.append(line.ljust(len(blank), b"\xff"))
        rows += [blank] * gap

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", len(blank) // 4, len(rows), 8, 6, 0, 0, 0)
    pathlib.Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + r for r in rows), 6)) + chunk(b"IEND", b""))


def numbers(value, count):
    found = [int(v) for v in value.split(",") if v.strip().isdigit()]
    if len(found) not in count:
        sys.exit(m("숫자가 맞지 않음: ", "Wrong numbers: ") + value)
    return map(str, found)


def run(a):
    if not re.fullmatch(r"[A-Za-z]\w*(\.\w+)+", a.app):
        sys.exit(m("앱 이름표가 잘못됨: ", "Bad package name: ") + a.app)
    known = "install open close tap swipe key text wait shot".split()
    steps = [s.partition(":")[::2] for s in a.steps]
    if any(name not in known for name, _ in steps):
        sys.exit(m("모르는 단계입니다. 쓸 수 있는 것: ", "Unknown step. Use: ") + " ".join(known))
    guard(a.serial, a.avd)

    def shell(*args):
        return adb("shell", *args, serial=a.serial)

    adb("logcat", "-c", serial=a.serial)
    shots, used = [], False
    for name, value in steps:
        used |= name in ("open", "tap", "swipe", "key", "text")
        if name == "install":
            result = adb("install", "-r", value, serial=a.serial, limit=300).split("\n")
            print(result[-1])
            if "Success" not in result[-1]:
                sys.exit("\n".join(result[:3]))
        elif name == "open":
            print(" ".join(re.findall(r"(?:Status|TotalTime): \S+", shell("monkey", "-p", a.app, "-c", "android.intent.category.LAUNCHER", "1"))) or "open")
        elif name == "close":
            shell("am", "force-stop", a.app)
        elif name == "tap":
            shell("input", "tap", *numbers(value, (2,)))
        elif name == "swipe":
            shell("input", "swipe", *numbers(value, (4, 5)))
        elif name == "key":
            shell("input", "keyevent", re.sub(r"\W", "", value) if value.isdigit() else "KEYCODE_" + re.sub(r"\W", "", value).upper())
        elif name == "text":
            shell("input", "text", shlex.quote(value.replace(" ", "%s")))
        elif name == "wait":
            time.sleep(min(float(value), 60))
        elif name == "shot":
            shots.append(screen(a.serial, a.shrink))
    if shots:
        board(shots, a.columns, a.out)
        print(a.out, m("화면 %d장", "%d screens") % len(shots))
    crash = [c for c in re.split(r"(?m)^(?=.*FATAL EXCEPTION)", adb("logcat", "-d", "-s", "AndroidRuntime:E", serial=a.serial)) if "Process: " + a.app in c]
    version = re.search(r"versionName=(\S+)", shell("dumpsys", "package", a.app))
    alive = bool(shell("pidof", a.app))
    print(a.app, version[1] if version else m("설치 안 됨", "not installed"), m("켜져 있음", "running") if alive else m("꺼져 있음", "not running"))
    if crash:
        print(m("앱이 꺼진 기록:", "Crash:"), "\n".join(crash[0].split("\n")[:8]))
    closed = steps and steps[-1][0] == "close"
    sys.exit(1 if crash or (used and not alive and not closed) else 0)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    s = sub.add_parser("start")
    s.add_argument("avd")
    s.add_argument("--port", type=int)
    s.add_argument("--wait", type=int, default=180)
    for name in ("stop", "run"):
        s = sub.add_parser(name)
        s.add_argument("serial")
        s.add_argument("avd")
    s.add_argument("--app", required=True)
    s.add_argument("--out", default="board.png")
    s.add_argument("--shrink", type=int, default=3)
    s.add_argument("--columns", type=int, default=5)
    s.add_argument("steps", nargs="+")
    a = p.parse_args()
    if a.action == "list":
        for serial, state in devices():
            print(serial, state, avd_of(serial) if state == "device" else "")
    else:
        {"start": start, "stop": stop, "run": run}[a.action](a)


if __name__ == "__main__":
    main()
