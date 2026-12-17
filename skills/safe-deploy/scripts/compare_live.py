"""올린 주소의 내용이 내 파일과 같은지, 같아질 때까지 확인한다.

사용: python compare_live.py https://주소/ dist/index.html [기다릴 초=180]
"""
import pathlib, sys, time, urllib.error, urllib.request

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
            print(f'같음 ({len(got)}바이트, {time.time() - start:.0f}초)')
            sys.exit(0)
        note = f'다름: 주소 {len(got)}바이트, 파일 {len(want)}바이트'
    except (urllib.error.URLError, OSError) as e:
        note = f'열지 못함: {e}'
    if time.time() - start + 10 > limit:
        print(note)
        sys.exit(1)
    time.sleep(10)
