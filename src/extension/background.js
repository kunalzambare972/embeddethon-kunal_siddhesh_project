// The page can't call localhost itself (CORS), so the request goes through here.
chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  fetch('http://localhost:3000/api/search', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(msg) })
    .then(r => r.json()).then(reply, () => reply({ error: 'Cannot reach the server. Is it running?' }));
  return true; // reply comes later
});
