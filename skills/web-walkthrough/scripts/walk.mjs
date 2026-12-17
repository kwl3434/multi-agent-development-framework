// 흐름 파일대로 웹 서비스를 화면 크기·언어별로 여러 번 써 보고 문제를 모은다.
// Walk through a web service at several screen sizes and languages and collect problems.
// usage: node walk.mjs flow.mjs --project folder --url address --out shots [--only size/lang/run] [--live]
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

// Korean output for Korean installs (and installs older than MADF), English for everyone else.
const korean = () => {
  let lang = process.env.MADF_LANG;
  try {
    lang ||= readFileSync(join(process.env.AI_SETUP_HOME || homedir(), '.ai-setup', 'lang'), 'utf8');
  } catch {
    // not saved: Korean, as before
  }
  return (lang || 'ko').trim().toLowerCase().startsWith('ko');
};
const KO = korean();
const m = (ko, en) => (KO ? ko : en);
// Labels produced inside the page, where m() is not available
const EN = {
  '가로 넘침': 'overflow', 말줄임표: 'ellipsis', '글자 잘림': 'clipped text', '안 보임': 'not visible', '화면 밖': 'off screen',
  '화면 오류': 'page error', '요청 실패': 'request failed', '콘솔 오류': 'console error', 막힘: 'stuck',
};

const stop = (message) => {
  console.error(message);
  process.exit(2);
};

let args;
try {
  args = parseArgs({
    allowPositionals: true,
    options: {
      project: { type: 'string', default: '.' },
      url: { type: 'string' },
      out: { type: 'string' },
      only: { type: 'string' },
      live: { type: 'boolean', default: false },
    },
  });
} catch (e) {
  stop(e.message);
}
const { values: opt, positionals } = args;
if (!positionals[0] || !opt.url || !opt.out) {
  stop('usage: node walk.mjs flow.mjs --project folder --url address --out shots [--only size/lang/run] [--live]');
}
if (!URL.canParse(opt.url)) stop(m('주소가 잘못됐습니다: ', 'Invalid address: ') + opt.url);
const isLocal = ['localhost', '127.0.0.1', '[::1]'].includes(new URL(opt.url).hostname);
if (!isLocal && !opt.live) {
  stop(m('내 컴퓨터 주소가 아닙니다. 실제 서비스에서 돌려도 되는지 확인하고 --live를 붙이세요.', 'This is not a local address. Make sure it is fine to run on the live service, then add --live.'));
};

const require = createRequire(join(resolve(opt.project), 'package.json'));
let chromium;
for (const name of ['@playwright/test', 'playwright', 'playwright-core']) {
  try {
    chromium ??= require(name).chromium;
  } catch {
    // 다음 이름을 찾는다
  }
}
if (!chromium) stop(m('Playwright가 없습니다: ', 'Playwright not found: ') + resolve(opt.project));

const plan = (await import(pathToFileURL(resolve(positionals[0])))).default;
if (typeof plan?.flow !== 'function') stop(m('흐름 파일에 export default { flow }가 없습니다.', 'The flow file has no export default { flow }.'));
const sizes = plan.sizes ?? [
  ['PC', 1280, 900],
  [m('노트북', 'laptop'), 1278, 800],
  [m('휴대폰', 'phone'), 375, 812],
];
const jobs = sizes
  .flatMap(([name, width, height]) =>
    (plan.langs ?? ['ko']).flatMap((lang) =>
      Array.from({ length: plan.runs ?? 1 }, (_, i) => ({ size: { name, width, height }, lang, run: i + 1 })),
    ),
  )
  .map((job) => ({ ...job, id: `${job.size.name}/${job.lang}/${job.run}` }))
  .filter((job) => !opt.only || job.id === opt.only || job.id.startsWith(`${opt.only}/`));
if (!jobs.length) stop(m('맞는 조합이 없습니다: ', 'No matching combination: ') + opt.only);

let browser;
for (const channel of ['chrome', 'msedge', undefined]) {
  browser ??= await chromium.launch({ channel }).catch(() => null);
}
if (!browser) stop(m('열 수 있는 브라우저가 없습니다.', 'No browser could be opened.'));
mkdirSync(opt.out, { recursive: true });

// 조합마다 같은 무작위 값이 나오게 한다 (내 컴퓨터 주소에서만)
const fixRandom = (seed) => {
  let a = seed;
  const next = () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return (t ^ (t >>> 14)) >>> 0;
  };
  Math.random = () => next() / 2 ** 32;
  Crypto.prototype.getRandomValues = (array) => {
    const bytes = new Uint8Array(array.buffer, array.byteOffset, array.byteLength);
    for (let i = 0; i < bytes.length; i++) bytes[i] = next() & 255;
    return array;
  };
};

// 지금 화면에서 눈에 걸리는 문제를 찾는다
const inspect = (see) => {
  const found = [];
  const label = (e) => {
    const cls = typeof e.className === 'string' && e.className.trim() ? `.${e.className.trim().split(/\s+/).join('.')}` : '';
    return `${e.tagName.toLowerCase()}${cls} "${(e.innerText ?? '').trim().replace(/\s+/g, ' ').slice(0, 30)}"`;
  };
  const width = document.documentElement.clientWidth;
  const over = document.documentElement.scrollWidth - width;
  if (over > 1) {
    const wide = [...document.body.querySelectorAll('*')].filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width && r.right + scrollX > width + 1 && !e.ownerSVGElement;
    });
    const inner = wide.filter((e) => !wide.some((o) => o !== e && e.contains(o)));
    found.push(['가로 넘침', `${over}px, ${inner.slice(0, 2).map(label).join(', ')}`, over]);
  }
  for (const e of document.querySelectorAll('button, [role=button], a')) {
    const r = e.getBoundingClientRect();
    const style = getComputedStyle(e);
    const hides = style.overflowX !== 'visible';
    // 1~2px짜리는 화면 낭독기용으로 숨긴 것이다
    const cut = e.scrollWidth - e.clientWidth;
    if (r.width > 2 && r.height > 2 && hides && cut > 1) {
      found.push([style.textOverflow === 'ellipsis' ? '말줄임표' : '글자 잘림', label(e), cut]);
    }
  }
  for (const selector of see) {
    const e = [...document.querySelectorAll(selector)].find((x) => x.checkVisibility() && x.getBoundingClientRect().width);
    if (!e) {
      found.push(['안 보임', selector]);
      continue;
    }
    const r = e.getBoundingClientRect();
    if (r.top < -1 || r.left < -1 || r.bottom > innerHeight + 1 || r.right > innerWidth + 1) {
      found.push(['화면 밖', `${selector} (아래 끝 ${Math.round(r.bottom)}px, 화면 높이 ${innerHeight}px)`, Math.max(r.bottom - innerHeight, r.right - innerWidth, -r.top, -r.left)]);
    }
  }
  return found;
};

const problems = new Map();
const blocked = new Set();
let checks = 0;
let finished = 0;

for (const job of jobs) {
  const context = await browser.newContext({
    viewport: { width: job.size.width, height: job.size.height },
    locale: job.lang,
    serviceWorkers: 'block',
  });
  const file = (name) => join(opt.out, `${job.id}-${name}`.replace(/[^\p{L}\p{N}.-]+/gu, '_') + '.png');
  let step = m('시작', 'start');
  // 같은 문제는 한 줄로 묶고 가장 심한 경우를 남긴다. 새로 찾았거나 더 심하면 true
  const add = (kind, detail, shot, size = 0) => {
    if (!KO) {
      kind = EN[kind] ?? kind;
      detail = detail.replace('(아래 끝 ', '(bottom ').replace(', 화면 높이 ', ', screen height ');
    }
    // 언어마다 다른 글자와 숫자는 빼고 같은 문제인지 본다
    const key = `${kind}|${detail.replace(/"[^"]*"|\d+/g, '#')}`;
    const p = problems.get(key) ?? { kind, size: -1, jobs: new Set(), steps: new Set() };
    problems.set(key, p);
    p.jobs.add(job.id);
    p.steps.add(step);
    if (size <= p.size) return false;
    Object.assign(p, { detail, shot, size, worst: job.id });
    return true;
  };
  try {
    if (isLocal) {
      const seed = [...job.id].reduce((n, c) => (Math.imul(n, 31) + c.codePointAt(0)) | 0, 7);
      await context.addInitScript(fixRandom, seed);
    } else {
      await context.route('**/*', (route) => {
        const request = route.request();
        if (['GET', 'HEAD', 'OPTIONS'].includes(request.method())) return route.fallback();
        blocked.add(`${request.method()} ${request.url().split('?')[0]}`);
        return route.abort('blockedbyclient');
      });
    }
    for (const pattern of plan.block ?? []) {
      await context.route(pattern, (route) => {
        blocked.add(`${route.request().method()} ${route.request().url().split('?')[0]}`);
        return route.abort('blockedbyclient');
      });
    }
    const page = await context.newPage();
    page.setDefaultTimeout(plan.timeout ?? 30_000);
    page.on('pageerror', (e) => add('화면 오류', e.message));
    page.on('response', (r) => r.status() >= 400 && add('요청 실패', `${r.status()} ${r.url().split('?')[0]}`));
    page.on('requestfailed', (r) => {
      const why = r.failure()?.errorText ?? '';
      // 화면을 옮기며 끊긴 요청과 일부러 막은 요청은 뺀다
      if (!/ABORTED|BLOCKED_BY_CLIENT/.test(why)) add('요청 실패', `${why} ${r.url().split('?')[0]}`);
    });
    page.on('console', (m) => {
      if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) add('콘솔 오류', m.text().slice(0, 200));
    });
    const check = async (name, { see = [] } = {}) => {
      step = name;
      checks++;
      const found = await page.evaluate(inspect, see);
      const shot = file(name);
      const fresh = found.map(([kind, detail, size]) => add(kind, detail, shot, size)).some(Boolean);
      if (fresh) await page.screenshot({ path: shot });
    };
    try {
      await page.goto(opt.url);
      await plan.flow({ ...job, page, check });
      finished++;
    } catch (e) {
      const shot = file(m('막힘', 'stuck'));
      add('막힘', `${m(`${step} 다음`, `after ${step}`)}: ${e.message.replace(/\u001b\[\d+m/g, '').split('\n').slice(0, 3).join(' ')}`, shot);
      await page.screenshot({ path: shot }).catch(() => {});
    }
    await page.screenshot({ path: file(m('끝', 'end')), fullPage: true }).catch(() => {});
  } finally {
    await context.close();
  }
}
await browser.close();

console.log(
  m(
    `끝까지 간 횟수 ${finished}/${jobs.length}, 화면 검사 ${checks}번, 문제 ${problems.size}가지`,
    `completed ${finished}/${jobs.length}, screen checks ${checks}, problems ${problems.size}`,
  ),
);
for (const p of problems.values()) {
  console.log(`\n[${p.kind}] ${p.detail}`);
  console.log(`  ${m('나온 곳', 'seen at')}: ${[...p.steps].join(', ')}`);
  console.log(`  ${p.jobs.size}/${jobs.length}${m('번', ' runs')}: ${[...p.jobs].join(', ')}`);
  console.log(`  ${m('가장 심한 조합', 'worst')}: ${p.worst}${p.shot ? `, ${m('캡처', 'screenshot')}: ${p.shot}` : ''}`);
}
if (blocked.size) console.log(`\n${m('막은 요청', 'blocked requests')}:\n  ${[...blocked].join('\n  ')}`);
if (!checks) stop(m('\ncheck를 한 번도 부르지 않아 화면을 검사하지 못했습니다.', '\ncheck was never called, so no screen was inspected.'));
process.exit(problems.size ? 1 : 0);
