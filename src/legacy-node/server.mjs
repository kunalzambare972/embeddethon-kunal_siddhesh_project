// node --env-file=.env server.mjs
import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { search } from './search.mjs';

const PORT = process.env.PORT || 3000;
const HOST = process.env.HOST || '127.0.0.1'; // HOST=0.0.0.0 to open it on a phone on the same Wi-Fi

const FILES = { '/': ['public/index.html', 'text/html'], '/widget.js': ['extension/widget.js', 'text/javascript'] };

async function api({ q, region }) {
  if (!/^([A-Z]{2}(\/[A-Za-z]+)?|\/Village)?$/.test(region ?? '')) region = '';
  if (typeof q !== 'string' || !q.trim() || q.length > 300) throw new Error('Type a question (up to 300 characters)');
  return search(q.trim(), { region });
}

createServer(async (req, res) => {
  const send = (code, body, type = 'application/json') => {
    res.writeHead(code, { 'Content-Type': `${type}; charset=utf-8` });
    res.end(type === 'application/json' ? JSON.stringify(body) : body);
  };
  try {
    if (req.method === 'GET' && FILES[req.url]) {
      const [file, type] = FILES[req.url];
      return send(200, readFileSync(new URL(file, import.meta.url)), type);
    }
    // Requiring JSON means other websites can't call this from a browser (CORS preflight fails).
    if (req.method !== 'POST' || req.url !== '/api/search' || !req.headers['content-type']?.startsWith('application/json'))
      return send(404, { error: 'Not found' });
    let raw = '';
    for await (const chunk of req) { raw += chunk; if (raw.length > 2_000) return send(413, { error: 'Too large' }); }
    const { ranked, ...result } = await api(JSON.parse(raw));
    send(200, result);
  } catch (e) {
    console.error(e.message);
    // Our own messages are safe to show; API and system errors are not.
    const own = e.message.startsWith('Type');
    send(own ? 400 : 500, { error: own ? e.message : 'Search failed. Please try again.' });
  }
}).listen(PORT, HOST, () => console.log(`Open http://localhost:${PORT}`));
