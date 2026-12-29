#!/usr/bin/env python3
"""Genera il sito del Faro di Como a partire da _src/.

Uso:
    python3 _src/build.py                     # genera nella radice del repo
    python3 _src/build.py --oggi 2027-04-01   # simula la data di generazione
    python3 _src/build.py --out /tmp/prova    # scrive altrove (per le prove)

Solo libreria standard. Si ferma con un errore chiaro se un file JSON è
malformato, se una nota [[...]] non trova la sua fonte o se un termine
((...)) non è nel glossario.
"""
import argparse
import hashlib
import datetime as dt
import html
import json
import os
import re
import shlex
import sys
import urllib.parse
from html.parser import HTMLParser

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)


class BuildError(Exception):
    pass


def fail(msg):
    raise BuildError(msg)


# ---------------------------------------------------------------- lettura

def leggi_json(percorso):
    try:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        fail(f'JSON malformato in {os.path.relpath(percorso, ROOT)}: riga {e.lineno}, colonna {e.colno}: {e.msg}')
    except FileNotFoundError:
        fail(f'File mancante: {os.path.relpath(percorso, ROOT)}')


def leggi(percorso):
    with open(percorso, encoding='utf-8') as f:
        return f.read()


def dati(nome):
    return leggi_json(os.path.join(SRC, 'dati', nome))


# ---------------------------------------------------------------- formati

MN = ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic']
MF = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto',
      'settembre', 'ottobre', 'novembre', 'dicembre']


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def pd(s):
    try:
        return dt.date.fromisoformat(str(s))
    except ValueError:
        fail(f'Data non valida: {s!r} (formato atteso AAAA-MM-GG)')


def fd(s):
    d = pd(s)
    return f'{d.day} {MN[d.month - 1]} {d.year}'


def fdl(d):
    return f'{d.day} {MF[d.month - 1]} {d.year}'


def jsround(x):
    import math
    return math.floor(x + 0.5)


def nf(v, d=1):
    return f'{v:.{d}f}'.replace('.', ',')


def migliaia(n):
    return f'{int(n):,}'.replace(',', '.')


def pct(x):
    return f'{x:.2f}'.rstrip('0').rstrip('.') + '%'


def ok_url(u):
    return bool(re.match(r'^https://[^\s"\'<>]+$', str(u or '')))


# ---------------------------------------------------------------- contesto

class Ctx:
    pass


C = Ctx()


def carica(oggi):
    C.oggi = oggi
    C.pagine = dati('pagine.json')
    C.sito = C.pagine['sito']
    C.cand = dati('candidati.json')
    C.matrice = dati('matrice.json')
    C.cal = dati('calendario.json')
    C.fine2026 = dati('fine2026.json')
    C.edifici = dati('edifici.json')
    C.tavole = dati('tavole.json')
    C.conti = dati('conti.json')
    C.fonti = dati('fonti.json')
    C.sond = dati('sondaggi.json')
    C.glos = dati('glossario.json')
    C.qa = dati('domande.json')
    C.dati = leggi_json(os.path.join(ROOT, 'dati.json'))
    d = C.dati
    C.aggiornato = pd(d.get('aggiornato') or oggi.isoformat())
    C.data_voto = pd(d['data_voto']) if re.match(r'^\d{4}-\d{2}-\d{2}$', d.get('data_voto') or '') else None
    voto = C.data_voto or dt.date(2027, 4, 15)
    C.voto = voto
    # divieto sondaggi (L. 28/2000, art. 8): dal quindicesimo giorno prima del voto
    C.spegnimento = (C.data_voto - dt.timedelta(days=15)) if C.data_voto else dt.date(2027, 3, 31)
    C.sondaggi_spenti = oggi >= C.spegnimento
    nv = [n for n in (d.get('novita') or []) if n and n.get('titolo') and n.get('data')]
    for n in nv:
        pd(n['data'])
    C.novita = sorted(nv, key=lambda n: n['data'], reverse=True)
    C.corsa = [r for r in (d.get('corsa') or []) if r and r.get('n') and r.get('from')]
    # fonti in ordine, numerazione globale
    C.src = []
    for cat in C.fonti['categorie']:
        for f in cat['fonti']:
            if not ok_url(f['url']):
                fail(f'URL di fonte non valido: {f["url"]}')
            C.src.append({'t': f['titolo'], 'u': f['url'], 'cat': cat['nome']})
    C.glos_map = {}
    for g in C.glos['termini']:
        C.glos_map[g['chiave'].lower()] = g
    C.avvisi = []


TEMI = {'candidati': 'Candidati', 'centrodestra': 'Centrodestra', 'mobilita': 'Mobilità e sicurezza',
        'stadio': 'Stadio', 'turismo': 'Turismo', 'edifici': 'Edifici', 'cultura': 'Cultura e sport', 'conti': 'Conti'}

# ---------------------------------------------------------------- icone

ICONE = {
    'link': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.66 0l3-3a4 4 0 0 0-5.66-5.66l-1 1M14 10a4 4 0 0 0-5.66 0l-3 3a4 4 0 0 0 5.66 5.66l1-1"/></svg>',
    'img': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 17l-5-5-9 8"/></svg>',
    'wa': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1.3-3.9A8 8 0 1 1 8 18.8z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1.2-1.4-1.9-.9-.8.8c-1-.4-2-1.4-2.4-2.4l.8-.8-.9-1.9z" class="fill"/></svg>',
    'persone': '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="17" cy="16" r="6"/><circle cx="33" cy="18" r="5"/><path d="M6 38c0-7 5-12 11-12s11 5 11 12M27 38c0-5 2.5-10 6-10s9 3 9 10"/></svg>',
    'temi': '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="7" y="8" width="34" height="32" rx="3"/><path d="M7 18h34M18 18v22M13 13h.01M30 26h6M23 26h3M23 33h13"/></svg>',
    'conti': '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 40h32M12 40V24M21 40V14M30 40V20M39 40V9"/></svg>',
    'voto': '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M8 26h32v14H8zM15 26l-4-6h26l-4 6"/><path d="M18 18l5 5 9-11"/></svg>',
    'progetto': '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M21 43h6l-1-24h-4zM18 19h12M20 11h8v8h-8zM24 5l4 6h-8z"/><path d="M30 14l13-4M18 14L5 10" opacity=".55"/></svg>',
}

FARO = ('<svg class="logo-i" viewBox="0 0 24 24" aria-hidden="true"><path d="M10 22h4l-.6-12h-2.8z" fill="#f2c46d"/>'
        '<rect x="9" y="8.6" width="6" height="1.4" fill="#f2c46d"/><rect x="10.4" y="4.6" width="3.2" height="4" fill="#fff"/>'
        '<path d="M10.2 4.6 12 2.6l1.8 2z" fill="#f2c46d"/><path d="M14 6.6 24 3.6v2z" fill="#fff" opacity=".7"/>'
        '<path d="M14 6.6 24 7v2z" fill="#ff5a6e" opacity=".8"/><path d="M10 6.6 0 4v2z" fill="#7fd19a" opacity=".8"/></svg>')

# ---------------------------------------------------------------- componenti


def condividi(pagina, id_, titolo, extra=''):
    url = C.sito['url'] + pagina['percorso'] + ('#' + id_ if id_ else '')
    testo = f'{html.unescape(titolo)} · Il Faro di Como {url}'
    wa = 'https://wa.me/?text=' + urllib.parse.quote(testo, safe='')
    return (f'<div class="share"><button type="button" class="cpy" data-url="{esc(url)}">{ICONE["link"]}<span>Copia link</span></button>'
            f'<a class="wa" href="{esc(wa)}" target="_blank" rel="noopener">{ICONE["wa"]}<span>WhatsApp</span><span class="vh"> (si apre in una nuova finestra)</span></a>{extra}</div>')


def immagine_scheda(cid):
    """Bottone per scaricare l'immagine della scheda, se generata da _src/schede_img.py."""
    rel = f'candidati/schede/{cid}.png'
    if not os.path.exists(os.path.join(ROOT, rel)):
        return ''
    return (f'<a class="img" href="/{rel}" download="faro-como-2027-{cid}.png">{ICONE["img"]}<span>Immagine da girare</span></a>')


def passa(pagina):
    """Riquadro in fondo a ogni pagina: messaggio WhatsApp gia' pronto."""
    url = C.sito['url'] + pagina['percorso']
    if pagina['id'] == 'home':
        testo = f'Como 2027: chi si candida a sindaco e cosa propone, in una pagina e con le fonti 👉 {url}?ref=wa'
    else:
        testo = f'Como 2027, {html.unescape(pagina["h1"]).lower()}: tutto in una pagina, con le fonti 👉 {url}?ref=wa'
    wa = 'https://wa.me/?text=' + urllib.parse.quote(testo, safe='')
    return ('<section class="passa" aria-labelledby="passa-t"><div class="wrap passa-in"><div>'
            '<p class="passa-h" id="passa-t">Ti è servito? Passalo a chi vota a Como</p>'
            '<p class="passa-s">Il messaggio è già pronto: scegli la chat e invia. Nessun tracciamento.</p></div>'
            f'<div class="passa-b"><a class="passa-wa" href="{esc(wa)}" target="_blank" rel="noopener">{ICONE["wa"]}<span>Manda su WhatsApp</span>'
            '<span class="vh"> (si apre in una nuova finestra)</span></a>'
            f'<button type="button" class="cpy passa-cp" data-url="{esc(url)}">{ICONE["link"]}<span>Copia il link</span></button></div></div></section>')


def stato_cls(st):
    return {'ufficiale': 'ok', 'annunciato': 'an', 'in attesa': 'at'}[st]


def c_candidati_breve(p, a):
    out = []
    for c in C.cand['candidati']:
        href = '#centrodestra' if c['id'] == 'centrodestra' else f'#c-{c["id"]}'
        cdx = ' cdx' if c['stato'] == 'in attesa' else ''
        out.append(
            f'<article class="oc{cdx}"><p class="oc-top"><span class="ar">{c["area"]}</span>'
            f'<span class="st {stato_cls(c["stato"])}">{c["stato"]}</span></p>'
            f'<h3>{esc(c["nome"])}</h3><p>{c["chi"]}</p><p class="note">{c["programma"]}</p>'
            f'<p class="pf"><b aria-hidden="true">+</b><span><span class="vh">A favore: </span>{c["pro"]}</span></p>'
            f'<p class="pf"><b class="m" aria-hidden="true">−</b><span><span class="vh">Contro: </span>{c["contro"]}</span></p>'
            f'<a class="more" href="{href}">Scheda completa<span class="vh"> di {esc(c["nome"])}</span> →</a></article>')
    return '<div class="ov">' + ''.join(out) + '</div>'


def corsa_svg(R, oggi, W=1000, H=340):
    T0, T1 = dt.date(2026, 1, 1), dt.date(2027, 6, 30)
    v0, v1 = dt.date(2027, 4, 15), dt.date(2027, 6, 15)
    lw, pr, top, bot = 110, 16, 34, 30
    pl = lw + 8

    def x(d):
        d = min(max(d, T0), T1)
        return pl + (d - T0).days / (T1 - T0).days * (W - pl - pr)

    def f(v):
        return f'{v:.1f}'.rstrip('0').rstrip('.')
    lh = (H - top - bot) / max(1, len(R))
    bh = min(16, lh * .35)
    g = [f'<rect x="{f(x(v0))}" y="{top - 10}" width="{f(x(v1) - x(v0))}" height="{H - top - bot + 10}" style="fill:var(--lake)" opacity=".16"/>',
         f'<text x="{f((x(v0) + x(v1)) / 2)}" y="{top - 16}" text-anchor="middle" style="font-weight:600;fill:var(--lake)">voto</text>']
    for y in (2026, 2027):
        for m in range(12):
            v = dt.date(y, m + 1, 1)
            if v < T0 or v > T1:
                continue
            X = x(v)
            big = m == 0
            g.append(f'<line x1="{f(X)}" x2="{f(X)}" y1="{top - 6}" y2="{H - bot}" style="stroke:var(--rule)" stroke-width="{1.5 if big else 1}"/>')
            if m % 2 == 0:
                g.append(f'<text x="{f(X + 3)}" y="{H - bot + 18}" style="font-size:13px;fill:var(--mut)">{MN[m]}{" " + str(y) if big else ""}</text>')
    g.append(f'<line x1="{f(x(oggi))}" x2="{f(x(oggi))}" y1="{top - 10}" y2="{H - bot}" style="stroke:var(--red)" stroke-width="2"/>'
             f'<text x="{f(x(oggi) - 4)}" y="{top - 16}" text-anchor="end" style="font-weight:600;fill:var(--red)">oggi</text>')
    for i, r in enumerate(R):
        cy = top + lh * i + lh / 2
        a, b = x(pd(r['from'])), x(v1)
        col = r.get('col') if re.match(r'^--[a-z]+$', r.get('col') or '') else '--lake'
        g.append(f'<text x="{lw}" y="{f(cy + 5)}" text-anchor="end" style="font-weight:600">{esc(r["n"])}</text>')
        if r.get('dash'):
            g.append(f'<rect x="{f(a)}" y="{f(cy - bh / 2)}" width="{f(max(b - a, 4))}" height="{f(bh)}" rx="2" style="fill:none;stroke:var({col})" stroke-width="1.5" stroke-dasharray="5 4"/>')
        else:
            g.append(f'<rect x="{f(a)}" y="{f(cy - bh / 2)}" width="{f(max(b - a, 4))}" height="{f(bh)}" rx="2" style="fill:var({col})" opacity=".9"/>')
        if r.get('arrow'):
            g.append(f'<path d="M{pl - 2} {f(cy)} l8 -{f(bh / 2 + 3)} v{f(bh + 6)}z" style="fill:var(--red)"/>')
        g.append(f'<text x="{f(a + 10 if r.get("arrow") else a)}" y="{f(cy - bh / 2 - 6)}" style="font-size:13px;fill:var(--mut)">{esc(r["lbl"])}</text>')
    return ''.join(g)


def c_corsa(p, a):
    R = C.corsa
    desc = '; '.join(f'{r["n"]}: {r["lbl"]}' for r in R)
    dati_r = json.dumps(R, ensure_ascii=False, separators=(',', ':'))
    return (f'<figure class="fig"><svg id="corsa-svg" viewBox="0 0 1000 340" data-r="{esc(dati_r)}" role="img" aria-label="Corsie dei candidati dalla data di discesa in campo alla finestra di voto. {esc(desc)}.">'
            f'{corsa_svg(R, C.oggi)}</svg></figure>')


def c_schede(p, a):
    out = []
    for c in C.cand['candidati']:
        s = c.get('scheda')
        if not s:
            continue
        cid = 'c-' + c['id']
        righe = ''.join(
            f'<tr><td data-l="{esc(s["colonne"][0])}">{x["testo"]}</td><td data-l="{esc(s["colonne"][1])}"><span class="fz {x["livello"]}">{x["giudizio"]}</span></td>'
            f'<td data-l="{esc(s["colonne"][2])}">{x["perche"]}</td></tr>' for x in s['proposte'])
        dl = ''.join(f'<dt>{x["voce"]}</dt><dd>{x["testo"]}</dd>' for x in s['dati'])
        out.append(
            f'<details class="card" id="{cid}"><summary><span class="sm-h"><h3>{esc(s["nome"])}</h3><span class="tag">{s["etichetta"]}</span></span>'
            f'<span class="sv">{s["sintesi"]}</span><span class="op2" aria-hidden="true"></span></summary>'
            f'<div class="cardin"><div class="who">{condividi(p, cid, "Scheda di " + s["nome"], immagine_scheda(c["id"]))}<dl>{dl}</dl></div>'
            f'<div><h4>{s["titolo_proposte"]}</h4><div class="tw"><table class="stack"><thead><tr>'
            + ''.join(f'<th scope="col">{x}</th>' for x in s['colonne']) +
            f'</tr></thead><tbody>{righe}</tbody></table></div><p class="verdict">{s["conclusione"]}</p>'
            f'{box_novita(c=c["id"])}</div></div></details>')
    return '<div class="cards">' + ''.join(out) + '</div>'


def c_centrodestra_nomi(p, a):
    return '<div class="cdx-g">' + ''.join(
        f'<div><b>{esc(n["nome"])}</b><span>{n["testo"]}</span></div>' for n in C.cand['centrodestra_nomi']) + '</div>'


def nk(n):
    return hashlib.md5(n['titolo'].encode('utf-8')).hexdigest()[:8]


def li_novita(n):
    f = f' (<a href="{esc(n["fonte"])}" rel="noopener">{esc(n.get("fonte_nome") or "fonte")}</a>)' if ok_url(n.get('fonte')) else ''
    return f'<li data-nk="{nk(n)}"><time datetime="{esc(n["data"])}">{esc(fd(n["data"]))}</time> · {esc(n["titolo"])}{f}</li>'


def box_novita(c=None, t=None):
    lst = [n for n in C.novita if (t and n.get('tema') == t) or (c and n.get('candidato') == c)][:3]
    attr = f'data-c="{esc(c)}"' if c else f'data-t="{esc(t)}"'
    if not lst:
        return f'<aside class="nv" {attr} hidden></aside>'
    return f'<aside class="nv" {attr} aria-label="Ultime notizie"><p class="nv-h">Ultime notizie</p><ul>' + ''.join(li_novita(n) for n in lst) + '</ul></aside>'


def c_novita(p, a):
    return box_novita(c=a.get('c'), t=a.get('t'))


def tabella(colonne, righe, cls='stack'):
    th = ''.join(f'<th scope="col">{c}</th>' for c in colonne)
    body = ''.join('<tr>' + ''.join(f'<td data-l="{esc(colonne[i])}">{v}</td>' for i, v in enumerate(r)) + '</tr>' for r in righe)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def c_matrice(p, a):
    m = C.matrice
    cols = ['Candidato'] + m['temi']
    rows = []
    for r in m['righe']:
        rows.append([f'<b>{esc(r["candidato"])}</b>'] + [f'<span class="{c["tipo"]}">{c["testo"]}</span>' for c in r['celle']])
    key = ''.join(f'<span><i class="k-{k}" aria-hidden="true"></i>{v}</span>' for k, v in m['legenda'].items())
    return tabella(cols, rows, 'stack mx') + f'<div class="key">{key}</div>'


def c_tavola(p, a):
    """Tavola di un tema: immagine da girare (da _src/tavole_img.py) e tabella con le fonti."""
    t = C.tavole[a['id']]
    img = f'{p["percorso"]}tavola.png'
    if not os.path.exists(os.path.join(ROOT, img.lstrip('/'))):
        fail(f'Manca {img}: lancia python3 _src/tavole_img.py')
    alt = t['titolo'] + ': ' + t['occhiello'].lower() + '. ' + ' '.join(f'{r["nome"]}: {r["breve"]}' for r in t['righe'])
    fig = (f'<figure class="tavola"><img src="{img}" width="1080" height="1350" loading="lazy" alt="{esc(alt)}">'
           f'<figcaption><a href="{img}" download="faro-como-2027-{esc(a["id"])}.png">Scarica l\'immagine da girare</a></figcaption></figure>')
    rows = [[f'<b>{esc(r["nome"])}</b><br><span class="note">{esc(r["ruolo"])}</span>'] + r['celle'] for r in t['righe']]
    return tabella(['Candidato'] + t['colonne'], rows) + fig


def c_edifici(p, a):
    e = C.edifici
    rows = [[f'<b>{x["nome"]}</b>', x['proprieta'], x['fermo_da'], x['situazione'], x['stato']] for x in e['edifici']]
    return tabella(e['colonne'], rows)


def c_imposta(p, a):
    G = C.conti['imposta_soggiorno']
    mx = max(g['milioni'] for g in G)
    return '<div class="bars">' + ''.join(
        f'<div class="bar"><span>{g["anno"]}</span><div class="{"p" if g.get("previsione") else ""}" style="width:{pct(g["milioni"] / mx * 100)}"></div>'
        f'<em>{nf(g["milioni"])} mln{" (prev.)" if g.get("previsione") else ""}</em></div>' for g in G) + '</div>'


def c_investimenti(p, a):
    INV = C.conti['investimenti']
    mx = max(r['stanziato'] for r in INV)
    out = []
    for r in INV:
        lab = f'{r["anno"]}{" <i>cambio giunta</i>" if r["anno"] == 2022 else ""}'
        out.append(f'<div><span>{lab}</span><div class="tr" style="width:{pct(r["stanziato"] / mx * 100)}"><b style="width:{pct(r["impegnato"] / r["stanziato"] * 100)}"></b></div>'
                   f'<em><strong>{jsround(r["impegnato"] / r["stanziato"] * 100)}%</strong> · {nf(r["impegnato"])} su {nf(r["stanziato"])}</em>'
                   f'<em class="pg">pagati {nf(r["pagato"])}</em></div>')
    return '<div class="inv" role="list">' + ''.join(o.replace('<div><span>', '<div role="listitem"><span>', 1) for o in out) + '</div>'


def c_spesa(p, a):
    M = C.conti['spesa_per_area']
    mx = max(m['y2025'] for m in M)
    out = []
    for m in M:
        d = jsround((m['y2025'] / m['y2019'] - 1) * 100)
        out.append(f'<div><span>{m["area"]}</span><b style="width:{pct(m["y2025"] / mx * 100)}"></b><em>{nf(m["y2025"])}</em><em class="dv">{"+" if d > 0 else ""}{d}%</em></div>')
    return '<div class="hb mis">' + ''.join(out) + '</div>'


def c_entrate(p, a):
    rows = [[f'<b>{e["voce"]}</b>', 'n.c.' if e['y2019'] is None else nf(e['y2019']), nf(e['y2022']), nf(e['y2025']) + (e.get('nota') or '')]
            for e in C.conti['entrate']]
    return tabella(['Voce', '2019', '2022', '2025'], rows)


def c_indennita(p, a):
    rows = [[f'<b>{r["carica"]}</b>', migliaia(jsround(r['fino_2021'])) + ' €', migliaia(r['dal_2024']) + ' €',
             f'+{jsround((r["dal_2024"] / r["fino_2021"] - 1) * 100)}%'] for r in C.conti['indennita']]
    return tabella(['Carica', 'Fino al 2021', 'Dal 2024', 'Aumento'], rows)


def c_previsione(p, a):
    rows = [[f'<b>{r["voce"]}</b>', nf(r['y2026'], 2), nf(r['y2027'], 2), nf(r['y2028'], 2)] for r in C.conti['previsione']]
    return tabella(['Voce', '2026', '2027', '2028'], rows)


def c_calendario(p, a):
    return '<ul class="cal">' + ''.join(
        f'<li class="{"v" if s.get("voto") else ""}"><time datetime="{s["data"]}">{s["quando"]}</time><span>{s["testo"]}</span></li>'
        for s in C.cal['scadenze']) + '</ul>'


def c_decisioni(p, a):
    return '<ul class="todo">' + ''.join(f'<li><b>{t["titolo"]}</b>{t["testo"]}</li>' for t in C.cal['decisioni']) + '</ul>'


def e_nuova(n):
    """Notizia dell'ultimo gruppo aggiunto (campo "agg" uguale al più recente): resta in evidenza fino al gruppo successivo."""
    ult = max((x.get('agg') or '' for x in C.novita), default='')
    return bool(ult) and n.get('agg') == ult


def c_novita_aggiornamento(p, a):
    """Riquadro in home: le notizie entrate con l'ultimo aggiornamento."""
    lst = [n for n in C.novita if e_nuova(n)]
    if not lst:
        return ''
    mostra = lst[:6]
    piu = f': qui le {len(mostra)} più recenti' if len(lst) > len(mostra) else ''
    return ('<section class="band nvb" id="nuovo" aria-labelledby="nuovo-h"><div class="wrap">'
            f'<p class="sec-lab">Aggiornamento del {fdl(pd(lst[0]["agg"]))}</p>'
            f'<h2 id="nuovo-h">Cosa c\'è di nuovo</h2>'
            f'<p class="nvb-s">{len(lst)} {"notizia entrata" if len(lst) == 1 else "notizie entrate"} con l\'ultimo aggiornamento{piu}. Il Faro si aggiorna il lunedì mattina e il venerdì sera.</p>'
            f'<div class="feed">{"".join(item_novita(n) for n in mostra)}</div>'
            '<p class="nvb-l"><a href="/voto/#novita">Tutte le novità, settimana per settimana →</a></p></div></section>')


def item_novita(n):
    u = f'<a href="{esc(n["fonte"])}" rel="noopener">{esc(n.get("fonte_nome") or "Fonte")}</a>' if ok_url(n.get('fonte')) else ''
    nuovo = '<span class="nuovo">Nuovo</span>' if e_nuova(n) else ''
    return (f'<article class="it{" it-new" if nuovo else ""}" data-nk="{nk(n)}" data-tema="{esc(n.get("tema", ""))}"><p class="it-m">{nuovo}<time datetime="{esc(n["data"])}">{esc(fd(n["data"]))}</time>'
            f'<span class="tg">{esc(TEMI.get(n.get("tema"), n.get("tema", "")))}</span></p><h4>{esc(n["titolo"])}</h4><p>{esc(n["testo"])}</p>{u}</article>')


def settimana(d):
    lun = d - dt.timedelta(days=d.weekday())
    dom = lun + dt.timedelta(days=6)
    if lun.month == dom.month:
        return lun, f'Settimana dal {lun.day} al {dom.day} {MF[dom.month - 1]} {dom.year}'
    if lun.year == dom.year:
        return lun, f'Settimana dal {lun.day} {MF[lun.month - 1]} al {dom.day} {MF[dom.month - 1]} {dom.year}'
    return lun, f'Settimana dal {fdl(lun)} al {fdl(dom)}'


def c_archivio(p, a):
    used = ['tutte'] + [k for k in TEMI if any(n.get('tema') == k for n in C.novita)]
    chips = ''.join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if k == "tutte" else "false"}">{"Tutte" if k == "tutte" else TEMI[k]}</button>' for k in used)
    gruppi = []
    for n in C.novita:
        lun, lab = settimana(pd(n['data']))
        if not gruppi or gruppi[-1][0] != lun:
            gruppi.append((lun, lab, []))
        gruppi[-1][2].append(n)
    body = ''.join(f'<div class="week"><h3>{lab}</h3><div class="feed">{"".join(item_novita(n) for n in lst)}</div></div>' for _, lab, lst in gruppi)
    if not body:
        body = '<p class="note">Nessuna novità per ora.</p>'
    return f'<div class="chips chips-f" role="group" aria-label="Filtra per tema">{chips}</div><div id="feed">{body}</div>'


def c_countdown(p, a):
    giorni = max((C.voto - C.oggi).days, 0)
    if C.data_voto:
        txt = f'giorni al voto del {fd(C.data_voto.isoformat())}.'
    else:
        txt = "giorni al 15 aprile 2027, primo giorno utile. Data non ancora fissata: l'ipotesi più citata è maggio."
    cls = a.get('classe', '')
    return (f'<div class="tile cd {cls}"><h3>Alla finestra di voto</h3><div class="big cdn" data-voto="{C.voto.isoformat()}">{giorni}</div><p class="cd-t">{txt}</p></div>')


def c_in_corsa(p, a):
    out = []
    for c in C.cand['candidati']:
        href = '/candidati/#centrodestra' if c['id'] == 'centrodestra' else f'/candidati/#c-{c["id"]}'
        out.append(f'<li><a href="{href}"><i class="{stato_cls(c["stato"])}" aria-hidden="true"></i>{esc(c["nome"])}<span class="vh"> ({c["stato"]})</span></a></li>')
    return '<ul class="chipl">' + ''.join(out) + '</ul>'


def c_ultime(p, a):
    lst = C.novita[:4]
    if not lst:
        return '<ul class="mini" id="lastn"><li class="note">Nessuna novità.</li></ul>'
    return '<ul class="mini" id="lastn">' + ''.join(f'<li data-nk="{nk(n)}"><time datetime="{esc(n["data"])}">{esc(fd(n["data"]))}</time> · {esc(n["titolo"])}</li>' for n in lst) + '</ul>'


def c_prossime(p, a):
    lst = [s for s in C.cal['scadenze'] if pd(s['data']) >= C.oggi]
    return '<ul class="mini" id="nextd">' + ''.join(f'<li data-d="{s["data"]}"><time datetime="{s["data"]}">{s["quando"]}</time> · {s["testo"]}</li>' for s in lst[:5]) + '</ul>'


def hb(righe):
    out = []
    for r in righe:
        cls = ' class="g"' if r.get('stile') == 'neutro' else ''
        v = r['valore']
        out.append(f'<div><span>{r["voce"]}</span><b{cls} style="width:{pct(v)}"></b><em>{str(v).replace(".", ",")}%</em></div>')
    return '<div class="hb">' + ''.join(out) + '</div>'


def c_sondaggi(p, a):
    s = C.sond
    breve = ''.join(f'<li>{x}</li>' for x in s['in_breve'])
    ril = ''
    for r in s['rilevazioni']:
        dl = ''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in r['scheda'])
        ril += f'<article class="ril" id="sond-{r["id"]}"><h3>{r["titolo"]}</h3><dl>{dl}</dl><p class="note">Fonti {r["fonti"]}</p></article>'
    graf = ''
    for g in s['grafici']:
        w = ' w12' if g['id'] == 'problemi' else ' w6'
        graf += f'<div class="tile{w}" id="sond-{g["id"]}"><h3>{g["titolo"]}</h3>{hb(g["righe"])}<p class="note">{g["nota"]}</p></div>'
    return (f'<div class="sond" id="sondaggi" data-sondaggio>'
            f'<p class="sec-lab">Sondaggi</p><h2 id="sond-h">I sondaggi pubblicati finora</h2>'
            f'<p class="note">Per ogni rilevazione: istituto, committente, date e campione. Dal quindicesimo giorno prima del voto la legge vieta di pubblicare sondaggi (L. 28/2000, art. 8): da quel giorno questo riquadro non comparirà più.</p>'
            f'<ul class="sond-breve">{breve}</ul><div class="ril-g">{ril}</div><div class="dash">{graf}</div></div>')


def c_pollnote(p, a):
    hid = '' if C.sondaggi_spenti else ' hidden'
    return f'<p class="note pollnote" id="pollnote"{hid}>{esc(C.sond["nota_legge"])}</p>'


def c_ingressi(p, a):
    out = []
    for pg in C.pagine['pagine']:
        if pg['id'] == 'home' or pg.get('genitore'):
            continue
        out.append(f'<li><a class="ing" href="{pg["percorso"]}"><span class="ing-n">{pg["numero"]}</span>{ICONE[pg["icona"]]}'
                   f'<b>{esc(pg["menu"])}</b><span class="ing-t">{esc(pg["ingresso"])}</span><span class="ing-go" aria-hidden="true">→</span></a></li>')
    return '<ul class="ingressi">' + ''.join(out) + '</ul>'


def c_scena(p, a):
    return leggi(os.path.join(SRC, 'modelli', 'scena.svg')).strip()


def c_aggiornato(p, a):
    return f'<span class="upd">{fdl(C.aggiornato)}</span>'


def c_condividi(p, a):
    extra = ''
    img = a.get('immagine', '')
    if img and os.path.exists(os.path.join(ROOT, img)):
        extra = f'<a class="img" href="/{esc(img)}" download="{esc(os.path.basename(img))}">{ICONE["img"]}<span>Immagine da girare</span></a>'
    return condividi(p, a.get('id', ''), a.get('titolo', p.get('h1', '')), extra)


def c_dieci_numeri(p, a):
    d = C.fine2026
    li = ''.join(f'<li><b>{esc(x["n"])}</b><span>{esc(x["t"])} [[{x["f"]}]]</span></li>' for x in d['numeri'])
    return f'<ol class="dieci">{li}</ol>'


def c_glossario(p, a):
    out = []
    for g in sorted(C.glos['termini'], key=lambda g: g['termine'].lower()):
        out.append(f'<div id="g-{slug(g["chiave"])}"><dt>{esc(g["termine"])}</dt><dd>{esc(g["definizione"])}</dd></div>')
    return '<dl class="glos">' + ''.join(out) + '</dl>'


def c_fonti_complete(p, a):
    out = []
    n = 0
    for cat in C.fonti['categorie']:
        st = n + 1
        items = ''
        k = 0
        for f in cat['fonti']:
            n += 1
            if f.get('sondaggio') and C.sondaggi_spenti:
                continue
            k += 1
            items += f'<li value="{n}"><a href="{esc(f["url"])}" rel="noopener">{esc(f["titolo"])}</a></li>'
        out.append(f'<details class="fcat"><summary>{esc(cat["nome"])} <span>({k})</span></summary><ol class="src" start="{st}">{items}</ol></details>')
    return '<div class="fonti-all">' + ''.join(out) + '</div>'


# ---------------------------------------------------------------- V2: mappa, confronto, calendario

MAPPA_SVG = (
    '<svg class="mp-svg" viewBox="0 0 1000 700" aria-hidden="true" focusable="false">'
    '<rect class="mp-land" x="0" y="0" width="1000" height="700"/>'
    '<path class="mp-hill" d="M600 120 C680 170 760 260 800 380 C830 470 900 520 1000 540 L1000 0 L740 0 C700 50 650 90 600 120Z"/>'
    '<path class="mp-hill" d="M0 300 C70 280 140 330 190 420 C230 500 220 600 260 700 L0 700Z"/>'
    '<path class="mp-lake" d="M120 0 C200 90 300 170 360 250 C385 285 400 312 425 322 L520 322 C548 304 562 262 592 200 C632 120 690 60 760 0Z"/>'
    '<path class="mp-wave" d="M380 120 q20 -8 40 0 t40 0 M470 70 q20 -8 40 0 t40 0 M430 210 q20 -8 40 0 t40 0"/>'
    '<path class="mp-rail" d="M120 700 C200 560 260 470 300 400 C330 350 350 330 372 316"/>'
    '<path class="mp-rail" d="M620 700 C600 600 590 520 575 440"/>'
    '<rect class="mp-walls" x="420" y="334" width="112" height="108" rx="6"/>'
    '<text class="mp-lab" x="476" y="384" text-anchor="middle">Città</text>'
    '<text class="mp-lab" x="476" y="404" text-anchor="middle">murata</text>'
    '<text class="mp-lab mp-lab-l" x="470" y="150" text-anchor="middle">Lago di Como</text>'
    '<text class="mp-lab mp-lab-s" x="820" y="200" text-anchor="middle">Brunate</text>'
    '<text class="mp-lab mp-lab-s" x="150" y="470" text-anchor="middle">collina</text>'
    '<g class="mp-nord"><path d="M940 56 l12 30 h-24z"/><text x="940" y="112" text-anchor="middle">N</text></g>'
    '%%PUNTI%%</svg>')


def c_mappa_edifici(p, a):
    E = C.edifici['edifici']
    col = C.edifici['colonne']
    punti, pins, lis = [], [], []
    for i, x in enumerate(E, 1):
        m = x.get('mappa')
        if not m or 'id' not in x:
            fail(f'edifici.json: a «{x["nome"]}» mancano id o posizione sulla mappa')
        X, Y = m['x'] * 10, m['y'] * 7
        punti.append(f'<g class="mp-dot"><circle cx="{X}" cy="{Y}" r="17"/><text x="{X}" y="{Y + 6}" text-anchor="middle">{i}</text></g>')
        nm = re.sub(r'<[^>]+>', '', x['nome'])
        pins.append(f'<button type="button" class="mp-pin" style="left:{m["x"]}%;top:{m["y"]}%" data-i="{esc(x["id"])}" aria-controls="mp-{esc(x["id"])}" aria-pressed="false">'
                    f'<span aria-hidden="true">{i}</span><span class="vh">{esc(nm)}: mostra la scheda</span></button>')
        lis.append(f'<li id="mp-{esc(x["id"])}" class="mp-c"><h4><span class="mp-n" aria-hidden="true">{i}</span>{x["nome"]}</h4>'
                   f'<dl><dt>{col[1]}</dt><dd>{x["proprieta"]}</dd><dt>{col[2]}</dt><dd>{x["fermo_da"]}</dd>'
                   f'<dt>{col[4]}</dt><dd>{x["stato"]}</dd></dl><p>{x["situazione"]}</p></li>')
    svg = MAPPA_SVG.replace('%%PUNTI%%', ''.join(punti))
    return (f'<div class="mp" id="mappa-edifici"><h3>Dove sono: mappa degli edifici fermi</h3>'
            f'<p class="note">Schema indicativo, non in scala: le posizioni sono approssimative e servono solo a orientarsi. '
            f'<span class="mp-js">Tocca o seleziona un numero per aprire la scheda dell\'edificio.</span></p>'
            f'<div class="mp-g"><figure class="mp-fig" role="group" aria-label="Schema indicativo di Como, non in scala, con {len(E)} edifici fermi">'
            f'{svg}<div class="mp-pins">{"".join(pins)}</div><figcaption class="mp-cap">Schema indicativo, non in scala</figcaption></figure>'
            f'<ol class="mp-l" aria-live="polite">{"".join(lis)}</ol></div></div>')


def c_confronto(p, a):
    m = C.matrice
    righe = m['righe']
    ids = [slug(r['candidato']) for r in righe]
    cand = {c['id']: c for c in C.cand['candidati']}
    dossier = {'Mobilità e parcheggi': 'mobilita', 'Stadio e Como 1907': 'stadio', 'Turismo': 'turismo',
               'Edifici fermi': 'edifici', 'Cultura e sport': 'cultura'}
    opz = ''
    gruppo = ''
    for r, i in zip(righe, ids):
        c = cand.get(i)
        if c and c['stato'] == 'in attesa':
            gruppo += f'<option value="{i}">{esc(r["candidato"])} (nessun candidato)</option>'
        else:
            opz += f'<option value="{i}">{esc(r["candidato"])}</option>'
    if gruppo:
        opz = f'<optgroup label="Candidati, in ordine alfabetico">{opz}</optgroup><optgroup label="Coalizione senza candidato">{gruppo}</optgroup>'
    temi = ''.join(f'<button type="button" data-t="{k}" aria-pressed="{"true" if k == 0 else "false"}">{esc(t)}</button>' for k, t in enumerate(m['temi']))
    celle = []
    for r, i in zip(righe, ids):
        c = cand.get(i)
        scheda = '/candidati/#centrodestra' if i == 'centrodestra' else f'/candidati/#c-{i}'
        nome = c['nome'] if c else r['candidato']
        for k, x in enumerate(r['celle']):
            f = x.get('fonti') or []
            nota = ' [[' + '|'.join(f) + ']]' if f else ''
            if f:
                fonte = ''
            elif x['tipo'] == 'a':
                fonte = '<p class="cf-f">Nessuna presa di posizione trovata nelle fonti consultate.</p>'
            else:
                fonte = f'<p class="cf-f">Senza fonte puntuale in questa tabella: vedi <a href="{scheda}">la scheda</a>.</p>'
            link = f' · <a href="/temi/#{dossier[m["temi"][k]]}">dossier {esc(m["temi"][k])}</a>' if m['temi'][k] in dossier else ''
            celle.append(f'<div data-c="{i}" data-t="{k}"><h4>{esc(nome)}</h4><p class="cf-tx">{x["testo"]}{nota}</p>'
                         f'<p class="cf-k">{esc(m["legenda"][x["tipo"]])}</p>{fonte}'
                         f'<p class="cf-l"><a href="{scheda}">Scheda completa</a>{link}</p></div>')
    return (f'<div class="cf" id="cf"><div class="cf-ctl">'
            f'<label class="cf-s"><span>Primo candidato</span><select id="cf-a">{opz}</select></label>'
            f'<label class="cf-s"><span>Secondo candidato</span><select id="cf-b">{opz}</select></label></div>'
            f'<div class="chips cf-t" role="group" aria-label="Tema da confrontare">{temi}</div>'
            f'<div class="cf-g" id="cf-g" aria-live="polite"><div class="cf-col"></div><div class="cf-col"></div></div>'
            f'<div class="cf-d" hidden>{"".join(celle)}</div></div>'
            f'<div class="cf-nojs">{c_matrice(p, a)}</div>')


def testo_puro(s):
    s = re.sub(r'\s?\[\[[^\]]*\]\]', '', s)
    s = re.sub(r'\(\(([^()|]+?)(?:\|[^()]+?)?\)\)', r'\1', s)
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def c_calendario_ics(p, a):
    ev = []
    for s in C.cal['scadenze']:
        d = pd(s['data'])
        preciso = bool(re.match(r'^\d{1,2} [a-z]+$', s['quando']))
        if s.get('voto'):
            if C.data_voto:
                ev.append({'d': C.data_voto.isoformat(), 'f': C.data_voto.isoformat(), 't': 'Como 2027: si vota (primo turno)',
                           'n': 'Data fissata. Il ballottaggio, se serve, è due settimane dopo.'})
            else:
                ev.append({'d': d.isoformat(), 'f': '2027-06-15', 't': 'Como 2027: finestra di voto (data da fissare)',
                           'n': testo_puro(s['testo'])})
            continue
        ev.append({'d': d.isoformat(), 'f': d.isoformat(), 't': ('' if preciso else '(data indicativa) ') + testo_puro(s['testo']),
                   'n': 'Quando: ' + testo_puro(s['quando']) + ('.' if preciso else '. Data indicativa: il giorno esatto non è fissato.')})
    j = json.dumps(ev, ensure_ascii=False, separators=(',', ':'))
    return (f'<div class="ics"><button type="button" class="ics-b" data-ev="{esc(j)}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4M12 13v5M9.5 15.5h5"/></svg>'
            f'<span>Aggiungi le date al calendario</span></button>'
            f'<p class="note ics-n">Scarica un file .ics con le scadenze future e la finestra di voto, da aprire con il calendario del telefono o del computer. '
            f'Il file è creato nel tuo browser: nessun dato viene inviato.</p></div>')


COMPONENTI = {
    'candidati_breve': c_candidati_breve, 'corsa': c_corsa, 'schede': c_schede, 'centrodestra_nomi': c_centrodestra_nomi,
    'tavola': c_tavola, 'novita': c_novita, 'novita_aggiornamento': c_novita_aggiornamento, 'matrice': c_matrice, 'edifici': c_edifici, 'imposta_soggiorno': c_imposta,
    'investimenti': c_investimenti, 'spesa_per_area': c_spesa, 'entrate': c_entrate, 'indennita': c_indennita,
    'previsione': c_previsione, 'calendario': c_calendario, 'decisioni': c_decisioni, 'archivio_novita': c_archivio,
    'countdown': c_countdown, 'in_corsa': c_in_corsa, 'ultime_novita': c_ultime, 'prossime_scadenze': c_prossime,
    'sondaggi': c_sondaggi, 'pollnote': c_pollnote, 'ingressi': c_ingressi, 'scena': c_scena, 'aggiornato': c_aggiornato,
    'condividi': c_condividi, 'dieci_numeri': c_dieci_numeri, 'glossario': c_glossario, 'fonti_complete': c_fonti_complete,
    'mappa_edifici': c_mappa_edifici, 'confronto': c_confronto, 'calendario_ics': c_calendario_ics,
}


def slug(s):
    s = s.lower()
    for a, b in (('à', 'a'), ('è', 'e'), ('é', 'e'), ('ì', 'i'), ('ò', 'o'), ('ù', 'u')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def espandi(testo, pagina, nome_file):
    def rep(m):
        parti = shlex.split(m.group(1))
        nome, args = parti[0], {}
        for x in parti[1:]:
            k, _, v = x.partition('=')
            args[k] = v
        if nome not in COMPONENTI:
            fail(f'{nome_file}: componente sconosciuto {{{{{nome}}}}}')
        return COMPONENTI[nome](pagina, args)
    return re.sub(r'\{\{(.+?)\}\}', rep, testo)


# ---------------------------------------------------------------- sondaggi

def togli_sondaggi(h):
    """Toglie ogni elemento con l'attributo data-sondaggio (con tutto il contenuto)."""
    while True:
        m = re.search(r'<([a-zA-Z][a-zA-Z0-9]*)\b(?=[^>]*\sdata-sondaggio(?=[\s=>]))[^>]*>', h)
        if not m:
            return h
        tag = m.group(1).lower()
        depth, i = 1, m.end()
        rx = re.compile(r'<(/?)' + tag + r'\b[^>]*>', re.I)
        while depth:
            n = rx.search(h, i)
            if not n:
                fail(f'Elemento <{tag} data-sondaggio> non chiuso')
            depth += -1 if n.group(1) else 1
            i = n.end()
        h = h[:m.start()] + h[i:]


# ---------------------------------------------------------------- note fonte

def trova_fonte(k, dove):
    hits = [i for i, s in enumerate(C.src) if k in s['u']]
    if not hits:
        fail(f'{dove}: la nota [[{k}]] non corrisponde a nessuna fonte in _src/dati/fonti.json')
    if len(hits) > 1:
        C.avvisi.append(f'nota [[{k}]] ambigua ({len(hits)} fonti): uso «{C.src[hits[0]]["t"]}»')
    return hits[0]


def risolvi_note(h, dove, stato):
    """stato: {'ordine': [indici globali], 'gruppi': {id: [indici]}, 'pop': [html]}"""
    def num(gi):
        if gi not in stato['ordine']:
            stato['ordine'].append(gi)
        return stato['ordine'].index(gi) + 1

    def rep(m):
        gruppo = m.group(1) == '!'
        keys = [k.strip() for k in m.group(2).split('|') if k.strip()]
        idx = [trova_fonte(k, dove) for k in keys]
        if gruppo:
            stato['ng'] += 1
            pid = f'fg-{stato["ng"]}'
            nums = [num(i) for i in idx]
            stato['gruppi'][pid] = idx
            lis = ''.join(f'<li value="{n}"><a href="{esc(C.src[i]["u"])}" rel="noopener" target="_blank">{esc(C.src[i]["t"])}</a></li>' for n, i in zip(nums, idx))
            stato['pop'].append(f'<div class="pop" id="{pid}" popover><p class="pop-h">Fonti di questo punto</p><ol>{lis}</ol></div>')
            lab = 'fonte' if len(idx) == 1 else f'{len(idx)} fonti'
            return (f'<button type="button" class="fnb" popovertarget="{pid}" aria-label="Fonti di questo punto: {esc("; ".join(C.src[i]["t"] for i in idx))}">'
                    f'{lab}</button>')
        links = []
        for i in idx:
            n = num(i)
            s = C.src[i]
            links.append(f'<a href="{esc(s["u"])}" target="_blank" rel="noopener" title="{esc(s["t"])}" aria-label="Fonte {n}: {esc(s["t"])}">{n}</a>')
        return '<sup class="fn">' + ''.join(links) + '</sup>'
    return re.sub(r'\s?\[\[(!?)([^\]]+)\]\]', rep, h)


def risolvi_glossario(h, dove, stato):
    def rep(m):
        vis, key = m.group(1), (m.group(2) or m.group(1))
        g = C.glos_map.get(key.lower())
        if not g:
            fail(f'{dove}: il termine (({key})) non è nel glossario (_src/dati/glossario.json)')
        gid = 'gl-' + slug(g['chiave'])
        if gid in stato['glos']:
            return vis
        stato['glos'].append(gid)
        stato['pop'].append(f'<div class="pop gl-pop" id="{gid}" popover><p class="pop-h">{esc(g["termine"])}</p><p>{esc(g["definizione"])}</p>'
                            f'<a href="/progetto/#glossario">Tutto il glossario</a></div>')
        return f'<button type="button" class="gl" popovertarget="{gid}">{vis}</button>'
    return re.sub(r'\(\(([^()|]+?)(?:\|([^()]+?))?\)\)', rep, h)


# ---------------------------------------------------------------- mini DOM per l'indice di ricerca

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class N:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.ch = tag, dict(attrs), parent, []

    def cls(self):
        return (self.attrs.get('class') or '').split()


class Albero(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = N('root', [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = N(tag, attrs, self.cur)
        self.cur.ch.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.ch.append(N(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, d):
        self.cur.ch.append(d)


ESCLUSI_TAG = {'nav', 'footer', 'form', 'script', 'style', 'svg', 'header', 'button', 'summary', 'noscript', 'figure'}
ESCLUSI_CLS = {'chipl', 'share', 'pop', 'fn', 'fnb', 'toc', 'vh', 'nv', 'chips', 'fonti-pag', 'fonti-all', 'pn', 'cf', 'cf-nojs', 'mp', 'tk-fig', 'tk-meta'}


def testo(n, salta_fn=True):
    if isinstance(n, str):
        return n
    if n.tag in ('script', 'style', 'svg'):
        return ''
    if salta_fn and (n.tag == 'sup' and 'fn' in n.cls() or 'fnb' in n.cls() or 'vh' in n.cls() or 'share' in n.cls()):
        return ''
    t = ''.join(testo(c, salta_fn) for c in n.ch)
    if n.tag in ('p', 'li', 'div', 'dd', 'dt', 'td', 'th', 'h2', 'h3', 'h4', 'br', 'time', 'b'):
        t = ' ' + t + ' '
    return t


def norm(s):
    import unicodedata
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def fonti_di(n, gruppi):
    out = []
    def walk(x):
        if isinstance(x, str):
            return
        if x.tag == 'sup' and 'fn' in x.cls():
            for a in x.ch:
                if not isinstance(a, str) and a.tag == 'a':
                    u = a.attrs.get('href')
                    for i, s in enumerate(C.src):
                        if s['u'] == u:
                            out.append(i)
                            break
        if x.tag == 'button' and 'fnb' in x.cls():
            out.extend(gruppi.get(x.attrs.get('popovertarget'), []))
        for c in x.ch:
            walk(c)
    walk(n)
    res = []
    for i in out:
        if i not in res:
            res.append(i)
    return res


def indicizza(main_html, pagina, gruppi):
    t = Albero()
    t.feed(main_html)
    voci = []
    menu = pagina['menu'] if pagina['id'] != 'home' else 'Home'

    def antenati(n):
        while n is not None:
            yield n
            n = n.parent

    def blocco(n):
        if n.tag in ('li', 'dd', 'p', 'blockquote'):
            return True
        if n.tag == 'tr' and n.parent is not None and n.parent.tag == 'tbody':
            return True
        if n.tag in ('div', 'article') and (set(n.cls()) & {'kf', 'it', 'oc', 'reg', 'ril'}):
            return True
        if n.tag == 'div' and n.parent is not None and (set(n.parent.cls()) & {'kn', 'cdx-g'}):
            return True
        return False

    def visita(n):
        if isinstance(n, str):
            return
        if n.tag in ESCLUSI_TAG or (set(n.cls()) & ESCLUSI_CLS):
            return
        if n.tag == 'details' and 'fcat' in n.cls():
            return
        if blocco(n):
            aggiungi(n)
            return
        for c in n.ch:
            visita(c)

    def aggiungi(n):
        if n.tag == 'tr':
            tab = n.parent.parent
            th = []
            for x in tab.ch:
                if not isinstance(x, str) and x.tag == 'thead':
                    for tr in x.ch:
                        if not isinstance(tr, str):
                            th = [re.sub(r'\s+', ' ', testo(c)).strip() for c in tr.ch if not isinstance(c, str)]
            celle = [c for c in n.ch if not isinstance(c, str)]
            parti = []
            for i, c in enumerate(celle):
                v = re.sub(r'\s+', ' ', testo(c)).strip()
                parti.append((th[i] + ': ' if i and i < len(th) else '') + v)
            tx = ' · '.join(parti)
            chiave = norm(testo(celle[0]))[:40] if celle else ''
        elif n.tag == 'dd':
            p = n.parent
            idx = p.ch.index(n)
            dtx = ''
            for x in reversed(p.ch[:idx]):
                if not isinstance(x, str) and x.tag == 'dt':
                    dtx = re.sub(r'\s+', ' ', testo(x)).strip()
                    break
            own = re.sub(r'\s+', ' ', testo(n)).strip()
            tx = (dtx + ': ' if dtx else '') + own
            chiave = norm(own)[:40]
        else:
            tx = re.sub(r'\s+', ' ', testo(n)).strip()
            chiave = norm(tx)[:40]
        if len(tx) < 12:
            return
        anc, ctx, card, sond = '', '', '', False
        for x in antenati(n):
            if 'data-sondaggio' in x.attrs:
                sond = True
            if x.tag == 'details' and 'card' in x.cls() and not card:
                for h in x.ch:
                    if not isinstance(h, str) and h.tag == 'summary':
                        nm = ''
                        def cerca_h3(y):
                            nonlocal nm
                            if isinstance(y, str) or nm:
                                return
                            if y.tag == 'h3':
                                nm = re.sub(r'\s+', ' ', testo(y)).strip()
                            for z in y.ch:
                                cerca_h3(z)
                        cerca_h3(h)
                        card = 'Scheda di ' + nm
            if not anc and x.attrs.get('id') and x.tag in ('details', 'article', 'section', 'div'):
                anc = x.attrs['id']
            if not ctx and x.attrs.get('data-toc'):
                ctx = x.attrs['data-toc']
        if not ctx and pagina['id'] == 'home':
            ctx = {'sintesi': 'In sintesi', 'quadro': 'Da qui al voto', 'sondaggi': 'I sondaggi pubblicati finora',
                   'come-funziona': 'Come funziona'}.get(anc, '')
        voce = {'p': pagina['percorso'], 'a': anc, 'c': menu + ' · ' + (card or ctx), 't': tx, 'k': chiave}
        f = fonti_di(n, gruppi)
        if f:
            voce['f'] = f
        if 'it' in n.cls():
            for a in n.ch:
                if not isinstance(a, str) and a.tag == 'a':
                    voce['e'] = [re.sub(r'\s+', ' ', testo(a)).strip(), a.attrs.get('href')]
        if sond:
            voce['s'] = 1
        voci.append(voce)

    visita(t.root)
    return voci


# ---------------------------------------------------------------- risposte pronte del Faro

def qa_json():
    out = []
    for q in C.qa['domande']:
        for k in ('id', 'pagine', 'domanda', 'risposta', 'link', 'link_testo', 'parole'):
            if k not in q:
                fail(f'domande.json: alla domanda {q.get("id", "?")} manca «{k}»')
        if C.sondaggi_spenti and q.get('sondaggio'):
            continue
        f = [[C.src[i]['t'], C.src[i]['u']] for i in (trova_fonte(k, 'domande.json') for k in q.get('fonti', []))]
        out.append({'id': q['id'], 'p': q['pagine'], 'q': q['domanda'], 'r': q['risposta'], 'f': f, 'l': q['link'],
                    'lt': q['link_testo'], 'w': q['parole']})
    return '<script type="application/json" id="faro-qa">' + json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'


# ---------------------------------------------------------------- pagine

def nav_html(attiva):
    out = []
    for pg in C.pagine['pagine']:
        if pg['id'] == 'home' or pg.get('genitore'):
            continue
        cur = ' aria-current="page"' if pg['id'] == attiva else ''
        out.append(f'<li><a href="{pg["percorso"]}"{cur}>{esc(pg["menu"])}</a></li>')
    return ''.join(out)


def toc_html(main):
    voci = []
    for m in re.finditer(r'<(?:section|article)\b([^>]*\bdata-toc="[^"]*"[^>]*)>', main):
        at = m.group(1)
        i = re.search(r'\bid="([^"]+)"', at)
        t = re.search(r'\bdata-toc="([^"]+)"', at)
        if i and t:
            voci.append((i.group(1), t.group(1)))
    if not voci:
        return ''
    lis = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in voci)
    return (f'<aside class="toc-w"><details class="toc" open><summary>In questa pagina</summary>'
            f'<nav aria-label="In questa pagina"><ol>{lis}</ol></nav></details></aside>')


def fonti_pagina(stato):
    if not stato['ordine']:
        return ''
    lis = ''.join(f'<li><a href="{esc(C.src[i]["u"])}" rel="noopener">{esc(C.src[i]["t"])}</a></li>' for i in stato['ordine'])
    return (f'<section class="fonti-pag" id="fonti-pagina" data-toc="Fonti di questa pagina"><h2>Fonti di questa pagina</h2>'
            f'<p class="note">I numeri accanto ai dati rimandano a queste fonti. L\'elenco completo, per tema, è nella pagina <a href="/progetto/#fonti">Il progetto</a>.</p>'
            f'<ol class="src">{lis}</ol></section>')


def prevnext(pagina):
    if pagina.get('genitore'):
        g = next(p for p in C.pagine['pagine'] if p['id'] == pagina['genitore'])
        return (f'<nav class="pn" aria-label="Torna alla sezione"><a class="pn-p" href="{g["percorso"]}"><span>← Torna alla sezione</span>'
                f'<b>{esc(g["menu"])}</b></a></nav>')
    pp = [p for p in C.pagine['pagine'] if not p.get('genitore')]
    i = [p['id'] for p in pp].index(pagina['id'])
    out = ''
    if i > 0:
        p = pp[i - 1]
        out += f'<a class="pn-p" href="{p["percorso"]}" rel="prev"><span>← Pagina precedente</span><b>{esc(p["menu"])}</b></a>'
    if i < len(pp) - 1:
        p = pp[i + 1]
        out += f'<a class="pn-n" href="{p["percorso"]}" rel="next"><span>Pagina successiva →</span><b>{esc(p["menu"])}</b></a>'
    return f'<nav class="pn" aria-label="Pagina precedente e successiva">{out}</nav>'


def head_meta(pagina):
    url = C.sito['url'] + pagina['percorso']
    title = pagina['title']
    desc = pagina['description']
    ogt = pagina.get('og_title', title)
    ogd = pagina.get('og_description', desc)
    ld = ''
    if pagina['id'] == 'home':
        ld = ('<script type="application/ld+json">' + json.dumps({
            '@context': 'https://schema.org', '@type': 'WebSite', 'name': C.sito['nome'], 'url': C.sito['url'] + '/',
            'inLanguage': 'it-IT', 'description': desc}, ensure_ascii=False) + '</script>')
    return dict(TITLE=esc(title), DESC=esc(desc), URL=esc(url), OGT=esc(ogt), OGD=esc(ogd), OGIMG=esc(C.sito['url'] + pagina.get('og_immagine', '/og.png')),
                OGTYPE='website' if pagina['id'] == 'home' else 'article', JSONLD=ld)


def minuti_lettura(h):
    """Tempo di lettura stimato (220 parole al minuto), senza grafici, dati nascosti e note."""
    h = re.sub(r'<(svg|script|style)\b.*?</\1>', ' ', h, flags=re.S)
    h = re.sub(r'<div class="cf-d" hidden>.*?</div></div>(?=<div class="cf-nojs">)', ' ', h, flags=re.S)
    h = re.sub(r'<sup class="fn">.*?</sup>|<button type="button" class="fnb".*?</button>', ' ', h, flags=re.S)
    n = len(re.findall(r'\w+', re.sub(r'<[^>]+>', ' ', h)))
    m = max(1, jsround(n / 220))
    return f'lettura circa {m} min · ' if m <= 8 else ''


def pagina_html(pagina, base):
    nome = pagina['testo']
    corpo = leggi(os.path.join(SRC, 'testi', nome))
    corpo = espandi(corpo, pagina, nome)
    if '{{' in corpo:
        fail(f'{nome}: segnaposto non risolto')
    stato = {'ordine': [], 'gruppi': {}, 'pop': [], 'glos': [], 'ng': 0}
    if C.sondaggi_spenti:
        corpo = togli_sondaggi(corpo)
    corpo = risolvi_note(corpo, nome, stato)
    corpo = risolvi_glossario(corpo, nome, stato)
    if '[[' in corpo or '((' in corpo:
        m = re.search(r'(\[\[|\(\().{0,40}', corpo)
        fail(f'{nome}: marcatore non risolto vicino a «{m.group(0)}»')
    fp = fonti_pagina(stato)
    home = pagina['id'] == 'home'
    if home:
        coda = '<div class="wrap">' + fp + '</div>' if fp else ''
        main = f'<main id="main" class="home">{corpo}{coda}</main>'
        layout = main
    else:
        kicker = 'I temi della città' if pagina.get('genitore') else f'Sezione {pagina["numero"]} di 5'
        hero = (f'<div class="phero"><div class="wrap"><p class="kicker">{kicker}</p>'
                f'<h1>{esc(pagina["h1"])}</h1><p class="sub">{esc(pagina["sottotitolo"])}</p>'
                f'<p class="meta">Aggiornato al {fdl(C.aggiornato)} · {minuti_lettura(corpo)}fonti in fondo alla pagina</p></div></div>')
        inner = corpo + fp + prevnext(pagina)
        toc = toc_html(inner)
        layout = hero + f'<div class="wrap page">{toc}<main id="main" class="main">{inner}</main></div>'
        main = inner
    voci = indicizza(main if home else inner, pagina, stato['gruppi'])
    contatti = ''
    tg = C.dati.get('telegram') or ''
    ct = C.dati.get('contatto') or ''
    if ok_url(tg):
        contatti += f'<li><a href="{esc(tg)}" rel="noopener">Canale Telegram</a></li>'
    if re.match(r'^[^@\s<>"\']+@[^@\s<>"\']+$', ct):
        contatti += f'<li><a href="mailto:{esc(ct)}">{esc(ct)}</a></li>'
    rep = head_meta(pagina)
    rep.update(
        NAV=nav_html(pagina.get('genitore') or pagina['id']), BODY=layout, POPOVER=''.join(stato['pop']), AGG=fdl(C.aggiornato),
        AGGISO=C.aggiornato.isoformat(), PAGINA=pagina['id'], CONTATTI=contatti, PASSA=passa(pagina),
        GC=esc(C.sito['goatcounter']), SPENTO='1' if C.sondaggi_spenti else '0', SPEGNIMENTO=C.spegnimento.isoformat(),
        REDIRECT=leggi(os.path.join(SRC, 'modelli', 'vecchi-link.js')).strip() if home else '',
        PRELOAD_SCENA='', QA=C.qa_html)
    out = base
    for k, v in rep.items():
        out = out.replace('%%' + k + '%%', v)
    if '%%' in out:
        fail('Modello base: segnaposto non risolto ' + re.search(r'%%\w+%%', out).group(0))
    return out, voci


def scrivi(out, rel, contenuto):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(contenuto)


def main():
    ap = argparse.ArgumentParser(description='Genera il sito del Faro di Como')
    ap.add_argument('--oggi', default=os.environ.get('FARO_OGGI'), help='data di generazione AAAA-MM-GG (default: oggi)')
    ap.add_argument('--out', default=ROOT, help='cartella di uscita (default: radice del repo)')
    a = ap.parse_args()
    oggi = pd(a.oggi) if a.oggi else dt.date.today()
    carica(oggi)
    base = leggi(os.path.join(SRC, 'modelli', 'base.html'))
    C.qa_html = qa_json()
    indice = []
    pagine_out = []
    for pg in C.pagine['pagine']:
        h, voci = pagina_html(pg, base)
        scrivi(a.out, pg['file'], h)
        pagine_out.append((pg['file'], len(h.encode('utf-8'))))
        indice.extend(voci)
    # i link delle risposte pronte devono portare a un punto che esiste
    ancore = {}
    for pg in C.pagine['pagine']:
        with open(os.path.join(a.out, pg['file']), encoding='utf-8') as fh:
            ancore[pg['percorso']] = set(re.findall(r'\bid="([^"]+)"', fh.read()))
    for q in C.qa['domande']:
        pth, _, anc = q['link'].partition('#')
        if pth not in ancore or (anc and anc not in ancore[pth]):
            fail(f'domande.json: il link {q["link"]} della domanda {q["id"]} non porta a nessun punto del sito')
    # indice di ricerca
    usate = sorted({i for v in indice for i in v.get('f', [])})
    remap = {g: n for n, g in enumerate(usate)}
    for v in indice:
        if 'f' in v:
            v['f'] = [remap[i] for i in v['f']]
    cerca = {'v': C.aggiornato.isoformat(), 'fonti': [[C.src[i]['t'], C.src[i]['u']] for i in usate], 'voci': indice}
    scrivi(a.out, 'cerca.json', json.dumps(cerca, ensure_ascii=False, separators=(',', ':')))
    # css e js
    css = leggi(os.path.join(ROOT, 'fonts.css')).strip() + '\n' + leggi(os.path.join(SRC, 'modelli', 'stile.css'))
    scrivi(a.out, 'stile.css', css)
    scrivi(a.out, 'faro.js', leggi(os.path.join(SRC, 'modelli', 'faro.js')))
    # 404 e reindirizzamento metodo.html
    for nome in ('404.html', 'metodo.html'):
        t = leggi(os.path.join(SRC, 'modelli', nome))
        scrivi(a.out, nome, t.replace('%%GC%%', esc(C.sito['goatcounter'])))
    # sitemap
    righe = ''.join(f'<url><loc>{C.sito["url"]}{p["percorso"]}</loc><lastmod>{C.aggiornato.isoformat()}</lastmod>'
                    f'<changefreq>{p["changefreq"]}</changefreq><priority>{p["priority"]}</priority></url>\n' for p in C.pagine['pagine'])
    scrivi(a.out, 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + righe + '</urlset>\n')
    for av in sorted(set(C.avvisi)):
        print('avviso:', av, file=sys.stderr)
    stato = 'tolti (dal ' + fdl(C.spegnimento) + ')' if C.sondaggi_spenti else 'visibili fino al ' + fdl(C.spegnimento - dt.timedelta(days=1))
    print(f'Sito generato in {a.out} · data {oggi.isoformat()} · sondaggi {stato}')
    for f, n in pagine_out:
        print(f'  {f:24} {n / 1024:6.1f} KB')
    print(f'  {"cerca.json":24} {len(json.dumps(cerca, ensure_ascii=False, separators=(",", ":")).encode()) / 1024:6.1f} KB ({len(indice)} voci)')


if __name__ == '__main__':
    try:
        main()
    except BuildError as e:
        print('ERRORE:', e, file=sys.stderr)
        sys.exit(1)
