// node --env-file=.env eval.mjs [./holdout.json]  — accuracy on questions that are not in catalogue.json
import { readFileSync } from 'node:fs';
import { search } from './search.mjs';

const tests = JSON.parse(readFileSync(new URL(process.argv[2] ?? './tests.json', import.meta.url)));
let first = 0, shown = 0, asked = 0, rejected = 0, offTopic = 0;
for (const [q, want] of tests) {
  // the test questions were written for someone in Mumbai
  const { ranked, checked: got } = await search(q, { region: process.env.REGION ?? 'MH/Mumbai' });
  const is = r => r.en.startsWith(want);
  if (want === null) {
    offTopic++;
    if (!got.length) rejected++; else console.log(`not rejected  ${ranked[0].score.toFixed(2)} ${q} -> ${ranked[0].en}`);
    continue;
  }
  asked++;
  if (is(ranked[0])) first++;
  if (got.some(is)) shown++;
  if (!is(ranked[0]) || !got.some(is)) console.log(`${got.some(is) ? 'not first ' : 'MISSED    '}  ${ranked[0].score.toFixed(2)} ${q} -> ${ranked[0].en} (wanted ${want})`);
}
console.log(`\nRight link ranked first: ${first}/${asked}\nRight link shown (1 or 3 cards): ${shown}/${asked}\nOff-topic questions rejected: ${rejected}/${offTopic}`);
