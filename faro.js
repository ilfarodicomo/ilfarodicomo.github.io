/* Il Faro di Como · arricchimenti. Tutto il contenuto è già nell'HTML: questo file aggiunge
   menu, indice, copia-link, conto alla rovescia, grafico, filtri, ricerca e modulo. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const B = document.body;
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const MN = ['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'];
const MF = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre'];
const pd = s => { const [y, m, d] = String(s).split('-').map(Number); return new Date(y, (m || 1) - 1, d || 1); };
const fd = s => { const d = pd(s); return isNaN(d) ? '' : `${d.getDate()} ${MN[d.getMonth()]} ${d.getFullYear()}`; };
const okUrl = u => /^https:\/\/[^\s"'<>]+$/.test(String(u || ''));
const t0 = new Date(); const today = new Date(t0.getFullYear(), t0.getMonth(), t0.getDate());
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const live = document.createElement('p'); live.className = 'vh'; live.setAttribute('aria-live', 'polite'); B.append(live);
const say = m => { live.textContent = ''; setTimeout(() => { live.textContent = m; }, 30); };

/* ---------- menu mobile */
const hdr = $('#hdr'), mb = $('#menu-b');
if (hdr && mb) {
  const set = o => { hdr.classList.toggle('open', o); mb.setAttribute('aria-expanded', String(o)); };
  mb.addEventListener('click', () => set(mb.getAttribute('aria-expanded') !== 'true'));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && hdr.classList.contains('open')) { set(false); mb.focus(); } });
  document.addEventListener('click', e => { if (hdr.classList.contains('open') && !hdr.contains(e.target)) set(false); });
  $$('#nav a').forEach(a => a.addEventListener('click', () => set(false)));
  matchMedia('(min-width: 1021px)').addEventListener('change', e => { if (e.matches) set(false); });
}

/* ---------- indice "In questa pagina" */
const toc = $('.toc');
if (toc) {
  const mq = matchMedia('(min-width: 1100px)');
  const fit = () => { toc.open = mq.matches; };
  fit(); mq.addEventListener('change', fit);
  const pairs = $$('a', toc).map(a => [a, document.getElementById(decodeURIComponent(a.hash.slice(1)))]).filter(p => p[1]);
  pairs.forEach(([a]) => a.addEventListener('click', () => { if (!mq.matches) toc.open = false; }));
  let tick = false;
  const on = () => { tick = false; let k = 0; pairs.forEach(([, s], i) => { if (s.getBoundingClientRect().top < 150) k = i; }); pairs.forEach(([a], i) => { a.classList.toggle('on', i === k); if (i === k) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); }); };
  addEventListener('scroll', () => { if (!tick) { tick = true; requestAnimationFrame(on); } }, {passive: true});
  on();
}

/* ---------- apertura di schede e dettagli da hash */
const openTo = (id, scroll = true) => {
  const el = id && document.getElementById(id); if (!el) return null;
  let opened = false;
  let d = el.tagName === 'DETAILS' ? el : el.closest('details');
  while (d) { if (!d.open) { d.open = true; opened = true; } d = d.parentElement && d.parentElement.closest('details'); }
  if (scroll && opened) setTimeout(() => el.scrollIntoView({block: 'start'}), 0);
  return el;
};
const fromHash = force => { const h = decodeURIComponent(location.hash.slice(1)); if (!h || h.includes(':~:')) return; const el = openTo(h); if (el && force === true) el.scrollIntoView({block: 'start'}); };
fromHash(true); addEventListener('hashchange', fromHash);
addEventListener('load', () => { let k = null; try { k = sessionStorage.getItem('faro-k'); } catch (_) {} if (k === null && scrollY < 2000) fromHash(true); });
document.addEventListener('click', e => { const a = e.target.closest('a[href*="#"]'); if (!a || a.origin !== location.origin || a.pathname !== location.pathname) return; const id = decodeURIComponent(a.hash.slice(1)); if (id) openTo(id, false); });

/* ---------- copia link */
document.addEventListener('click', async e => {
  const b = e.target.closest('.cpy'); if (!b) return;
  const u = b.dataset.url;
  try { await navigator.clipboard.writeText(u); }
  catch (_) { const t = document.createElement('textarea'); t.value = u; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.opacity = '0'; B.append(t); t.select(); try { document.execCommand('copy'); } catch (__) {} t.remove(); }
  const s = b.querySelector('span'); const o = s.textContent;
  s.textContent = 'Link copiato'; b.classList.add('fatto'); say('Link copiato negli appunti');
  setTimeout(() => { s.textContent = o; b.classList.remove('fatto'); }, 2200);
});

/* ---------- popover (glossario e fonti): posizionati vicino al termine */
let invoker = null;
document.addEventListener('click', e => { const b = e.target.closest('[popovertarget]'); if (b) invoker = b; }, true);
document.addEventListener('toggle', e => {
  const p = e.target; if (!p.classList || !p.classList.contains('pop')) return;
  if (e.newState !== 'open') { p.classList.remove('placed'); p.style.left = p.style.top = ''; return; }
  const inv = invoker && invoker.getAttribute('popovertarget') === p.id ? invoker : $(`[popovertarget="${p.id}"]`);
  if (!inv || innerWidth < 560) return;
  const r = inv.getBoundingClientRect();
  p.classList.add('placed');
  const w = p.offsetWidth, h = p.offsetHeight;
  let x = Math.min(Math.max(12, r.left), innerWidth - w - 12), y = r.bottom + 8;
  if (y + h > innerHeight - 12) y = Math.max(12, r.top - h - 8);
  p.style.left = x + 'px'; p.style.top = y + 'px';
}, true);
addEventListener('scroll', () => { $$('.pop.placed').forEach(p => { try { p.hidePopover(); } catch (_) {} }); }, {passive: true});

/* ---------- conto alla rovescia e divieto sondaggi (L. 28/2000, art. 8) */
const cds = $$('.cdn');
let VOTO = cds.length ? pd(cds[0].dataset.voto) : new Date(2027, 3, 15);
const setCd = () => { const n = Math.round((VOTO - today) / 864e5); cds.forEach(c => { c.textContent = n > 0 ? n : '0'; }); };
setCd();
let spento = false;
const pollGate = () => {
  const sp = B.dataset.spegnimento ? pd(B.dataset.spegnimento) : new Date(VOTO.getTime() - 15 * 864e5);
  if (today >= sp) { spento = true; $$('[data-sondaggio]').forEach(e => e.remove()); const n = $('#pollnote'); if (n) n.hidden = false; }
};
pollGate();
$$('#nextd li[data-d]').forEach(li => { if (pd(li.dataset.d) < today) li.remove(); });

/* ---------- grafico "corsa" */
const sv = $('#corsa-svg');
let R = [];
try { R = JSON.parse(sv ? sv.dataset.r : '[]'); } catch (_) { R = []; }
const tt = s => pd(s).getTime();
const draw = () => {
  if (!sv || !R.length) return;
  const W = Math.round(sv.getBoundingClientRect().width) || 1000, narrow = W < 560, H = narrow ? Math.max(300, 64 * R.length + 60) : 340;
  const T0 = tt('2026-01-01'), T1 = tt('2027-06-30'), v0 = tt('2027-04-15'), v1 = tt('2027-06-15'), now = today.getTime();
  const lw = narrow ? 0 : 110, pl = lw + 8, pr = 16, top = 34, bot = 30;
  const x = v => pl + (Math.min(Math.max(v, T0), T1) - T0) / (T1 - T0) * (W - pl - pr);
  const lh = (H - top - bot) / R.length, bh = Math.min(16, lh * .35);
  let g = `<rect x="${x(v0)}" y="${top - 10}" width="${x(v1) - x(v0)}" height="${H - top - bot + 10}" style="fill:var(--lake)" opacity=".16"/>`;
  g += `<text x="${(x(v0) + x(v1)) / 2}" y="${top - 16}" text-anchor="middle" style="font-weight:600;fill:var(--lake)">voto</text>`;
  for (let y = 2026; y <= 2027; y++) for (let m = 0; m < 12; m++) {
    const v = new Date(y, m, 1).getTime(); if (v < T0 || v > T1) continue;
    const X = x(v), big = m === 0;
    g += `<line x1="${X}" x2="${X}" y1="${top - 6}" y2="${H - bot}" style="stroke:var(--rule)" stroke-width="${big ? 1.5 : 1}"/>`;
    if (narrow ? m % 6 === 0 : m % 2 === 0) g += `<text x="${X + 3}" y="${H - bot + 18}" style="font-size:13px;fill:var(--mut)">${MN[m]}${big ? ' ' + y : ''}</text>`;
  }
  g += `<line x1="${x(now)}" x2="${x(now)}" y1="${top - 10}" y2="${H - bot}" style="stroke:var(--red)" stroke-width="2"/><text x="${x(now) - 4}" y="${top - 16}" text-anchor="end" style="font-weight:600;fill:var(--red)">oggi</text>`;
  R.forEach((r, i) => {
    const cy = top + lh * i + lh / 2, a = x(tt(r.from)), b = x(v1);
    const col = /^--[a-z]+$/.test(r.col || '') ? r.col : '--lake';
    if (narrow) g += `<text x="${pl}" y="${cy - bh / 2 - 6}" style="font-weight:600">${esc(r.n)} <tspan style="font-weight:400;fill:var(--mut);font-size:13px">${esc(r.lbl)}</tspan></text>`;
    else g += `<text x="${lw}" y="${cy + 5}" text-anchor="end" style="font-weight:600">${esc(r.n)}</text>`;
    g += r.dash ? `<rect x="${a}" y="${cy - bh / 2}" width="${Math.max(b - a, 4)}" height="${bh}" rx="2" style="fill:none;stroke:var(${col})" stroke-width="1.5" stroke-dasharray="5 4"/>`
                : `<rect x="${a}" y="${cy - bh / 2}" width="${Math.max(b - a, 4)}" height="${bh}" rx="2" style="fill:var(${col})" opacity=".9"/>`;
    if (r.arrow) g += `<path d="M${pl - 2} ${cy} l8 -${bh / 2 + 3} v${bh + 6}z" style="fill:var(--red)"/>`;
    if (!narrow) g += `<text x="${r.arrow ? a + 10 : a}" y="${cy - bh / 2 - 6}" style="font-size:13px;fill:var(--mut)">${esc(r.lbl)}</text>`;
  });
  sv.setAttribute('viewBox', `0 0 ${W} ${H}`); sv.style.height = H + 'px'; sv.innerHTML = g;
};
if (sv) { let lw = 0; new ResizeObserver(() => { const w = Math.round(sv.getBoundingClientRect().width); if (w && w !== lw) { lw = w; draw(); } }).observe(sv); }

/* ---------- novità: filtri e aggiornamento da dati.json */
const TEMI = {candidati: 'Candidati', centrodestra: 'Centrodestra', mobilita: 'Mobilità e sicurezza', stadio: 'Stadio', turismo: 'Turismo', edifici: 'Edifici', cultura: 'Cultura e sport', conti: 'Conti'};
let flt = 'tutte';
const applyFilter = () => {
  const feed = $('#feed'); if (!feed) return;
  $$('.it', feed).forEach(it => { it.hidden = !(flt === 'tutte' || it.dataset.tema === flt); });
  $$('.week', feed).forEach(w => { w.hidden = !$$('.it', w).some(it => !it.hidden); });
};
const chips = $('.chips-f');
if (chips) chips.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; flt = b.dataset.k; $$('button', chips).forEach(x => x.setAttribute('aria-pressed', String(x === b))); applyFilter(); });
const liN = n => `<li><time datetime="${esc(n.data)}">${esc(fd(n.data))}</time> · ${esc(n.titolo)}${okUrl(n.fonte) ? ` (<a href="${esc(n.fonte)}" rel="noopener">${esc(n.fonte_nome || 'fonte')}</a>)` : ''}</li>`;
let AGG = '';
const itN = n => `<article class="it${n.agg && n.agg === AGG ? ' it-new' : ''}" data-tema="${esc(n.tema || '')}"><p class="it-m">${n.agg && n.agg === AGG ? '<span class="nuovo">Nuovo</span>' : ''}<time datetime="${esc(n.data)}">${esc(fd(n.data))}</time><span class="tg">${esc(TEMI[n.tema] || n.tema || '')}</span></p><h4>${esc(n.titolo)}</h4><p>${esc(n.testo)}</p>${okUrl(n.fonte) ? `<a href="${esc(n.fonte)}" rel="noopener">${esc(n.fonte_nome || 'Fonte')}</a>` : ''}</article>`;
const week = d => { const l = new Date(d); l.setDate(d.getDate() - (d.getDay() + 6) % 7); const s = new Date(l); s.setDate(l.getDate() + 6);
  const lab = l.getMonth() === s.getMonth() ? `${l.getDate()} al ${s.getDate()} ${MF[s.getMonth()]} ${s.getFullYear()}` : l.getFullYear() === s.getFullYear() ? `${l.getDate()} ${MF[l.getMonth()]} al ${s.getDate()} ${MF[s.getMonth()]} ${s.getFullYear()}` : `${l.getDate()} ${MF[l.getMonth()]} ${l.getFullYear()} al ${s.getDate()} ${MF[s.getMonth()]} ${s.getFullYear()}`;
  return [l.getTime(), 'Settimana dal ' + lab]; };
const renderNovita = NV => {
  const ln = $('#lastn'); if (ln) ln.innerHTML = NV.slice(0, 4).map(n => `<li><time datetime="${esc(n.data)}">${esc(fd(n.data))}</time> · ${esc(n.titolo)}</li>`).join('') || '<li class="note">Nessuna novità.</li>';
  $$('.nv').forEach(b => { const t = b.dataset.t, c = b.dataset.c; const l = NV.filter(n => (t && n.tema === t) || (c && n.candidato === c)).slice(0, 3); b.hidden = !l.length; b.innerHTML = l.length ? `<p class="nv-h">Ultime notizie</p><ul>${l.map(liN).join('')}</ul>` : ''; });
  const feed = $('#feed');
  if (feed) {
    const gs = []; NV.forEach(n => { const [k, lab] = week(pd(n.data)); if (!gs.length || gs[gs.length - 1][0] !== k) gs.push([k, lab, []]); gs[gs.length - 1][2].push(n); });
    feed.innerHTML = gs.map(g => `<div class="week"><h3>${g[1]}</h3><div class="feed">${g[2].map(itN).join('')}</div></div>`).join('') || '<p class="note">Nessuna novità per ora.</p>';
    if (chips) { const used = ['tutte', ...Object.keys(TEMI).filter(k => NV.some(n => n.tema === k))]; if (!used.includes(flt)) flt = 'tutte'; chips.innerHTML = used.map(k => `<button type="button" data-k="${k}" aria-pressed="${k === flt}">${k === 'tutte' ? 'Tutte' : TEMI[k]}</button>`).join(''); }
    applyFilter();
  }
};
if ($('#lastn,.nv,#feed,.cdn,#corsa-svg')) {
  fetch('/dati.json', {cache: 'no-store'}).then(r => r.ok ? r.json() : null).catch(() => null).then(d => {
    if (!d) return;
    if (/^\d{4}-\d{2}-\d{2}$/.test(d.data_voto || '')) {
      VOTO = pd(d.data_voto); B.dataset.spegnimento = ''; setCd();
      $$('.cd-t').forEach(ct => { ct.textContent = `giorni al voto del ${fd(d.data_voto)}.`; });
      pollGate();
    }
    if (Array.isArray(d.corsa) && d.corsa.length && sv) { R = d.corsa.filter(r => r && r.n && r.from); draw(); }
    if (d.aggiornato && Array.isArray(d.novita) && d.aggiornato > (B.dataset.agg || '')) {
      const NV = d.novita.filter(n => n && n.titolo && n.data).sort((a, b) => String(b.data).localeCompare(String(a.data)));
      AGG = NV.reduce((m, n) => (n.agg || '') > m ? n.agg : m, ''); renderNovita(NV);
      const u = pd(d.aggiornato); if (!isNaN(u)) $$('.upd').forEach(e => { e.textContent = `${u.getDate()} ${MF[u.getMonth()]} ${u.getFullYear()}`; });
    }
  });
}

/* ---------- città sul lago (home) */
const town = $('#town');
if (town) {
  let sd = 7; const rn = () => (sd = sd * 16807 % 2147483647) / 2147483647;
  let tw = '', rf = '';
  for (let x = 0; x < 1200;) {
    const w = 24 + Math.floor(rn() * 30); if (x + w > 548 && x < 700) { x = 700; continue; }
    const h = 14 + Math.floor(rn() * 30), y = 262 - h;
    tw += `<rect x="${x}" y="${y}" width="${w - 2}" height="${h}" fill="${rn() < .5 ? '#0d2b3e' : '#11334a'}"/>`;
    for (let wy = y + 5; wy < 258; wy += 9) for (let wx = x + 4; wx < x + w - 7; wx += 8) if (rn() < .32) { tw += `<rect x="${wx}" y="${wy}" width="3" height="4" fill="#f2c46d" opacity=".8"/>`; if (rn() < .5) rf += `<rect x="${wx - 2}" y="${266 + (262 - wy) * .45}" width="7" height="1.5" fill="#f2c46d" opacity=".3"/>`; }
    x += w;
  }
  town.innerHTML = tw; const refl = $('#refl'); if (refl) refl.innerHTML = rf;
}

/* ---------- stampa: apre tutti i dettagli */
let chiusi = [];
addEventListener('beforeprint', () => { chiusi = $$('details:not([open])'); chiusi.forEach(d => { d.open = true; }); });
addEventListener('afterprint', () => { chiusi.forEach(d => { d.open = false; }); chiusi = []; });

/* ---------- Chiedi al Faro: ricerca in tutto il sito (cerca.json) */
const ask = $('#ask');
if (ask && typeof ask.showModal === 'function') {
  const NORM = s => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const STOP = new Set('il lo la i gli le un uno una di a da in con su per tra fra e o ed ma che chi cosa cos come dove preso presa dato dati informazione informazioni notizia fonte fonti prende prendono dice dicono propone quando quanto quanta quanti quante perche del dello della dei degli delle al allo alla ai agli alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle ha hanno ho sono si ci non piu mi ti vi lui lei loro questo questa quello quella c sta stanno fa fanno essere avere anche ancora gia oggi detto mai cui sua suo suoi sue qual quale quali vuole vogliono fatto fare stato stata adesso ora significa vuol dire'.split(' '));
  const stem = w => { if (/^\d/.test(w)) return w; w = w.length > 6 ? w.slice(0, 6) : w; return w.length > 3 ? w.replace(/[aeio]$/, '') : w; };
  const SYN = {sindac: ['rapinese'], stipend: ['indennita', 'compensi'], salar: ['indennita'], guadagn: ['indennita'], prende: ['indennita'], paga: ['indennita', 'canone'], giunta: ['assessori', 'indennita'], soldi: ['bilancio', 'milioni', 'spesa'], spend: ['spesa', 'investimenti'], spes: ['spesa'], parchegg: ['sosta', 'posti'], posteg: ['sosta', 'posti'], vigil: ['polizia', 'agenti'], tass: ['irpef', 'tari', 'imu', 'imposta'], stadio: ['sinigaglia'], calcio: ['stadio', 'club'], vot: ['voto', 'turno', 'ballottaggio'], elezion: ['voto', 'turno'], turist: ['turismo', 'presenze'], affitt: ['affitto', 'casa'], case: ['casa', 'alloggi'], traffic: ['traffico', 'mobilita'], bici: ['bici', 'ciclisti'], piscin: ['muggio'], palazzet: ['muggio'], destra: ['centrodestra'], sinistra: ['centrosinistra', 'cosenza'], pd: ['centrosinistra', 'cosenza'], insema: ['cecconi'], museo: ['musei'], debit: ['mutuo'], dipendent: ['personale'], sondagg: ['piepoli', 'giudizi'], candidat: ['candidato', 'sindaco'], soggiorn: ['imposta'], incass: ['gettito', 'milioni', 'accertate'], programm: ['proposte', 'programma'], fattib: ['fattibilita'], quando: ['data', 'voto'], data: ['voto', 'calendario'], residen: ['residenti', 'abitanti'], abitant: ['residenti']};
  const toks = s => NORM(s).split(' ').filter(w => w && !STOP.has(w));
  const NAMES = {rapinese: ['rapinese'], cosenza: ['cosenza', 'beppe'], cecconi: ['cecconi', 'insema'], clark: ['clark', 'adam'], bottone: ['bottone'], centrodestra: ['centrodestra', 'molinari', 'gelpi', 'favara', 'tambini']};
  const who = q => { const w = NORM(q).split(' '); for (const k in NAMES) if (NAMES[k].some(a => w.includes(a))) return k; return null; };
  let IDX = null, FONTI = [], DF = {}, NB = 1, loading = null;
  const load = () => loading || (loading = fetch('/cerca.json').then(r => r.json()).then(j => {
    FONTI = j.fonti || [];
    IDX = (j.voci || []).filter(v => !(spento && v.s)).map(v => { const terms = new Set(toks(v.t).map(stem)); const cterms = new Set(toks(v.c).map(stem)); return Object.assign(v, {terms, cterms, lead: new Set(toks(v.t.slice(0, 48)).map(stem))}); });
    DF = {}; IDX.forEach(b => new Set([...b.terms, ...b.cterms]).forEach(t => { DF[t] = (DF[t] || 0) + 1; })); NB = IDX.length;
  }).catch(() => { loading = null; throw 0; }));
  const expand = q => { const out = []; NORM(q).split(' ').forEach(w => { if (!w) return; for (const k in SYN) if (w.startsWith(k)) out.push(...SYN[k]); if (!STOP.has(w)) out.push(w); }); return [...new Set(out.map(stem))]; };
  const intent = q => {
    const n = NORM(q);
    if (/\bquando\b.*\b(vot|elezion|urne)|data del voto|\bsi vota\b/.test(n)) return IDX.filter(b => /^15 apr|^Vince al primo turno|Primo turno/.test(b.t)).slice(0, 2);
    const p = who(q);
    if (p && /\bchi (e|sono)\b/.test(n)) {
      if (p === 'centrodestra') return IDX.filter(b => b.a === 'centrodestra' && /accordo sul nome/.test(b.t)).slice(0, 1);
      return IDX.filter(b => b.a === 'c-' + p && /^Chi è:/.test(b.t)).slice(0, 1);
    }
    const g = n.match(/\b(?:cos e|cosa e|cosa significa|significato di|che cos e)\s+(?:il |la |l |lo |un |una )?(.+)/);
    if (g) return IDX.filter(b => b.p === '/progetto/' && b.a && b.a.startsWith('g-') && NORM(b.t).startsWith(g[1].trim())).slice(0, 1);
    return [];
  };
  const search = q => {
    const base = new Set(toks(q).map(stem)), qs = expand(q), p = who(q), forced = intent(q);
    const scored = IDX.map(b => {
      let s = 0, hit = 0;
      qs.forEach(t => { const idf = Math.log(1 + NB / (DF[t] || NB)); const w = base.has(t) ? 1 : .55; if (b.terms.has(t)) { s += idf * w * (b.lead.has(t) ? 1.5 : 1); hit += base.has(t) ? 1 : .5; } else if (b.cterms.has(t)) { s += idf * w * .7; hit += .4; } });
      const cov = hit / Math.max(1, base.size); s *= (.5 + Math.min(cov, 1.2)); if (b.t.length > 260) s /= 1 + Math.log(b.t.length / 260);
      if (p) { const all = NORM(b.t + ' ' + b.c); s *= NAMES[p].some(a => all.includes(a)) ? 1.8 : .45; }
      const fi = forced.indexOf(b); if (fi >= 0) s += 1000 * (forced.length - fi);
      return {b, s, hit};
    }).filter(r => r.hit >= .9 || r.s >= 1000).sort((a, b) => b.s - a.s);
    const out = [], seen = new Set(); for (const r of scored) { const k = r.b.p + r.b.k; if (seen.has(k)) continue; seen.add(k); out.push(r); if (out.length === 4) break; } return out;
  };
  const hl = (text, qs) => { let t = text; if (t.length > 320) { const w = NORM(t); let pos = -1; for (const q of qs) { const i = w.indexOf(q); if (i >= 0 && (pos < 0 || i < pos)) pos = i; } const st = Math.max(0, pos - 80); t = (st ? '… ' : '') + t.slice(st, st + 300) + (st + 300 < text.length ? ' …' : ''); }
    return t.split(/(\s+)/).map(x => { const n = NORM(x); return n && qs.includes(stem(n.split(' ')[0])) ? `<mark>${esc(x)}</mark>` : esc(x); }).join(''); };
  const log = $('#asklog'), inp = $('#askq');
  const add = (cls, h) => { const d = document.createElement('div'); d.className = 'msg ' + cls; d.innerHTML = h; log.append(d); log.scrollTop = (cls === 'bot' && d.offsetHeight > log.clientHeight * .6) ? d.offsetTop - log.offsetTop - 64 : log.scrollHeight; return d; };
  let QA = [];
  try { QA = JSON.parse(($('#faro-qa') || {}).textContent || '[]'); } catch (_) {}
  const PAG = document.body.dataset.pagina || 'home';
  const chiesti = new Set();
  const QSTOP = new Set(['chi', 'come', 'cosa', 'quanto', 'quanti', 'sindaco', 'comune', 'como']);
  const qaMatch = q => {
    const n = NORM(q);
    const ex = QA.find(x => NORM(x.q) === n); if (ex) return ex;
    const chi = who(q); if (chi && chi !== 'centrodestra') return null;
    const tk = n.split(' ').filter(w => w && !STOP.has(w));
    const has = w => { const nw = NORM(w); return nw.includes(' ') ? n.includes(nw) : tk.some(t => t === nw || (nw.length > 4 && t.length > 4 && t.slice(0, 5) === nw.slice(0, 5))); };
    let best = null, bs = 0;
    QA.forEach(x => { let sc = 0; x.w.forEach(w => { if (has(w)) sc += (w.length >= 5 && !QSTOP.has(w)) ? 1 : .5; }); if (sc > bs) { bs = sc; best = x; } });
    const soglia = tk.length <= 2 ? 1 : 1.5;
    return bs >= soglia ? best : null;
  };
  const piano = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const pensa = () => new Promise(res => { if (piano) return res(null); const t = add('bot typing', '<i></i><i></i><i></i>'); t.setAttribute('aria-hidden', 'true'); setTimeout(() => { t.remove(); res(null); }, 550); });
  const fontiHtml = f => f.filter(x => okUrl(x[1])).map(x => `<a href="${esc(x[1])}" target="_blank" rel="noopener">${esc(x[0])}</a>`).join(' · ');
  const sugg = () => {
    const mie = QA.filter(x => x.p.includes(PAG) && !chiesti.has(x.id));
    const altre = QA.filter(x => !x.p.includes(PAG) && !chiesti.has(x.id));
    const lst = mie.concat(altre).slice(0, 6);
    $('#asksug').innerHTML = lst.map(x => `<button type="button" data-qa="${esc(x.id)}">${esc(x.q)}</button>`).join('');
    $('#asksug-h').textContent = chiesti.size ? 'Altre domande' : 'Domande frequenti';
    $('#asksug-h').hidden = !lst.length;
  };
  const answer = async (q, id) => {
    add('me', esc(q));
    const qa = id ? QA.find(x => x.id === id) : qaMatch(q);
    const attesa = pensa();
    let ok = true;
    try { await load(); } catch (_) { ok = false; }
    await attesa;
    if (qa) {
      chiesti.add(qa.id); sugg();
      const fo = fontiHtml(qa.f);
      let h = `<p class="qa-r">${esc(qa.r)}</p>${fo ? `<div class="qa-fo"><b>Fonte:</b> ${fo}</div>` : ''}<a class="qa-go go" href="${esc(qa.l)}">${esc(qa.lt)} →</a>`;
      if (ok) {
        const [lp, la] = qa.l.split('#');
        const extra = search(q).filter(x => !(x.b.p === lp && x.b.a === la)).slice(0, 2);
        if (extra.length) h += '<p class="altro">Altro che potrebbe interessarti</p><ul class="altro-l">' + extra.map(x => `<li><a class="go" href="${esc(x.b.p + (x.b.a ? '#' + x.b.a : ''))}" data-k="${esc(x.b.k)}">${esc(x.b.c)} →</a></li>`).join('') + '</ul>';
      }
      add('bot', h);
      return;
    }
    if (!ok) { add('bot', 'La ricerca non si è caricata. Riprova tra poco.'); return; }
    const r = search(q), qs = expand(q);
    const srcQ = /\b(dove|da dove)\b.*\b(pres|trova|vien)|\bfont[ei]\b/.test(NORM(q));
    if (!r.length) { add('bot', 'Non ho trovato un passaggio che risponda. Prova con parole diverse, per esempio il nome di un candidato o un tema (stadio, parcheggi, bilancio, turismo), oppure guarda <a href="/progetto/#fonti">l\'elenco delle fonti</a>.'); return; }
    add('bot', `<p class="lead2">${srcQ ? 'Ogni dato ha accanto un numerino: cliccandolo apri la fonte originale. Qui sotto trovi i punti e le loro fonti:' : (r.length === 1 ? 'Ecco cosa dice il sito:' : 'Ecco i punti del sito più vicini alla tua domanda:')}</p>` + r.map(x => hit(x.b, qs)).join(''));
  };
  function hit(b, qs) {
      const fonti = (b.f || []).map(i => FONTI[i]).filter(Boolean).map(s => `<a href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a>`).concat(b.e && okUrl(b.e[1]) ? [`<a href="${esc(b.e[1])}" target="_blank" rel="noopener">${esc(b.e[0])}</a>`] : []);
      const href = b.p + (b.a ? '#' + b.a : '');
      return `<div class="hit"><span class="where">${esc(b.c)}</span><p>${hl(b.t, qs)}</p><div class="fo">${fonti.length ? '<b>Fonte:</b> ' + fonti.join(' · ') : '<b>Fonte:</b> vedi le fonti in fondo alla pagina'}</div><a class="go" href="${esc(href)}" data-k="${esc(b.k)}">Vai al punto →</a></div>`;
  }
  log.addEventListener('click', e => {
    const a = e.target.closest('a.go'); if (!a) return;
    try { if (a.dataset.k) sessionStorage.setItem('faro-k', a.dataset.k); else sessionStorage.removeItem('faro-k'); } catch (_) {}
    if (a.pathname === location.pathname) { e.preventDefault(); ask.close(); history.replaceState(null, '', a.hash || location.pathname); if (a.hash) jump(decodeURIComponent(a.hash.slice(1)), a.dataset.k); }
  });
  sugg();
  $('#asksug').addEventListener('click', e => { const b = e.target.closest('button'); if (b) answer(b.textContent, b.dataset.qa); });
  $('#askf').addEventListener('submit', e => { e.preventDefault(); const q = inp.value.trim(); if (!q) return; inp.value = ''; answer(q); });
  let greeted = false, opener = null;
  const openAsk = o => { opener = o; if (!greeted) { add('bot', 'Ciao, sono il Faro. Chiedimi di candidati, temi, conti del Comune o regole del voto: ti rispondo in breve, con la fonte, e ti porto al punto giusto del sito.'); greeted = true; } ask.showModal(); inp.focus(); load().catch(() => {}); };
  $$('.ask-open').forEach(b => b.addEventListener('click', () => openAsk(b)));
  ask.addEventListener('close', () => { if (opener && document.contains(opener)) opener.focus(); });
  $('.askx', ask).addEventListener('click', () => ask.close());
  ask.addEventListener('click', e => { if (e.target !== ask) return; const r = ask.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) ask.close(); });
  $$('.askn a', ask).forEach(a => a.addEventListener('click', () => ask.close()));
}

/* ---------- arrivo da una ricerca: evidenzia il punto */
function testoDi(el) {
  let t = '';
  const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {acceptNode: n => n.parentElement.closest('sup.fn,.fnb,.vh,.share') ? 2 : 1});
  while (w.nextNode()) t += w.currentNode.nodeValue;
  return t;
}
function jump(id, k) {
  try { sessionStorage.removeItem('faro-k'); } catch (_) {}
  const root = (id && document.getElementById(id)) || $('main') || B;
  const kk = String(k || '').replace(/ /g, '');
  let target = null;
  if (kk) {
    const NORM = s => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '');
    for (const el of $$('li,dd,p,tr,.kf,.it,.oc,.reg,.ril,.kn>div,.cdx-g>div', root)) {
      const src = el.tagName === 'TR' ? el.cells[0] : el;
      if (src && NORM(testoDi(src)).startsWith(kk)) { target = el; break; }
    }
  }
  target = target || root;
  let d = target.tagName === 'DETAILS' ? target : target.closest('details');
  while (d) { d.open = true; d = d.parentElement && d.parentElement.closest('details'); }
  setTimeout(() => { target.scrollIntoView({behavior: reduce ? 'auto' : 'smooth', block: 'center'}); target.classList.add('flash'); setTimeout(() => target.classList.remove('flash'), 2600); }, 60);
}
try { const k = sessionStorage.getItem('faro-k'); if (k !== null) jump(decodeURIComponent(location.hash.slice(1)), k); } catch (_) {}

/* ---------- V2 · il Faro che accompagna: pulsante fisso e suggerimento */
const fab = $('.fab');
if (fab && ask) {
  let lastY = scrollY, tick = false;
  const stretto = matchMedia('(max-width: 700px)');
  addEventListener('scroll', () => {
    if (tick) return; tick = true;
    requestAnimationFrame(() => {
      const y = scrollY, d = y - lastY;
      if (stretto.matches && Math.abs(d) > 6) fab.classList.toggle('giu', d > 0 && y > 240);
      if (!stretto.matches) fab.classList.remove('giu');
      lastY = y; tick = false;
    });
  }, {passive: true});
  const tip = $('#fab-tip');
  let visto = true;
  try { visto = !!localStorage.getItem('faro-tip'); } catch (_) {}
  if (tip && !visto) {
    const chiudi = () => { tip.hidden = true; try { localStorage.setItem('faro-tip', '1'); } catch (_) {} };
    const t1 = setTimeout(() => {
      if (ask.open) return;
      fab.classList.remove('giu'); tip.hidden = false; fab.classList.add('ciao');
      setTimeout(chiudi, 9000);
    }, 6000);
    $('.fab-tip-x', tip).addEventListener('click', e => { e.stopPropagation(); chiudi(); });
    tip.addEventListener('click', () => { chiudi(); fab.click(); });
    fab.addEventListener('click', () => { clearTimeout(t1); chiudi(); });
  }
}

/* ---------- V2 · Como 2027 in 30 secondi: schede da scorrere */
const storie = $('#storie');
if (storie) {
  const items = $$('.sto', storie);
  const nav = document.createElement('div');
  nav.className = 'st-nav';
  nav.innerHTML = `<div class="st-dots" role="group" aria-label="Scegli la scheda">${items.map((_, i) => `<button type="button" aria-label="Scheda ${i + 1} di ${items.length}"></button>`).join('')}</div><button type="button" class="st-arr" data-d="-1" aria-label="Scheda precedente">←</button><button type="button" class="st-arr" data-d="1" aria-label="Scheda successiva">→</button>`;
  storie.parentElement.after(nav);
  const dots = $$('.st-dots button', nav), arr = $$('.st-arr', nav);
  const cur = () => { const x = storie.scrollLeft; let best = 0, bd = 1e9; items.forEach((it, i) => { const dd = Math.abs(it.offsetLeft - storie.offsetLeft - x); if (dd < bd) { bd = dd; best = i; } }); return best; };
  const upd = () => { const c = cur(); dots.forEach((d, i) => d.setAttribute('aria-current', i === c ? 'true' : 'false')); arr[0].disabled = storie.scrollLeft < 4; arr[1].disabled = storie.scrollLeft + storie.clientWidth >= storie.scrollWidth - 4; };
  const vai = i => { const it = items[Math.max(0, Math.min(items.length - 1, i))]; storie.scrollTo({left: it.offsetLeft - storie.offsetLeft, behavior: reduce ? 'auto' : 'smooth'}); };
  dots.forEach((d, i) => d.addEventListener('click', () => vai(i)));
  arr.forEach(b => b.addEventListener('click', () => vai(cur() + +b.dataset.d)));
  let t = 0; storie.addEventListener('scroll', () => { cancelAnimationFrame(t); t = requestAnimationFrame(upd); }, {passive: true});
  addEventListener('resize', upd); upd();
}

/* ---------- V2 · novità dalla tua ultima visita */
(() => {
  const els = $$('[data-nk]');
  let visti = null;
  try { visti = JSON.parse(localStorage.getItem('faro-viste') || 'null'); } catch (_) {}
  const prima = !Array.isArray(visti);
  const set = new Set(prima ? [] : visti);
  if (!els.length) { if (prima) try { localStorage.setItem('faro-viste', '[]'); } catch (_) {} return; }
  let nuove = 0;
  els.forEach(el => {
    const k = el.dataset.nk;
    if (!prima && set.size && !set.has(k) && !el.querySelector('.nuovo')) {
      if (el.closest('#lastn')) nuove++;
      const dove = $('h4', el) || el;
      const b = document.createElement('span'); b.className = 'nv-new'; b.textContent = 'nuovo';
      dove.append(' ', b);
    }
  });
  const lastn = $('#lastn');
  if (lastn && nuove) { const p = document.createElement('p'); p.className = 'nv-cnt'; p.textContent = nuove === 1 ? '1 novità dalla tua ultima visita' : `${nuove} novità dalla tua ultima visita`; lastn.before(p); }
  els.forEach(el => set.add(el.dataset.nk));
  try { localStorage.setItem('faro-viste', JSON.stringify([...set].slice(-300))); } catch (_) {}
})();

/* ---------- V2 · numeri che contano e blocchi che compaiono */
if (!reduce && 'IntersectionObserver' in window) {
  const fmt = (v, dec, mil) => { let s = v.toFixed(dec); if (mil) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, '.'); return dec ? s.replace('.', ',') : s; };
  const conta = el => {
    const tn = [...el.childNodes].find(n => n.nodeType === 3 && /\d/.test(n.nodeValue)); if (!tn) return;
    const m = tn.nodeValue.match(/^(\D*?)(\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)([\s\S]*)$/); if (!m) return;
    const mil = m[2].includes('.'), dec = m[2].includes(',') ? m[2].split(',')[1].length : 0;
    const fine = parseFloat(m[2].replace(/\./g, '').replace(',', '.')); if (!(fine > 0)) return;
    const t0 = performance.now(), dur = 1100;
    const step = now => { const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3); tn.nodeValue = m[1] + fmt(fine * e, dec, mil) + m[3]; if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  const ioN = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { ioN.unobserve(e.target); conta(e.target); } }), {threshold: .6});
  $$('.kn div b, .cdn').forEach(el => ioN.observe(el));
  const H = innerHeight;
  const ioR = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { ioR.unobserve(e.target); e.target.classList.add('in'); } }), {rootMargin: '0px 0px -8% 0px'});
  $$('.sto, .tile, .come-l > li, .ingressi > li, .ril, .sond-breve').forEach(el => {
    if (el.getBoundingClientRect().top < H * .92) return;
    const fr = [...el.parentElement.children].indexOf(el);
    el.style.transitionDelay = Math.min(fr % 6, 4) * 70 + 'ms';
    el.classList.add('rv'); ioR.observe(el);
  });
}

/* ---------- modulo "Scrivi al Faro" (Web3Forms) */
const f = $('#wf');
if (f) {
  const KEY = '05f486d6-97f5-4bed-b51e-d442f23d2468';
  const s2 = $('#wf2'), out = $('#wfout'), btn = $('#wfsend'), msg = $('#wfmsg'), lab = $('#wflab'), fo = $('#wffonte');
  s2.hidden = true; fo.hidden = true;
  const PH = {'Domanda': 'Scrivi la tua domanda: cerchiamo la risposta e, se serve, la aggiungiamo al sito.', 'Errore da correggere': 'Quale dato è sbagliato o superato? Indica dove si trova nel sito e qual è quello corretto.', 'Informazione da aggiungere': 'Cosa manca? Un fatto, un documento, una notizia sul tema.', 'Consiglio sul sito': 'Cosa miglioreresti? Leggibilità, contenuti, grafica, uso da telefono…'};
  f.addEventListener('change', e => { if (e.target.name !== 'tipo') return; const v = e.target.value; s2.hidden = false; msg.placeholder = PH[v] || ''; lab.textContent = '3. ' + ({'Domanda': 'La tua domanda', 'Errore da correggere': 'L\'errore da correggere', 'Informazione da aggiungere': 'L\'informazione', 'Consiglio sul sito': 'Il tuo consiglio'}[v] || 'Il tuo messaggio'); fo.hidden = !/Errore|Informazione/.test(v); });
  f.addEventListener('submit', async e => {
    e.preventDefault(); out.className = 'msg';
    const d = new FormData(f); const tipo = d.get('tipo'), testo = (d.get('messaggio') || '').trim(), em = (d.get('email') || '').trim();
    if (!tipo) { out.textContent = 'Scegli prima di cosa si tratta.'; out.className = 'msg ko'; return; }
    if (testo.length < 10) { out.textContent = 'Scrivi qualche parola in più (almeno 10 caratteri).'; out.className = 'msg ko'; msg.focus(); return; }
    if (em && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em)) { out.textContent = 'L\'email non sembra valida: correggila o lasciala vuota.'; out.className = 'msg ko'; return; }
    if (d.get('botcheck')) return;
    if (!KEY) { out.textContent = 'Il modulo sarà attivo a breve.'; out.className = 'msg ko'; return; }
    const body = {access_key: KEY, subject: '[Il Faro] ' + tipo + ' · ' + d.get('tema'), from_name: 'Il Faro di Como, modulo del sito', tipo, tema: d.get('tema'), messaggio: testo, fonte: d.get('fonte') || '—', email: em || 'non indicata', pagina: location.href};
    if (em) body.replyto = em;
    btn.disabled = true; btn.textContent = 'Invio…';
    try {
      const r = await fetch('https://api.web3forms.com/submit', {method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json'}, body: JSON.stringify(body)});
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.success) { f.reset(); s2.hidden = true; out.textContent = em ? 'Grazie, messaggio ricevuto. Ti risponderemo all\'email indicata.' : 'Grazie, messaggio ricevuto.'; out.className = 'msg ok'; try { window.goatcounter && goatcounter.count({path: 'modulo-inviato', title: tipo, event: true}); } catch (_) {} }
      else throw 0;
    } catch (_) { out.textContent = 'Invio non riuscito. Riprova tra qualche minuto.'; out.className = 'msg ko'; }
    finally { btn.disabled = false; btn.textContent = 'Invia il messaggio'; }
  });
}
/* ---------- V2 fase 4 · testata che si riduce e barra di lettura */
(() => {
  const H = document.documentElement;
  const interna = B.dataset.pagina && B.dataset.pagina !== 'home';
  let bar = null;
  if (interna && hdr) { const p = document.createElement('div'); p.className = 'prog'; p.setAttribute('aria-hidden', 'true'); p.innerHTML = '<i></i>'; hdr.append(p); bar = p.firstChild; }
  let tick = false;
  const upd = () => {
    tick = false;
    const y = scrollY;
    H.classList.toggle('hsm', y > 90);
    if (bar) { const max = document.documentElement.scrollHeight - innerHeight; bar.style.transform = `scaleX(${max > 0 ? Math.min(1, y / max) : 0})`; }
  };
  addEventListener('scroll', () => { if (!tick) { tick = true; requestAnimationFrame(upd); } }, {passive: true});
  addEventListener('resize', upd); upd();
})();

/* ---------- V2 fase 2 · Ticosa passo per passo */
const tkFig = $('.tk-fig');
if (tkFig) {
  const steps = $$('.tk-s'), els = $$('.tk-el', tkFig), cap = $('.tk-cap', tkFig);
  let cur = -1;
  const vai = s => {
    if (s === cur) return; cur = s;
    tkFig.dataset.s = s;
    steps.forEach(x => x.classList.toggle('on', +x.dataset.s === s));
    els.forEach(e => e.classList.toggle('on', +e.dataset.in <= s));
    const st = steps.find(x => +x.dataset.s === s);
    if (st && cap) { const [a, b] = (st.dataset.cap || '').split('|'); cap.innerHTML = `<b>${esc(a)}</b><span>${esc(b || '')}</span>`; cap.classList.remove('cambia'); void cap.offsetWidth; cap.classList.add('cambia'); }
  };
  if ('IntersectionObserver' in window) {
    vai(0);
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) vai(+e.target.dataset.s); }), {rootMargin: '-40% 0px -50% 0px'});
    steps.forEach(s => io.observe(s));
  } else vai(steps.length - 1);
}

/* ---------- V2 fase 2 · mappa degli edifici fermi */
const mp = $('#mappa-edifici');
if (mp) {
  const pins = $$('.mp-pin', mp), cards = $$('.mp-c', mp);
  const scegli = (id, fuoco) => {
    pins.forEach(p => p.setAttribute('aria-pressed', String(p.dataset.i === id)));
    cards.forEach(c => c.classList.toggle('on', c.id === 'mp-' + id));
    const c = $('#mp-' + id);
    if (fuoco && c && innerWidth < 900) c.scrollIntoView({behavior: reduce ? 'auto' : 'smooth', block: 'nearest'});
  };
  pins.forEach((p, i) => {
    p.addEventListener('click', () => scegli(p.dataset.i, true));
    p.addEventListener('keydown', e => {
      const k = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
      if (!k) return; e.preventDefault();
      const n = pins[(i + k + pins.length) % pins.length]; n.focus(); scegli(n.dataset.i, false);
    });
  });
  if (pins.length) scegli(pins[0].dataset.i, false);
}

/* ---------- V2 fase 3 · confronto tra candidati */
const cf = $('#cf');
if (cf) {
  const sa = $('#cf-a'), sb = $('#cf-b'), tb = $$('.cf-t button', cf), cols = $$('.cf-col', cf);
  const temi = tb.map(b => b.textContent);
  let t = 0;
  if (sb.options.length > 1) sb.selectedIndex = 1;
  const blocca = () => {
    [...sa.options].forEach(o => { o.disabled = o.value === sb.value; });
    [...sb.options].forEach(o => { o.disabled = o.value === sa.value; });
  };
  const mostra = () => {
    blocca();
    [sa.value, sb.value].forEach((c, i) => {
      const d = $(`.cf-d [data-c="${c}"][data-t="${t}"]`, cf);
      cols[i].innerHTML = d ? `<div class="cambia"><p class="cf-th">${esc(temi[t])}</p>${d.innerHTML}</div>` : '';
    });
  };
  sa.addEventListener('change', mostra); sb.addEventListener('change', mostra);
  tb.forEach((b, i) => b.addEventListener('click', () => { t = i; tb.forEach(x => x.setAttribute('aria-pressed', String(x === b))); mostra(); }));
  mostra();
}

/* ---------- V2 fase 3 · la scheda, passo per passo */
const gv = $('#gv');
if (gv) {
  const st = $$('.gv-s', gv), n = st.length;
  const nav = document.createElement('div');
  nav.className = 'gv-nav'; nav.setAttribute('role', 'group'); nav.setAttribute('aria-label', 'Passi della guida');
  nav.innerHTML = st.map((s, i) => `<button type="button" data-s="${i + 1}" aria-controls="${s.id}" aria-label="Passo ${i + 1}: ${esc($('h3', s).textContent.replace(/^\d+\.\s*/, ''))}">${i + 1}</button>`).join('') +
    '<span class="gv-pn"><button type="button" data-d="-1" aria-label="Passo precedente">←</button> <button type="button" data-d="1" aria-label="Passo successivo">→</button></span>';
  $('#gv-steps').before(nav);
  $('#gv-steps').setAttribute('aria-live', 'polite');
  let cur = 1;
  const vai = s => {
    cur = Math.max(1, Math.min(n, s)); gv.dataset.s = cur;
    st.forEach((x, i) => x.classList.toggle('on', i + 1 === cur));
    $$('button[data-s]', nav).forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.s === cur)));
    const [p, q] = $$('.gv-pn button', nav); p.disabled = cur === 1; q.disabled = cur === n;
  };
  nav.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; vai(b.dataset.s ? +b.dataset.s : cur + +b.dataset.d); });
  vai(1);
}

/* ---------- V2 fase 3 · aggiungi al calendario (.ics creato nel browser) */
const icsB = $('.ics-b');
if (icsB) {
  icsB.addEventListener('click', () => {
    let ev = [];
    try { ev = JSON.parse(icsB.dataset.ev || '[]'); } catch (_) {}
    const oggi = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
    ev = ev.filter(e => e.f >= oggi);
    const dd = s => s.replace(/-/g, '');
    const dopo = s => { const d = pd(s); d.setDate(d.getDate() + 1); return `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`; };
    const tx = s => String(s).replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/[,;]/g, m => '\\' + m);
    const piega = l => { const out = []; let r = l; while (r.length > 60) { out.push(r.slice(0, 60)); r = " " + r.slice(60); } out.push(r); return out.join('\r\n'); };
    const now = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
    const righe = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Il Faro di Como//Como 2027//IT', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:Como 2027 · Il Faro di Como'];
    ev.forEach((e, i) => {
      righe.push('BEGIN:VEVENT', `UID:faro-como-2027-${dd(e.d)}-${i}@farodicomo.it`, `DTSTAMP:${now}`, `DTSTART;VALUE=DATE:${dd(e.d)}`, `DTEND;VALUE=DATE:${dopo(e.f)}`,
        piega('SUMMARY:' + tx(e.t)), piega('DESCRIPTION:' + tx(e.n + ' Fonte: https://farodicomo.it/voto/#calendario')), 'TRANSP:TRANSPARENT', 'END:VEVENT');
    });
    righe.push('END:VCALENDAR');
    const blob = new Blob([righe.join('\r\n') + '\r\n'], {type: 'text/calendar;charset=utf-8'});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'como-2027-faro.ics';
    B.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    say(ev.length === 1 ? 'File del calendario scaricato: 1 data' : `File del calendario scaricato: ${ev.length} date`);
  });
}
})();
