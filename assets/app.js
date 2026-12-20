/* Petranira Earth & Wild Expeditions - site logic.
   Renders safari packages, destinations and the minerals catalogue from /data JSON,
   runs a FAQ assistant grounded in data/faq.json, and captures booking leads. */
const load = (p) => fetch(p).then(r => r.ok ? r.json() : Promise.reject(p));

function money(v){ return v == null ? 'on request' : `EUR ${Number(v).toLocaleString('en')} pp`; }

function renderSafaris(list){
  const grid = document.getElementById('safari-grid');
  grid.innerHTML = list.map(p => `
    <article class="card">
      <span class="tag">safari</span>
      <h3>${p.name}</h3>
      <p class="parks">${p.parks}</p>
      <p class="price">${money(p.price_pp_4)} <small>group of 4</small></p>
      <p class="price">${money(p.price_pp_6)} <small>group of 6</small></p>
      <p class="price"><small>child</small> ${money(p.price_kid)}</p>
      ${p.extras ? `<p class="muted">${p.extras}</p>` : ''}
    </article>`).join('');
}

function renderDestinations(list){
  const grid = document.getElementById('dest-grid');
  grid.innerHTML = list.map(d => `
    <article class="card">
      <span class="tag">${d.type}</span>
      <h3>${d.name}</h3>
      <p>${d.blurb}</p>
      <p class="muted">${d.country} &middot; best: ${d.season}</p>
    </article>`).join('');
}

function renderMinerals(cat){
  const tb = document.querySelector('#mineral-table tbody');
  tb.innerHTML = cat.items.map(m => `
    <tr><td>${m.name}</td><td>${m.origin}</td>
    <td class="num">${m.price_per_kg == null ? 'quoted' : cat.currency + ' ' + Number(m.price_per_kg).toLocaleString('en')}</td>
    <td class="muted">${m.unit_note || 'rough material'}</td></tr>`).join('');
}

/* ---- FAQ assistant (retrieval over the trained answer set) ---- */
let FAQ = [];
const log = () => document.getElementById('chat-log');
function say(who, text){
  const div = document.createElement('div');
  div.className = 'msg ' + who;
  div.textContent = text;
  log().appendChild(div);
  log().scrollTop = log().scrollHeight;
}
function answer(q){
  const words = q.toLowerCase().split(/\W+/).filter(w => w.length > 2);
  let best = null, bestScore = 0;
  for (const f of FAQ){
    const hay = (f.q + ' ' + f.a).toLowerCase();
    const score = words.reduce((s, w) => s + (hay.includes(w) ? 1 : 0), 0);
    if (score > bestScore){ bestScore = score; best = f; }
  }
  if (!best || bestScore < 1){
    return "Jambo! I can help with safaris, prices, lodgings, deposits, seasons and packing. For anything else, leave your details in the Book section and the manager will reply by email or WhatsApp.";
  }
  return best.a;
}
document.getElementById('chat-form').addEventListener('submit', e => {
  e.preventDefault();
  const input = document.getElementById('chat-input');
  const q = input.value.trim(); if (!q) return;
  say('user', q); input.value = '';
  setTimeout(() => say('bot', answer(q)), 250);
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
  say('bot', 'Jambo! Welcome to Petranira Earth & Wild Expeditions. Ask me anything about our safaris, minerals, trips or bookings.');
  const [saf, dest, min] = await Promise.all([
    load('data/safaris.json').catch(() => []),
    load('data/destinations.json').catch(() => []),
    load('data/minerals.json').catch(() => ({items: []}))
  ]);
  renderSafaris(saf); renderDestinations(dest); renderMinerals(min);
  FAQ = await load('data/faq.json').catch(() => []);
})();
