// The IGOD government directory (data/*.csv): a second, unchecked set of results.
// Build the index once:  node --env-file=.env directory.mjs
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const DIM = 512; // Param 2 vectors can be cut short with little loss (model card); keeps the index small
const here = f => new URL(f, import.meta.url);
const INFO = here('./directory.json'), VECTORS = here('./directory.bin');

// State names in the CSV to the codes used by the location menu.
export const CODES = {"Maharashtra":"MH","Uttar Pradesh":"UP","Rajasthan":"RJ","Gujarat":"GJ","Karnataka":"KA","Tamil Nadu":"TN","Delhi":"DL","Andhra Pradesh":"AP","Arunachal Pradesh":"AR","Assam":"AS","Bihar":"BR","Chhattisgarh":"CG","Goa":"GA","Haryana":"HR","Himachal Pradesh":"HP","Jharkhand":"JH","Kerala":"KL","Madhya Pradesh":"MP","Manipur":"MN","Meghalaya":"ML","Mizoram":"MZ","Nagaland":"NL","Odisha":"OD","Punjab":"PB","Sikkim":"SK","Telangana":"TS","Tripura":"TR","Uttarakhand":"UK","West Bengal":"WB","Andaman And Nicobar Islands":"AN","Chandigarh":"CH","Dadra and Nagar Haveli and Daman and Diu":"DN","Jammu And Kashmir":"JK","Ladakh":"LA","Lakshadweep":"LD","Puducherry":"PY"};

/** Cut a vector to DIM numbers and make it length 1 again. */
export function cut(v) {
  const out = Float32Array.from(v.slice(0, DIM));
  const len = Math.hypot(...out);
  return out.map(x => x / len);
}

let rows = [], vectors = new Float32Array();
if (existsSync(INFO) && existsSync(VECTORS)) {
  rows = JSON.parse(readFileSync(INFO));
  const b = readFileSync(VECTORS);
  vectors = new Float32Array(b.buffer, b.byteOffset, b.length / 4);
}

// Lowest score to show a site. Your own state's sites pass lower: filtering by state already removes most noise.
const OWN_MIN = 0.65, NATIONAL_MIN = 0.70;

/** Up to 2 sites of the user's state, then 2 national ones. `region` is like "UP", "MH/Mumbai" or "". */
export function searchDirectory(qv, region) {
  const q = cut(qv), state = region.split('/')[0];
  const own = [], national = [];
  rows.forEach((r, i) => {
    if (r.state && r.state !== state) return;
    let score = 0;
    for (let k = 0, at = i * DIM; k < DIM; k++) score += q[k] * vectors[at + k];
    if (score >= (r.state ? OWN_MIN : NATIONAL_MIN)) (r.state ? own : national).push({ title: r.name, url: r.url, state: r.state, score });
  });
  const seen = new Set();
  // the same site can be listed twice, with another address or punctuation
  const top = list => list.sort((a, b) => b.score - a.score).filter(h => {
    const keys = [h.url, h.title.toLowerCase().replace(/[\s\p{P}]/gu, '')];
    if (keys.some(k => seen.has(k))) return false;
    keys.forEach(k => seen.add(k));
    return true;
  }).slice(0, 2);
  return [...top(own), ...top(national)];
}

// ---- building the index
function parseCsv(file) {
  return readFileSync(here(file), 'utf8').replace(/^﻿/, '').split(/\r?\n/).filter(Boolean).slice(1)
    .map(line => [...line.matchAll(/("(?:[^"]|"")*"|[^,]*)(,|$)/g)].map(m => m[1].replace(/^"|"$/g, '').replace(/""/g, '"')));
}

async function embed(input, tries = 5) {
  try {
    const r = await fetch(process.env.PARAM_API_URL.trim(), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.PARAM_API_KEY.trim()}` },
      body: JSON.stringify({ model: 'param2-embedding', input }),
      signal: AbortSignal.timeout(90000),
    });
    if (!r.ok) throw new Error(`Embedding API ${r.status}`);
    return (await r.json()).data.map(d => d.embedding);
  } catch (e) {
    if (tries <= 1) throw e;
    await new Promise(done => setTimeout(done, 5000));
    return embed(input, tries - 1);
  }
}

async function build() {
  const seen = new Set();
  const list = [...parseCsv('./data/igod-schemes.csv'), ...parseCsv('./data/igod-websites.csv')].flatMap(([name, category, state, url]) => {
    const key = `${name}|${url}`;
    if (!name || !/^https?:\/\//.test(url ?? '') || seen.has(key)) return [];
    seen.add(key);
    // IGOD files central bodies under Delhi; they serve everyone
    return [{ name, state: /\(Central\)/.test(category) ? '' : CODES[state] ?? '', label: state, url }];
  });
  const out = new Float32Array(list.length * DIM);
  let next = 0, done = 0;
  const worker = async () => {
    while (next < list.length) {
      const at = next; next += 32;
      const batch = list.slice(at, at + 32);
      (await embed(batch.map(r => (r.state ? `${r.name}, ${r.label}` : r.name)))).forEach((v, k) => out.set(cut(v), (at + k) * DIM));
      done += batch.length;
      if (done % 1600 < 32) console.log(`${done}/${list.length}`);
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  writeFileSync(VECTORS, Buffer.from(out.buffer));
  writeFileSync(INFO, JSON.stringify(list));
  console.log(`indexed ${list.length} websites`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await build();
