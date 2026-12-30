const ALPHABET = '23456789ABCDEFGHJKMNPQRSTUVWXYZ';
const DEFAULT_MODE_NOTE = 'Preview nonce generated locally — connect a live ClaimProof backend URL to persist signed verification links.';
let lastMsgs = { en: '', de: '' };

function makeNonce() {
  const arr = new Uint8Array(6);
  crypto.getRandomValues(arr);
  const chars = Array.from(arr, (b) => ALPHABET[b % ALPHABET.length]).join('');
  return `${chars.slice(0, 3)}-${chars.slice(3)}`;
}

document.getElementById('sp-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const order = document.getElementById('sp-order').value.trim();
  const platform = document.getElementById('sp-platform').value;
  if (!order) return;
  const nonce = makeNonce();
  lastMsgs = {
    en: `Hi! Sorry to hear there was an issue with your ${platform.toUpperCase()} order ${order}. To resolve your refund or replacement right away (no app needed), please record a quick 5-second live camera clip showing the item, shipping label, and code ${nonce}: [paste-live-case-link]`,
    de: `Hallo! Es tut uns leid, dass es ein Problem mit Ihrer ${platform.toUpperCase()}-Bestellung ${order} gab. Für eine schnelle Lösung öffnen Sie bitte diesen 5-Sekunden-Live-Kamera-Check (ohne App) und zeigen Artikel, Versandlabel & Code ${nonce}: [live-fall-link-einfuegen]`,
  };
  document.getElementById('sp-nonce').textContent = nonce;
  document.getElementById('sp-reply').value = `${lastMsgs.en}\n\n(${DEFAULT_MODE_NOTE})`;
  document.getElementById('sp-out').classList.remove('hidden');
  if (chrome.storage?.local) {
    chrome.storage.local.set({ lastDraft: { order, platform, nonce, at: new Date().toISOString() } }).catch(() => undefined);
  }
});

document.getElementById('sp-copy-en').addEventListener('click', () => {
  if (lastMsgs.en && navigator.clipboard) navigator.clipboard.writeText(lastMsgs.en);
});
document.getElementById('sp-copy-de').addEventListener('click', () => {
  if (lastMsgs.de && navigator.clipboard) navigator.clipboard.writeText(lastMsgs.de);
});
