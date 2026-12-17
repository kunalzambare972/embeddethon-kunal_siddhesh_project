// Floating button on government pages. Shadow DOM keeps the site's CSS out.
(() => {
  const host = document.createElement('div');
  const root = host.attachShadow({ mode: 'open' });
  const panel = document.createElement('div');
  const button = document.createElement('button');
  panel.style.cssText = 'display:none;width:min(360px,90vw);max-height:70vh;overflow:auto;background:#fff;border:2px solid #15181e;border-radius:12px;padding:12px;margin-bottom:8px;box-shadow:0 4px 20px #0004';
  button.style.cssText = 'float:right;padding:14px 18px;border:2px solid #15181e;border-radius:30px;background:#ffc914;color:#15181e;font:700 16px "Nirmala UI",system-ui;cursor:pointer;box-shadow:0 2px 8px #0006';
  button.textContent = 'विचारा / Ask';
  button.onclick = () => {
    panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
    panel.querySelector('input')?.focus();
  };
  host.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:2147483647';

  mountWidget(panel, (q, region) => chrome.runtime.sendMessage({ q, region }), { onLang: (lang, t) => { button.textContent = t.ask; } });
  // Stop the site's keyboard shortcuts from swallowing typing.
  for (const type of ['keydown', 'keyup', 'keypress']) host.addEventListener(type, e => e.stopPropagation());
  root.append(panel, button);
  document.body.append(host);
})();
