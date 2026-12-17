// Run: node data/crawl-igod.mjs  -> data/igod-websites.csv and data/igod-schemes.csv (official IGOD directory, igod.gov.in)
// ponytail: regex over IGOD's HTML, breaks if they redesign; the count check below reports it.
import { writeFileSync } from 'node:fs';

const BASE = 'https://igod.gov.in';
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function get(url) {
  for (let i = 1; ; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(30000) });
      if (!r.ok) throw new Error(r.status);
      await sleep(150); // be gentle with a government server
      return await r.text();
    } catch (e) { if (i === 3) throw e; await sleep(3000 * i); }
  }
}
const clean = s => s.replace(/<[^>]*>/g, '').replace(/&amp;/g, '&').replace(/&#0?39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ').trim();
const parseRows = html => html.split('class="search-row').slice(1).flatMap(chunk => {
  const m = chunk.match(/<(a|div)\b([^>]*class="search-title"[^>]*)>([\s\S]*?)<\/\1>/);
  if (!m) return [];
  return [{ name: clean(m[3]), url: m[2].match(/href="([^"]*)"/)?.[1] ?? '' }];
});

const queue = [`${BASE}/categories`], seen = new Set(queue), rows = new Map(), problems = [];
async function visit(url) {
  const html = await get(url);
  for (const [, link] of html.matchAll(/href="(https:\/\/igod\.gov\.in\/[\w/]+\/(?:categories|states|organizations))"/g))
    if (!seen.has(link)) { seen.add(link); queue.push(link); }
  if (!url.endsWith('/organizations')) return;
  const found = parseRows(html);
  const count = Number(html.match(/var count = '(\d+)'/)?.[1] ?? found.length);
  // the "load more" address differs between page types, so read it from the page's own script
  const js = html.match(/url: "https:\/\/igod\.gov\.in"([\s\S]*?)start/)?.[1];
  const more = js && BASE + [...js.matchAll(/'([^']*)'/g)].map(m => m[1]).join('');
  try {
    for (let start = 25; start < count; start += 5)
      found.push(...parseRows(await get(`${more}${start}/${Math.min(5, count - start)}`)));
  } catch (e) { problems.push(`${url} (load more): ${e.message}`); } // keep what we already have
  if (found.length !== count) problems.push(`${url}: got ${found.length} of ${count}`);
  // "Integrated Government Online Directory : Legislature : Maharashtra : Local Government Bodies"
  const crumbs = clean(html.match(/<title>([\s\S]*?)<\/title>/)[1]).split(' : ').slice(1);
  const state = url.match(/\/([A-Z]{2})\/\w+\/organizations$/) ? crumbs.at(-2) : '';
  const category = crumbs.filter(c => c !== state).join(' > ');
  for (const r of found) {
    const key = `${r.name}|${r.url}`, old = rows.get(key);
    if (!old || (state && !old.state)) rows.set(key, { ...r, category, state, source: url });
  }
}

let done = 0;
async function worker() {
  for (let url; (url = queue.shift()) || active; ) {
    if (!url) { await sleep(200); continue; }
    active++;
    try { await visit(url); } catch (e) { problems.push(`${url}: ${e.message}`); }
    active--;
    if (++done % 50 === 0) console.log(`${done} pages, ${rows.size} rows, ${queue.length} queued`);
  }
}
let active = 0;
await Promise.all([worker(), worker(), worker()]);

const q = s => `"${(/^[=+\-@]/.test(s) ? "'" + s : s).replace(/"/g, '""')}"`; // no spreadsheet formulas
const sorted = [...rows.values()].sort((a, b) => (a.category + a.state + a.name).localeCompare(b.category + b.state + b.name));
const save = (file, list) => writeFileSync(new URL(file, import.meta.url),
  '\uFEFF' + ['Name,Category,State,Website,IGOD page', ...list.map(r => [r.name, r.category, r.state, r.url, r.source].map(q).join(','))].join('\r\n') + '\r\n');
save('./igod-websites.csv', sorted);
save('./igod-schemes.csv', sorted.filter(r => /Schemes/.test(r.category)));
console.log(`done: ${rows.size} rows, ${sorted.filter(r => r.url).length} with a website, ${done} listing pages`);
console.log(problems.length ? `${problems.length} problems:\n${problems.join('\n')}` : 'no problems');
