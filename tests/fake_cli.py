"""Stands in for the three CLIs. Output shapes were copied from Claude Code 2.1.349, Codex 0.177.4 and agy 1.5.32.

usage: fake_cli.py <claude|codex|antigravity> [real arguments]
FAKE_DIR/<name>.json holds a list of steps; each call uses up one, and an empty list means a plain success.
"""
import json
import os
from pathlib import Path
import sys
import time

name, args = sys.argv[1], sys.argv[2:]
folder = Path(os.environ["FAKE_DIR"])
if "status" in args or "--status" in args:
    sys.exit(1 if (folder / (name + ".loggedout")).exists() else 0)
start = time.time()
script = folder / (name + ".json")
steps = json.loads(script.read_text(encoding="utf-8")) if script.exists() else []
step = steps.pop(0) if steps else {}
if script.exists():
    script.write_text(json.dumps(steps), encoding="utf-8")
prompt = args[args.index("-p") + 1] if name == "antigravity" else sys.stdin.buffer.read().decode("utf-8")
for path, content in step.get("write", {}).items():
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(content, encoding="utf-8")
time.sleep(step.get("sleep", 0))
text = step.get("text", "answer from " + name)
if "Review another agent's work" in prompt and "text" not in step:
    text = 'Looks fine. {"verdict": "approve", "issues": []}'
bad = step.get("fail", "")
if "raw" in step:
    out = step["raw"]
elif name == "claude":
    out = json.dumps({"type": "result", "subtype": "success", "is_error": bool(bad), "result": bad or text, "total_cost_usd": 0.01,
                      "usage": {"input_tokens": 2, "cache_creation_input_tokens": 8, "cache_read_input_tokens": 90, "output_tokens": 5}})
elif name == "codex":
    end = {"type": "turn.failed", "error": {"message": bad}} if bad else {
        "type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 60, "output_tokens": 5}}
    out = "\n".join(map(json.dumps, [{"type": "thread.started"}, {"type": "item.completed", "item": {"type": "agent_message", "text": text}}, end]))
else:
    out = json.dumps({"status": "ERROR" if bad else "SUCCESS", "error": bad, "response": text,
                      "usage": {"input_tokens": 100, "output_tokens": 5, "cache_read_tokens": 0}})
sys.stdout.buffer.write(out.encode("utf-8"))
sys.stderr.write(step.get("stderr", ""))
# One file per process: simultaneous appends to a shared file can overwrite each other on Windows.
with open(folder / ("call-%020d-%d.log" % (int(start * 1e6), os.getpid())), "w", encoding="utf-8") as log:
    log.write(json.dumps({"name": name, "args": args, "prompt": prompt, "start": start, "end": time.time(), "env": sorted(os.environ)}))
sys.exit(step.get("exit", 0))
