"""Run one command without a shell, with a timeout and whole-tree termination."""
from __future__ import annotations

from dataclasses import dataclass
import os
import signal
import subprocess
import threading
import time


@dataclass
class Output:
    code: int
    out: str
    err: str
    seconds: float
    timed_out: bool = False
    cancelled: bool = False


def kill_tree(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if proc.poll() is None:
        proc.kill()


def run(argv, cwd, env, stdin="", timeout=600, stop=None):
    start = time.monotonic()
    flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    proc = subprocess.Popen(argv, cwd=str(cwd), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, encoding="utf-8", errors="replace", **flags)
    box = {}

    def talk():
        try:
            box["io"] = proc.communicate(stdin)
        except (OSError, ValueError) as e:
            box["io"] = ("", str(e))

    reader = threading.Thread(target=talk, daemon=True)
    reader.start()
    timed_out = cancelled = False
    while reader.is_alive():
        reader.join(0.1)
        if not reader.is_alive():
            break
        timed_out = time.monotonic() - start > timeout
        cancelled = bool(stop and stop.is_set())
        if timed_out or cancelled:
            kill_tree(proc)
            reader.join(10)
            break
    out, err = box.get("io", ("", ""))
    code = proc.poll()
    return Output(-1 if code is None else code, out or "", err or "", time.monotonic() - start, timed_out, cancelled)
