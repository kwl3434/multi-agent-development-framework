"""올린 주소의 내용이 내 파일과 같은지, 같아질 때까지 확인한다. Wait until a live page matches a local file.

사용 · usage: python compare_live.py https://address/ dist/index.html [seconds=180]
"""
import os, pathlib, sys, time, urllib.error, urllib.request


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv('AI_SETUP_HOME') or pathlib.Path.home()) / '.ai-setup' / 'lang'
    return (os.getenv('MADF_LANG') or (saved.read_text(encoding='utf-8') if saved.is_file() else 'ko')).strip().lower().startswith('ko')


KO = korean()
sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) < 3:
    sys.exit(__doc__)
url, want = sys.argv[1], pathlib.Path(sys.argv[2]).read_bytes()
start, limit, note = time.time(), float(sys.argv[3]) if len(sys.argv) > 3 else 180, ''
while True:
    try:
        req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0 (compatible; deploy-check)'})
        with urllib.request.urlopen(req, timeout=20) as r:
            got = r.read()
        if got == want:
            n, s = len(got), round(time.time() - start)
            print(f'같음 ({n}바이트, {s}초)' if KO else f'match ({n} bytes, {s}s)')
            sys.exit(0)
        note = (f'다름: 주소 {len(got)}바이트, 파일 {len(want)}바이트' if KO else
                f'different: live page {len(got)} bytes, file {len(want)} bytes')
    except (urllib.error.URLError, OSError) as e:
        note = f'열지 못함: {e}' if KO else f'could not open: {e}'
    if time.time() - start + 10 > limit:
        print(note)
        sys.exit(1)
    time.sleep(10)
