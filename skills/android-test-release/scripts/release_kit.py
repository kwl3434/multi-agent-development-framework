"""안드로이드 앱 묶음(AAB) 속을 검사하고, 사용자가 직접 서명할 폴더를 만든다. Check an Android App Bundle and prepare a signing folder.

사용 · usage:
  python release_kit.py check app.aab [--package com.a.b] [--version 1.2.0] [--code 12] [--ids release.properties] [--notes notes.txt]
  python release_kit.py kit app.aab OUT --name myapp-1.2.0-12 --key ~/keys/upload.jks [--new-key] [--notes notes.txt]

--ids: ca-app-pub-... 번호가 든 파일. 번호는 출력하지 않는다 · file holding the real ad IDs, which are never printed
"""
import argparse
import os
import pathlib
import re
import shutil
import sys
import zipfile

TEST_ADS = b"ca-app-pub-3940256099942544"  # Google's public test publisher
NOTE_LIMIT = 500


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv("AI_SETUP_HOME") or pathlib.Path.home()) / ".ai-setup" / "lang"
    return (os.getenv("MADF_LANG") or (saved.read_text(encoding="utf-8") if saved.is_file() else "ko")).strip().lower().startswith("ko")


KO = korean()


def m(ko, en):
    return ko if KO else en


def fields(data):
    """Yield (number, value) from one protobuf message. Only what a bundle manifest needs."""
    at = 0

    def varint():
        nonlocal at
        value = shift = 0
        while True:
            byte = data[at]
            at += 1
            value |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                return value

    while at < len(data):
        tag = varint()
        kind = tag & 7
        if kind == 0:
            yield tag >> 3, varint()
        elif kind == 2:
            size = varint()
            yield tag >> 3, data[at:at + size]
            at += size
        else:
            at += {1: 8, 5: 4}[kind]


def manifest(data):
    """Attributes of the <manifest> and <application> elements (aapt.pb.XmlNode)."""
    found = {}

    def element(node):
        parts = list(fields(dict(fields(node)).get(1, b"")))
        name = dict(parts).get(3, b"").decode()
        for number, value in parts:
            if number == 4:
                attribute = dict(fields(value))
                found[name + "." + attribute.get(2, b"").decode()] = attribute.get(3, b"").decode("utf-8", "replace")
        if name == "manifest":
            for number, value in parts:
                if number == 5:
                    element(value)

    element(data)
    return found


def read_notes(path):
    """Play Console format: <ko-KR> newline text newline </ko-KR>. Returns {language: length} and problems."""
    text = pathlib.Path(path).read_text(encoding="utf-8-sig")
    notes = {lang: len(body.strip()) for lang, body in re.findall(r"<([A-Za-z0-9-]+)>(.*?)</\1>", text, re.S)}
    bad = ["%s %d > %d" % (lang, size, NOTE_LIMIT) for lang, size in notes.items() if size > NOTE_LIMIT]
    bad += [lang + m(" 비어 있음", " is empty") for lang, size in notes.items() if not size]
    left = re.sub(r"<([A-Za-z0-9-]+)>.*?</\1>", "", text, flags=re.S).strip()
    if left or not notes:
        bad.append(m("언어 표시가 맞지 않음", "language tags do not match"))
    return notes, bad


def check(a):
    rows = []
    with zipfile.ZipFile(a.bundle) as z:
        names = z.namelist()
        if "base/manifest/AndroidManifest.xml" not in names:
            sys.exit(m("앱 묶음(AAB)이 아닙니다.", "Not an Android App Bundle."))
        info = manifest(z.read("base/manifest/AndroidManifest.xml"))
        blob = b"\0".join(z.read(n) for n in names if re.search(r"\.(dex|xml|pb|arsc)$", n))
        big = sorted(((z.getinfo(n).compress_size, n) for n in names), reverse=True)[:3]
    package, version, code = (info.get("manifest." + k, "?") for k in ("package", "versionName", "versionCode"))
    print("%s  %s (%s)  %.1f MB" % (package, version, code, os.path.getsize(a.bundle) / 1e6))
    print("  " + ", ".join("%s %.1f MB" % (n.split("/")[-1], size / 1e6) for size, n in big))
    for label, want, got in ((m("앱 이름표", "package"), a.package, package), (m("버전 이름", "version name"), a.version, version),
                             (m("버전 번호", "version code"), a.code, code)):
        if want:
            rows.append((label, want == got))
    rows.append((m("디버그용이 아님", "not debuggable"), info.get("application.debuggable", "false") != "true"))
    if a.ids:
        ids = set(re.findall(rb"ca-app-pub-\d{16}[~/]\d+", pathlib.Path(a.ids).read_bytes()))
        rows.append((m("진짜 광고 번호 %d개가 모두 들어 있음", "all %d real ad IDs present") % len(ids), bool(ids) and all(i in blob for i in ids)))
        rows.append((m("구글 시험 광고 번호가 섞이지 않음", "no Google test ad IDs"), TEST_ADS not in blob))
    if a.notes:
        notes, bad = read_notes(a.notes)
        rows.append((m("출시 노트 ", "release notes ") + ", ".join("%s %d" % x for x in notes.items()) + "".join(" / " + b for b in bad), not bad))
    for label, ok in rows:
        print("OK" if ok else "NG", label)
    signed = any(re.match(r"META-INF/[^/]+\.(RSA|DSA|EC)$", n) for n in names)
    print("- " + (m("서명됨", "signed") if signed else m("아직 서명 안 됨", "not signed yet")))
    return all(ok for _, ok in rows)


PS1 = r"""# @TITLE@
$ErrorActionPreference = 'Continue'
$key = [Environment]::ExpandEnvironmentVariables('@KEY@'); $in = Join-Path $PSScriptRoot 'app-unsigned.aab'; $out = Join-Path $PSScriptRoot '@NAME@.aab'
$homes = @($env:JAVA_HOME) + @(Get-ChildItem "$env:USERPROFILE\.jdks", "$env:ProgramFiles\Java", "$env:ProgramFiles\Eclipse Adoptium", "$env:ProgramFiles\Android\Android Studio\jbr" -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) + @("$env:ProgramFiles\Android\Android Studio\jbr")
$bin = $homes | Where-Object { $_ -and (Test-Path (Join-Path $_ 'bin\jarsigner.exe')) } | Select-Object -First 1 | ForEach-Object { Join-Path $_ 'bin' }
function Stop-Here($text) { Write-Host $text -ForegroundColor Red; exit 1 }
if (-not $bin) { Stop-Here '@NOJDK@' }
if (-not (Test-Path -LiteralPath $in)) { Stop-Here '@NOFILE@' }
if (-not (Test-Path -LiteralPath $key)) {
    if ('@NEWKEY@' -ne 'yes') { Write-Host $key; Stop-Here '@NOKEY@' }
    New-Item -ItemType Directory -Force (Split-Path $key) | Out-Null
    Write-Host '@MAKEKEY@' -ForegroundColor Yellow
    & "$bin\keytool.exe" -genkeypair -keystore $key -storetype PKCS12 -alias upload -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Upload'
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $key)) { Stop-Here '@FAILED@' }
}
Write-Host '@ASK@' -ForegroundColor Yellow
& "$bin\jarsigner.exe" -keystore $key -signedjar $out $in upload | Out-Null
if ($LASTEXITCODE -ne 0) { if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out }; Stop-Here '@FAILED@' }
$check = & "$bin\jarsigner.exe" '-J-Duser.language=en' -verify $out | Out-String
if ($LASTEXITCODE -ne 0 -or $check -notmatch 'jar verified') { Stop-Here '@FAILED@' }
Write-Host '@DONE@' -ForegroundColor Green
Write-Host "  $out"
Write-Host '@BACKUP@'
Write-Host "  $key"
"""

SH = r"""#!/bin/sh
# @TITLE@
cd "$(dirname "$0")" || exit 1
key="@KEY@"; out="@NAME@.aab"
stop() { echo "$1" >&2; exit 1; }
[ -n "$JAVA_HOME" ] && PATH="$JAVA_HOME/bin:$PATH"
command -v jarsigner >/dev/null || stop '@NOJDK@'
[ -f app-unsigned.aab ] || stop '@NOFILE@'
if [ ! -f "$key" ]; then
  [ '@NEWKEY@' = yes ] || { echo "$key"; stop '@NOKEY@'; }
  mkdir -p "$(dirname "$key")"; echo '@MAKEKEY@'
  keytool -genkeypair -keystore "$key" -storetype PKCS12 -alias upload -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Upload' || stop '@FAILED@'
fi
echo '@ASK@'
jarsigner -keystore "$key" -signedjar "$out" app-unsigned.aab upload >/dev/null || { rm -f "$out"; stop '@FAILED@'; }
jarsigner -J-Duser.language=en -verify "$out" | grep -q 'jar verified' || stop '@FAILED@'
echo '@DONE@'; echo "  $PWD/$out"; echo '@BACKUP@'; echo "  $key"
"""


def kit(a):
    out = pathlib.Path(a.out)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.name):
        sys.exit(m("--name에는 영문, 숫자, 점, 밑줄, 붙임표만 씁니다.", "--name may only contain letters, digits, dots, underscores and hyphens."))
    if re.search(r"[\"'`$\r\n]", a.key):
        sys.exit(m("--key 경로에 따옴표나 $를 쓸 수 없습니다.", "--key must not contain quotes or $."))
    if out.exists() and any(out.iterdir()):
        sys.exit(m("폴더가 비어 있지 않습니다. 이미 서명한 파일이 있을 수 있어 덮어쓰지 않습니다: ",
                   "The folder is not empty. It may hold a signed file, so nothing was overwritten: ") + str(out))
    if a.notes and read_notes(a.notes)[1]:
        sys.exit(m("출시 노트를 먼저 고치세요: ", "Fix the release notes first: ") + ", ".join(read_notes(a.notes)[1]))
    text = {
        "TITLE": m("앱 묶음에 서명한다. 비밀번호는 이 창에서만 입력하고 저장하지 않는다.", "Signs the app bundle. The password is typed in this window only and never saved."),
        "NOJDK": m("서명 도구(JDK)를 찾지 못했습니다.", "No JDK with jarsigner was found."),
        "NOFILE": m("app-unsigned.aab 파일이 없습니다. 폴더째로 옮겼는지 확인하세요.", "app-unsigned.aab is missing. Move the whole folder together."),
        "NOKEY": m("위 자리에 서명 열쇠가 없습니다. 처음 올릴 때 쓴 열쇠를 넣고 다시 실행하세요.", "The upload key is not at the path above. Put back the key used for the first upload and run this again."),
        "MAKEKEY": m("새 서명 열쇠를 만듭니다. 비밀번호를 정해 두 번 입력하고 꼭 적어 두세요. 입력해도 화면에는 보이지 않습니다.", "Creating a new upload key. Choose a password, type it twice and write it down. Nothing appears while you type."),
        "ASK": m("서명 비밀번호를 입력하세요. 입력해도 화면에는 보이지 않습니다.", "Type the signing password. Nothing appears while you type."),
        "FAILED": m("서명하지 못했습니다. 비밀번호를 확인하고 다시 실행하세요.", "Signing failed. Check the password and run this again."),
        "DONE": m("다 됐습니다. 콘솔에 올릴 파일:", "Done. Upload this file to the console:"),
        "BACKUP": m("열쇠 파일은 다른 곳에도 복사해 두세요:", "Keep a backup copy of the key file:"),
        "NEWKEY": "yes" if a.new_key else "no", "NAME": a.name,
    }

    def fill(script, key):
        for word, value in dict(text, KEY=key).items():
            script = script.replace("@" + word + "@", value)
        return script

    home = re.match(r"~[\\/](.*)", a.key)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.bundle, out / "app-unsigned.aab")
    if a.notes:
        shutil.copyfile(a.notes, out / "release-notes.txt")
    windows = "%USERPROFILE%\\" + home[1].replace("/", "\\") if home else a.key
    (out / "sign.ps1").write_bytes(b"\xef\xbb\xbf" + fill(PS1, windows).replace("\n", "\r\n").encode("utf-8"))  # Windows PowerShell reads UTF-8 only with a BOM
    (out / "sign.bat").write_bytes(b'@echo off\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sign.ps1"\r\necho.\r\npause\r\n')
    (out / "sign.sh").write_bytes(fill(SH, "$HOME/" + home[1] if home else a.key).encode("utf-8"))
    os.chmod(out / "sign.sh", 0o755)
    print(out)
    print(m("Windows는 sign.bat을 두 번 누르고, macOS와 Linux는 sh sign.sh를 실행합니다.", "On Windows double-click sign.bat. On macOS or Linux run: sh sign.sh"))
    return True


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    c = sub.add_parser("check")
    c.add_argument("bundle")
    for name in ("package", "version", "code", "ids", "notes"):
        c.add_argument("--" + name)
    k = sub.add_parser("kit")
    k.add_argument("bundle")
    k.add_argument("out")
    k.add_argument("--name", required=True)
    k.add_argument("--key", required=True)
    k.add_argument("--new-key", action="store_true")
    k.add_argument("--notes")
    a = p.parse_args()
    sys.exit(0 if (check if a.action == "check" else kit)(a) else 1)


if __name__ == "__main__":
    main()
