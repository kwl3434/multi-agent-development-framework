import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from tempfile import NamedTemporaryFile


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8", "replace").rstrip("\n")


folder = Path(git("rev-parse", "--show-toplevel")) / ".ai"
if folder.resolve() != folder:
    raise SystemExit("Refusing redirected .ai")
folder.mkdir(exist_ok=True)
target = folder / "STATUS.json"
if target.exists() and json.loads(target.read_text(encoding="utf8")).get("format") != "ai-setup-v1":
    raise SystemExit("Unmanaged STATUS.json")
state = {
    "format": "ai-setup-v1",
    "utc": datetime.now(timezone.utc).isoformat(),
    "branch": git("branch", "--show-current"),
    "head": subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"],
                           capture_output=True, text=True).stdout.strip() or None,
    "changes": git("-c", "core.quotePath=false", "status", "--porcelain", "--", ":/", ":(exclude,top).ai").splitlines(),
}
with NamedTemporaryFile(mode="w", encoding="utf8", dir=folder, delete=False) as f:
    json.dump(state, f, ensure_ascii=False, indent=2)
Path(f.name).replace(target)
print(".ai/STATUS.json")
