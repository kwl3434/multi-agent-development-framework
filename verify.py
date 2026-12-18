"""Verify the reviewed payload before writing user configuration."""
import hashlib
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
files = [root / f for f in ("AGENTS.md", "manage.py", "install.py", "install.sh", "install.ps1", "verify.py")]
for folder in ("skills", "madf", "i18n"):
    files.extend(p for p in (root / folder).rglob("*") if p.suffix in {".py", ".md", ".mjs", ".json"})
entries = []
for path in sorted(files, key=lambda p: p.relative_to(root).as_posix()):  # Path order differs between Windows and others
    if path.resolve() != path:
        raise SystemExit("Redirected path: " + path.name)
    digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    entries.append(digest + "  " + path.relative_to(root).as_posix())
manifest = root / "SHA256SUMS"
expected = "\n".join(entries) + "\n"
if sys.argv[1:] == ["--write"]:
    manifest.write_bytes(expected.encode())
elif not manifest.exists() or manifest.read_text(encoding="utf8") != expected:
    raise SystemExit("Integrity check failed. Inspect git diff and restore a trusted checkout.")
else:
    print("Verified", len(entries), "files")
