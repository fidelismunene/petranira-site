/* Petranira Earth & Wild Expeditions - site logic.
   Renders safari packages, destinations and the minerals catalogue (with photos)
   from /data JSON, runs an assistant backed by the /api/chat function
   (Gemini, or OpenAI, with an English offline fallback), and captures leads. */
const load = (p) => fetch(p).then(r => r.ok ? r.json() : Promise.reject(p));

function money(v){ return v == null ? 'on request' : `EUR ${Number(v).toLocaleString('en')} pp`; }
function kid(v){ return v == null ? 'on request' : (typeof v === 'number' ? `EUR ${Number(v).toLocaleString('en')} pp` : v); }
function cardImg(src, alt){
  if (!src) return '';
  return `<img class="card-img" src="${src}" alt="${alt}" loading="lazy" onerror="this.remove()">`;
}

function renderSafaris(list){
  const grid = document.getElementById('safari-grid');
  grid.innerHTML = list.map(p => `
    <article class="card">
      ${cardImg(p.image, p.name)}
      <span class="tag">safari</span>
      <h3>${p.name}</h3>
      <p class="parks">${p.parks}</p>
      <p class="price">${money(p.price_pp_4)} <small>group of 4</small></p>
      <p class="price">${money(p.price_pp_6)} <small>group of 6</small></p>
      <p class="price"><small>child</small> ${kid(p.price_kid)}</p>
      ${p.extras ? `<p class="muted">${p.extras}</p>` : ''}
    </article>`).join('');
}

function renderDestinations(list){
  const grid = document.getElementById('dest-grid');
  grid.innerHTML = list.map(d => `
    <article class="card">
      ${cardImg(d.image, d.name)}
      <span class="tag">${d.type}</span>
      <h3>${d.name}</h3>
      <p>${d.blurb}</p>
      <p class="muted">${d.country} &middot; best: ${d.season}</p>
    </article>`).join('');
}

function renderMinerals(cat){
  const tb = document.querySelector('#mineral-table tbody');
  tb.innerHTML = cat.items.map(m => `
    <tr><td class="mcell">${m.image ? `<img class="mini" src="${m.image}" alt="${m.name}" loading="lazy" onerror="this.remove()">` : ''}<span>${m.name}</span></td><td>${m.origin}</td>
    <td class="num">${m.price_per_kg == null ? 'quoted' : cat.currency + ' ' + Number(m.price_per_kg).toLocaleString('en')}</td>
    <td class="muted">${m.unit_note || 'rough material'}</td></tr>`).join('');
}

/* ---- Assistant: /api/chat (Gemini or OpenAI) with an English offline fallback ---- */
let FAQ = [];
const FALLBACK_EN = "I can help with safaris, prices, lodgings, deposits, seasons, minerals and packing. For anything outside that, leave your details in the Book section and the manager will reply by email or WhatsApp within 24 hours.";
const log = () => document.getElementById('chat-log');
function say(who, text){
  const div = document.createElement('div');
  div.className = 'msg ' + who;
  div.textContent = text;
  log().appendChild(div);
  log().scrollTop = log().scrollHeight;
}
function answerOffline(q){
  const words = q.toLowerCase().split(/\W+/).filter(w => w.length > 2);
  let best = null, bestScore = 0;
  for (const f of FAQ){
    const hay = (f.q + ' ' + f.a).toLowerCase();
    const score = words.reduce((s, w) => s + (hay.includes(w) ? 1 : 0), 0);
    if (score > bestScore){ bestScore = score; best = f; }
  }
  return (best && bestScore >= 1) ? best.a : FALLBACK_EN;
}
async function ask(question){
  try{
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ question })
    });
    if (!res.ok) throw new Error('bad status');
    const data = await res.json();
    if (data && data.answer) return data.answer;
    throw new Error('no answer');
  }catch(_){
    return answerOffline(question);   // static hosting or missing model key
  }
}
document.getElementById('chat-form').addEventListener('submit', async e => {
  e.preventDefault();
  const input = document.getElementById('chat-input');
  const q = input.value.trim(); if (!q) return;
  say('user', q); input.value = '';
  const holder = document.createElement('div');
  holder.className = 'msg bot muted'; holder.textContent = 'Thinking...';
  log().appendChild(holder); log().scrollTop = log().scrollHeight;
  const a = await ask(q);
  holder.remove();
  say('bot', a);
});

/* ---- Booking lead capture ----
   Until the Cloudflare Function endpoint exists (see DEPLOY.md), the lead is
   stored locally and also handed to the visitor's mail client addressed to
   the company inbox. Preferences are saved on the device as requested. */
const PREF_KEY = 'petranira_prefs';
document.getElementById('booking-form').addEventListener('submit', e => {
  e.preventDefault();
  const f = e.target;
  const data = Object.fromEntries(new FormData(f).entries());
  if (f.savepref.checked){ localStorage.setItem(PREF_KEY, JSON.stringify(data)); }
  const body = encodeURIComponent(JSON.stringify(data, null, 2));
  window.location.href = `mailto:petraniraexpeditions@gmail.com?subject=${encodeURIComponent('New trip request - ' + (data.interest || 'general'))}&body=${body}`;
  document.getElementById('form-status').textContent =
    'Thank you! Your request is ready to send, and a copy was saved. The manager will confirm lodgings near your destination.';
});
(function restorePrefs(){
  try{
    const p = JSON.parse(localStorage.getItem(PREF_KEY) || '{}');
    for (const k of ['name','email','phone','interest','kids'])
      if (p[k]) document.querySelector(`[name=${k}]`).value = p[k];
  }catch(_){}
})();

/* ---- boot ---- */
(async () => {
  say('bot', 'Hello! Welcome to Petranira Earth & Wild Expeditions. Ask me anything about our safaris, minerals, mine expeditions, lodgings or bookings.');
  const [saf, dest, min] = await Promise.all([
    load('data/safaris.json').catch(() => []),
    load('data/destinations.json').catch(() => []),
    load('data/minerals.json').catch(() => ({items: []}))
  ]);
  renderSafaris(saf); renderDestinations(dest); renderMinerals(min);
  FAQ = await load('data/faq_en.json').catch(() => []);
})();
