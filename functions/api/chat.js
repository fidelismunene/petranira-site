/* Cloudflare Pages Function: POST /api/chat
   Answers visitor questions with a real model - Gemini first, OpenAI as
   fallback - grounded in the site's own data files. Returns JSON
   { answer, source: "gemini" | "openai" | "static" }.

   Required Pages environment variables (Settings -> Environment variables):
     GEMINI_API_KEY   preferred (Google AI Studio key)
     OPENAI_API_KEY   fallback
     GEMINI_MODEL     optional, default gemini-2.0-flash
     OPENAI_MODEL     optional, default gpt-4o-mini
   With no key set the function still answers from the English FAQ set. */

const COMPANY = `You are the assistant of Petranira Earth & Wild Expeditions, a Kenyan company that
sells African minerals, runs mine and geological expeditions, organizes safaris across Africa,
books lodgings and camps, and arranges airport transfers.
Facts: email petraniraexpeditions@gmail.com, phone/WhatsApp +254794652858,
website petraniraexpeditions.com, offices Kenya.
Payments: credit card, PayPal, Western Union, bank wire; deposits hold a seat, balances may be
paid in EUR cash on arrival. If a visitor cannot travel, a deposit becomes a voucher with no
expiry, minus transfer fees.`;

const RULES = `Rules:
1. Always answer in English, briefly and concretely, even if the question is in another language.
2. Quote prices ONLY from the data below; never invent or estimate a price. If it is not listed, say the manager confirms the quote.
3. Before quoting or booking, ask for the visitor's name, email and phone number.
4. For anything needing physical verification, payments disputes, refunds or mine-visit permits, direct the visitor to the manager by email or WhatsApp.
5. Point visitors to the Book section of the site to send a trip request.`;

async function fetchJson(url){
  const r = await fetch(url);
  if (!r.ok) throw new Error(url);
  return r.json();
}

async function grounding(origin){
  const [saf, dest, min, faq] = await Promise.all([
    fetchJson(`${origin}/data/safaris.json`).catch(() => []),
    fetchJson(`${origin}/data/destinations.json`).catch(() => []),
    fetchJson(`${origin}/data/minerals.json`).catch(() => ({ items: [] })),
    fetchJson(`${origin}/data/faq_en.json`).catch(() => [])
  ]);
  const lines = [];
  lines.push('Safari packages (price per person, group of 4 / group of 6, EUR):');
  for (const p of saf || [])
    lines.push(`- ${p.name} | parks: ${p.parks} | 4p: ${p.price_pp_4} | 6p: ${p.price_pp_6} | child: ${p.price_kid ?? 'on request'}${p.extras ? ' | ' + p.extras : ''}`);
  lines.push('Destinations (best season):');
  for (const d of dest || [])
    lines.push(`- ${d.name}, ${d.country} (${d.type}) - best: ${d.season}`);
  lines.push('Minerals catalogue (indicative EUR per kg, rough):');
  for (const m of min.items || [])
    lines.push(`- ${m.name} from ${m.origin}: ${m.price_per_kg == null ? 'quoted on request' : m.price_per_kg + ' EUR/kg'}${m.unit_note ? ' (' + m.unit_note + ')' : ''}`);
  lines.push('Approved FAQ answers (reuse their substance):');
  let i = 0;
  for (const f of faq || []){
    if (i++ >= 25) break;
    lines.push(`- Q: ${f.q}\n  A: ${f.a}`);
  }
  return lines.join('\n');
}

async function askGemini(key, model, system, question){
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(key)}`;
  const body = {
    systemInstruction: { parts: [{ text: system }] },
    contents: [{ role: 'user', parts: [{ text: question }] }],
    generationConfig: { temperature: 0.2, maxOutputTokens: 512 }
  };
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error('gemini ' + r.status);
  const data = await r.json();
  const parts = data.candidates?.[0]?.content?.parts || [];
  const text = parts.map(p => p.text || '').join('').trim();
  if (!text) throw new Error('gemini empty');
  return text;
}

async function askOpenAI(key, model, system, question){
  const r = await fetch('https://api.openai.com/v1/chat/completions', {
    method: 'POST',
    headers: { 'content-type': 'application/json', authorization: `Bearer ${key}` },
    body: JSON.stringify({
      model, temperature: 0.2, max_tokens: 512,
      messages: [{ role: 'system', content: system }, { role: 'user', content: question }]
    })
  });
  if (!r.ok) throw new Error('openai ' + r.status);
  const data = await r.json();
  const text = (data.choices?.[0]?.message?.content || '').trim();
  if (!text) throw new Error('openai empty');
  return text;
}

const STATIC_FALLBACK = 'I can help with safaris, prices, lodgings, deposits, seasons, minerals and packing. ' +
  'For anything outside that, leave your details in the Book section and the manager will reply by email or WhatsApp within 24 hours.';

export async function onRequestPost({ request, env }){
  let question = '';
  try{
    const body = await request.json();
    question = String(body.question || '').slice(0, 1000);
  }catch(_){}
  if (!question.trim()){
    return Response.json({ error: 'question required' }, { status: 400 });
  }
  const origin = new URL(request.url).origin;
  let answer = null, source = 'static';
  try{
    const system = `${COMPANY}\n${RULES}\n\nCompany data (grounding):\n${await grounding(origin)}`;
    const gKey = env.GEMINI_API_KEY || env.GOOGLE_API_KEY;
    const oKey = env.OPENAI_API_KEY;
    if (gKey){
      try{
        answer = await askGemini(gKey, env.GEMINI_MODEL || 'gemini-2.0-flash', system, question);
        source = 'gemini';
      }catch(e){ /* fall through to OpenAI */ }
    }
    if (!answer && oKey){
      answer = await askOpenAI(oKey, env.OPENAI_MODEL || 'gpt-4o-mini', system, question);
      source = 'openai';
    }
    if (!answer){
      // keyless deployments: grounded keyword retrieval over the English FAQ set
      try{
        const faq = await fetchJson(`${origin}/data/faq_en.json`);
        const words = question.toLowerCase().split(/\W+/).filter(w => w.length > 2);
        let best = null, bestScore = 0;
        for (const f of faq){
          const hay = (f.q + ' ' + f.a).toLowerCase();
          const score = words.reduce((s, w) => s + (hay.includes(w) ? 1 : 0), 0);
          if (score > bestScore){ bestScore = score; best = f; }
        }
        answer = (best && bestScore >= 1) ? best.a : STATIC_FALLBACK;
      }catch(_){ answer = STATIC_FALLBACK; }
    }
  }catch(_){
    answer = STATIC_FALLBACK;
  }
  return Response.json({ answer, source });
}

export async function onRequest(){
  return new Response('Petranira chat endpoint. POST { question }.', { status: 405 });
}
