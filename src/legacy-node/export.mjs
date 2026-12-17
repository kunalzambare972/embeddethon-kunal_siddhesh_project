// Every link in one file, to read or check in Excel. Run: node export.mjs  ->  all-links.csv
// The app itself reads catalogue.json and directory.json; edit those to change what it shows.
import { readFileSync, writeFileSync } from 'node:fs';

const json = f => JSON.parse(readFileSync(new URL(f, import.meta.url)));
// quote every cell; a leading = + - @ would run as a formula in Excel
const cell = v => `"${String(v ?? '').replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
const rows = [
  ['Source', 'Name', 'Marathi name', 'Website', 'State or city', 'Type'],
  ...json('./catalogue.json').map(c => ['checked list', c.en, c.mr, c.url, (c.region ?? 'All India') + (c.village ? ' (village)' : ''), c.kind]),
  ...json('./directory.json').map(d => ['government directory (not checked)', d.name, '', d.url, d.state ? d.label : 'All India', '']),
];
writeFileSync(new URL('./all-links.csv', import.meta.url), '﻿' + rows.map(r => r.map(cell).join(',')).join('\r\n') + '\r\n');
console.log(`all-links.csv: ${rows.length - 1} links`);
