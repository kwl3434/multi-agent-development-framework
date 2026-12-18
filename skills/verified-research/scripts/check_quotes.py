"""조사한 값의 근거 문구가 출처 페이지에 있는지 확인한다. Check that each quote really appears on its source page.

사용 · usage: python check_quotes.py research.json... [--ok facts.json] [--bad rejected.tsv]
      [--official] [--ban domain]... [--range field=min:max]...
입력 · input: [{"id","field","value","url","quote","source"}] or {"facts": [...]}
      agy --output-format json 결과도 그대로 읽는다 · also reads agy --output-format json output as is
"""
import argparse, collections, concurrent.futures, glob, hashlib, html, ipaddress, json, os, pathlib, re, socket, sys, unicodedata, urllib.parse, urllib.request

CACHE = pathlib.Path('.cache/quotes')
LIMIT = 5_000_000


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv('AI_SETUP_HOME') or pathlib.Path.home()) / '.ai-setup' / 'lang'
    return (os.getenv('MADF_LANG') or (saved.read_text(encoding='utf-8') if saved.is_file() else 'ko')).strip().lower().startswith('ko')


KO = korean()
EN = {
    '값이나 주소 없음': 'value or address missing',
    '쓰지 않는 사이트': 'banned site',
    '공식 아님': 'not official',
    '문구가 짧음': 'quote too short',
    '페이지 못 엶': 'page not opened',
    '문구 없음': 'quote not found',
    '문구에 숫자 없음': 'number not in quote',
    '범위 밖': 'out of range',
    '값이 서로 다름': 'conflicting values',
}


def squash(s):
    return re.sub(r'[\s​ ]+', '', unicodedata.normalize('NFKC', s)).lower()


def public(url):
    """조사 결과의 주소가 내 컴퓨터나 사내망을 가리키면 열지 않는다."""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ('http', 'https') or not u.hostname:
        return False
    try:
        found = socket.getaddrinfo(u.hostname, None)
    except (OSError, UnicodeError):
        return False
    return all(ipaddress.ip_address(x[4][0].split('%')[0]).is_global for x in found)


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, newurl) if public(newurl) else None


def page(url):
    f = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if f.exists():
        return f.read_text(encoding='utf8')
    text = ''
    try:
        if public(url):
            p = urllib.parse.urlsplit(url)
            safe = urllib.parse.urlunsplit((p.scheme, p.netloc.encode('idna').decode(), urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._"), urllib.parse.quote(p.query, safe="=&%/:?@!$'()*+,;~-._"), ''))
            req = urllib.request.Request(safe, headers={'User-Agent': 'Mozilla/5.0 (compatible; quote-check)'})
            with urllib.request.build_opener(Redirect).open(req, timeout=20) as r:
                kind, raw = r.headers.get_content_type(), r.read(LIMIT)
                charset = r.headers.get_content_charset()
            if kind.startswith('text/') or 'json' in kind or 'xml' in kind:
                m = re.search(rb'charset=["\']?([\w-]+)', raw[:3000])
                for enc in (charset, m and m[1].decode(), 'utf-8', 'cp949'):
                    try:
                        text = raw.decode(enc) if enc else ''
                    except (LookupError, UnicodeDecodeError):
                        continue
                    if text:
                        break
    except (OSError, ValueError):
        return ''  # 일시 오류일 수 있어 저장하지 않는다
    if text:
        text = re.sub(r'(?is)<(script|style)\b.*?</\1>|<!--.*?-->', ' ', text)
        text = squash(html.unescape(re.sub(r'<[^>]+>', ' ', text)))
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding='utf8')
    return text


def check(x, a, ranges):
    value, quote, url = str(x.get('value', '')).strip(), str(x.get('quote', '')), str(x.get('url', ''))
    host = urllib.parse.urlsplit(url).hostname or ''
    if not value or not host:
        return '값이나 주소 없음'
    if any(host == b or host.endswith('.' + b) for b in a.ban):
        return '쓰지 않는 사이트'
    if a.official and x.get('source') != 'official':
        return '공식 아님'
    if len(squash(quote)) < 4:
        return '문구가 짧음'
    body = page(url)
    if not body:
        return '페이지 못 엶'
    if squash(quote) not in body:
        return '문구 없음'
    number = re.match(r'-?[\d,]*\.?\d+', value)
    if number:
        n = number[0].replace(',', '')
        if not re.search(r'(?<![\d.])' + re.escape(n) + r'(?![\d]|\.\d)', quote.replace(',', '')):
            return '문구에 숫자 없음'
    if x.get('field') in ranges:
        lo, hi = ranges[x['field']]
        if not number or not lo <= float(n) <= hi:
            return '범위 밖'
    return ''


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('files', nargs='+')
    p.add_argument('--ok', default='facts.json')
    p.add_argument('--bad', default='rejected.tsv')
    p.add_argument('--official', action='store_true', help='accept official sources only')
    p.add_argument('--ban', action='append', default=[], help='domain to reject')
    p.add_argument('--range', action='append', default=[], help='field=min:max')
    a = p.parse_args()
    ranges = {k: tuple(map(float, v.split(':'))) for k, v in (r.split('=', 1) for r in a.range)}
    rows = []
    for f in sorted({g for name in a.files for g in (glob.glob(name) or [name])}):
        d = json.loads(pathlib.Path(f).read_text(encoding='utf-8-sig'))
        if isinstance(d, dict):
            d = (d.get('structured_output') or d)['facts']
        rows += d
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        why = list(pool.map(lambda x: check(x, a, ranges), rows))
    seen = collections.defaultdict(set)
    for x, w in zip(rows, why):
        if not w:
            seen[x.get('id'), x.get('field')].add(squash(str(x['value'])))
    why = [w or ('값이 서로 다름' if len(seen[x.get('id'), x.get('field')]) > 1 else '') for x, w in zip(rows, why)]
    why = [w if KO else EN.get(w, w) for w in why]
    good = [x for x, w in zip(rows, why) if not w]
    pathlib.Path(a.ok).write_text(json.dumps(good, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    clean = lambda s: re.sub(r'\s+', ' ', str(s))
    pathlib.Path(a.bad).write_text(''.join('\t'.join(clean(v) for v in (w, *(x.get(k, '') for k in ('id', 'field', 'value', 'url', 'quote')))) + '\n' for x, w in zip(rows, why) if w), encoding='utf8')
    print(f'전체 {len(rows)} 통과 {len(good)}' if KO else f'total {len(rows)} passed {len(good)}')
    for w, n in collections.Counter(w for w in why if w).most_common():
        print(f'  {w} {n}')


main()
