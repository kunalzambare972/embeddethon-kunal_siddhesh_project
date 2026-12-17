// All matching. The only model in the product: Param 2 Embedding (called in embed()).
import { readFileSync, writeFileSync } from 'node:fs';
import { searchDirectory, CODES } from './directory.mjs';

const URL_ = process.env.PARAM_API_URL?.trim(), KEY = process.env.PARAM_API_KEY?.trim();
if (!URL_ || !KEY) throw new Error('Set PARAM_API_URL and PARAM_API_KEY in .env');

// Queries get a task instruction, documents get none (model card).
const INSTRUCTION = 'Retrieve text based on user query';
// Score limits, tuned with eval.mjs.
export const MIN = 0.61;       // checked list: below this, "not found"
export const SURE = 0.68;      // at or above this, and clearly ahead: show one answer
export const GAP = 0.05;       // "clearly ahead" of the second result

async function embed(input, instruction, tries = 3) {
  try {
    const r = await fetch(URL_, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${KEY}` },
      body: JSON.stringify({ model: 'param2-embedding', input, ...(instruction && { instruction }) }),
      signal: AbortSignal.timeout(60000),
    });
    if (!r.ok) throw new Error(`Embedding API ${r.status}: ${(await r.text()).slice(0, 200)}`);
    return (await r.json()).data.map(d => d.embedding);
  } catch (e) {
    if (tries <= 1) throw e;
    await new Promise(done => setTimeout(done, 2000));
    return embed(input, instruction, tries - 1);
  }
}

// Vectors are unit length, so the dot product is the cosine similarity.
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);

// The list's vectors are saved in cache.json, so a restart only embeds what changed.
const CACHE = new URL('./cache.json', import.meta.url);
const vectors = new Map();
try { for (const [k, v] of JSON.parse(readFileSync(CACHE))) vectors.set(k, v); } catch { /* first run */ }

async function vectorsFor(texts) {
  const missing = [...new Set(texts)].filter(t => !vectors.has(t));
  for (let i = 0; i < missing.length; i += 32) {
    const batch = missing.slice(i, i + 32);
    (await embed(batch)).forEach((v, k) => vectors.set(batch[k], v));
    writeFileSync(CACHE, JSON.stringify([...vectors]));
  }
}

export const catalogue = JSON.parse(readFileSync(new URL('./catalogue.json', import.meta.url)));
// Each service's name in every screen language, written in advance (names.json).
const { _order, ...translated } = JSON.parse(readFileSync(new URL('./names.json', import.meta.url)));
const names = catalogue.map(c => ({ en: c.en, mr: c.mr, ...Object.fromEntries(_order.map((lang, i) => [lang, translated[c.en][i]])) }));
const phrases = catalogue.map((c, i) => [...Object.values(names[i]), ...c.ask]);
await vectorsFor(phrases.flat());

const rank = (items) => items.sort((a, b) => b.score - a.score);

export function pick(ranked) {
  if (!ranked.length || ranked[0].score < MIN) return [];
  if (ranked[0].score >= SURE && ranked[0].score - (ranked[1]?.score ?? 0) >= GAP) return [ranked[0]];
  return ranked.filter(r => r.score >= MIN).slice(0, 3);
}

// A state or city named in the question beats the user's own location.
const NAMED_PLACES = [
  ['MH/Mumbai', /mumbai|मुंबई|\bBMC\b/i], ['MH', /maharashtra|महाराष्ट्र|\bpune\b|पुणे|nagpur|नागपूर/i],
  ['UP', /\bUP\b|[Uu]ttar [Pp]radesh|उत्तर प्रदेश|यूपी|lucknow|लखनऊ/], ['RJ', /rajasthan|राजस्थान|jaipur/i],
  ['GJ', /gujarat|गुजरात|ગુજરાત|ahmedabad/i], ['KA', /karnataka|कर्नाटक|ಕರ್ನಾಟಕ|bengaluru|bangalore/i],
  ['TN', /tamil ?nadu|तमिलनाडु|தமிழ்நாடு|chennai/i], ['DL', /\bdelhi\b|दिल्ली/i],
  ['KL', /കേരള|केरल/], ['WB', /পশ্চিমবঙ্গ|kolkata/i], ['PB', /ਪੰਜਾਬ/], ['TS', /తెలంగాణ|hyderabad/i], ['AP', /ఆంధ్ర/], ['BR', /बिहार/], ['MP', /मध्य प्रदेश/],
  ...Object.entries(CODES).map(([name, code]) => [code, new RegExp(`\\b${name}\\b`, 'i')]),
];

// Keep services for the user's place. `region` is like "UP" or "MH/Mumbai"; empty means no filtering.
function byPlace(all, region) {
  const fits = c => !c.region || !region || region === c.region || region.startsWith(c.region + '/');
  let local = all.filter(fits);
  const best = all[0];
  // no place known and the answer depends on it: ask for the state
  if (!region) return { checked: pick(all), local, askPlace: Boolean(best.region) && best.score >= MIN };
  if (!fits(best)) {
    const same = local.find(c => c.kind === best.kind && c.region);
    // the same service for the user's own state takes its place
    if (same) local = [{ ...same, score: best.score }, ...local.filter(c => c !== same)];
    // nothing like it here: say so, another state's website would be the wrong one
    else if (best.score >= MIN && (best.score - local[0].score >= GAP || local[0].score < SURE)) return { checked: [], local, missing: true };
  }
  return { checked: pick(local), local };
}

/** Only services in catalogue.json are ever suggested. */
export async function search(q, { region = '' } = {}) {
  const [qv] = await embed([q], INSTRUCTION);
  const all = rank(catalogue.map((c, i) => ({
    names: names[i], en: c.en, url: c.url, tip: c.tip, region: c.region, kind: c.kind,
    // mean of the 3 closest phrasings: one lucky phrase can't win on its own
    score: phrases[i].map(p => dot(qv, vectors.get(p))).sort((a, b) => b - a).slice(0, 3).reduce((a, b) => a + b) / 3,
  })));
  const place = NAMED_PLACES.find(([, re]) => re.test(q))?.[0] ?? region;
  const { checked, local, askPlace, missing } = byPlace(all, place);
  const shown = new Set(checked.map(c => c.url));
  const directory = searchDirectory(qv, place).filter(d => !shown.has(d.url));
  return { askPlace, missing, checked, directory, ranked: local };
}
