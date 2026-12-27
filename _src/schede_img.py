#!/usr/bin/env python3
"""Genera un'immagine 1080x1350 per ogni candidato (candidati/schede/<id>.png).

Ogni immagine riporta tutte le proposte della scheda, nello stesso ordine del sito,
con lo stesso schema per tutti. Va rilanciato quando cambiano i dati dei candidati:
    python3 _src/schede_img.py
Richiede Google Chrome installato (rendering headless).
"""
import html
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, '_src')
OUT = os.path.join(ROOT, 'candidati', 'schede')
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto',
        'settembre', 'ottobre', 'novembre', 'dicembre']
SOLO = sys.argv[1:]  # es. python3 _src/schede_img.py bottone: rigenera solo quella scheda
COLORI = {'hi': ('#2f7d5b', '#fff'), 'md': ('#f2c46d', '#0f3b57'), 'lo': ('#c9544a', '#fff'), 'na': ('#4d6b7f', '#e6edf1')}

CSS = '''*{box-sizing:border-box;margin:0;padding:0}html,body{width:1080px;height:1350px}
body{background:#0f3b57;color:#e6edf1;font-family:Inter,sans-serif;padding:60px 76px 56px;display:flex;flex-direction:column}
.top{display:flex;align-items:center;gap:20px;font:600 26px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#bcd3e2}
.top img{width:58px;height:58px}.top .d{margin-left:auto;font:500 23px Inter,sans-serif;letter-spacing:0;text-transform:none;color:#93b3c7}
.k{font:700 22px Archivo,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#f2c46d;margin:44px 0 10px}
h1{font:800 84px/1 Archivo,sans-serif;color:#fff}
.area{font-size:32px;color:#bcd3e2;margin:14px 0 26px}
.chi{font-size:27px;line-height:1.35;border-left:5px solid #f2c46d;padding-left:24px;margin-bottom:30px}
.lab{font:700 21px Archivo,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#f2c46d;margin-bottom:10px}
ul{list-style:none}li{display:flex;justify-content:space-between;align-items:center;gap:24px;border-top:1px solid #24506c;line-height:1.22}
li:last-child{border-bottom:1px solid #24506c}
.b{flex:none;font:700 19px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:6px 12px;border-radius:6px}
.sint{margin-top:26px;font-size:27px;line-height:1.35;color:#fff}.sint b{color:#f2c46d}
.foot{margin-top:auto;display:flex;align-items:flex-end;justify-content:space-between;border-top:2px solid #f2c46d;padding-top:24px}
.u{font:800 42px Archivo,sans-serif;color:#fff}.p{font-size:23px;color:#bcd3e2;margin-top:6px}.s{font-size:21px;color:#93b3c7;text-align:right;line-height:1.4}'''


def esc(s):
    return html.escape(str(s), quote=True)


def testo(s):
    """Toglie i marcatori del sito ([[nota]], ((glossario))) e l'HTML."""
    import re
    s = re.sub(r'\s*\[\[[^\]]*\]\]', '', s)
    s = re.sub(r'\(\(([^)|]*)(\|[^)]*)?\)\)', r'\1', s)
    s = re.sub(r'<[^>]+>', '', s)
    return html.unescape(s).strip()


def scheda_html(c, s, n, tot, data):
    prop = s['proposte']
    fs, pad = (28, 14) if len(prop) <= 5 else (24, 10) if len(prop) <= 8 else (22, 8) if len(prop) <= 12 else (22, 6)
    # con molte proposte il nome va su una riga sola, altrimenti il fondo viene tagliato
    nome = esc(s['nome']) if len(prop) > 10 else esc(s['nome']).replace(' ', '<br>', 1)
    righe = ''.join(
        f'<li style="font-size:{fs}px;padding:{pad}px 0"><span>{esc(testo(p["testo"]))}</span>'
        f'<span class="b" style="background:{COLORI[p["livello"]][0]};color:{COLORI[p["livello"]][1]}">{esc(p["giudizio"])}</span></li>'
        for p in prop)
    lab = f'{testo(s["titolo_proposte"])} · {s["colonne"][1].lower()}'
    fonts = 'file://' + os.path.join(ROOT, 'fonts.css')
    faro = 'file://' + os.path.join(ROOT, 'favicon.svg')
    return (f'<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><link rel="stylesheet" href="{fonts}"><style>{CSS}</style></head><body>'
            f'<div class="top"><img src="{faro}" alt="">Il Faro di Como<span class="d">Como 2027 · scheda {n} di {tot} · {data}</span></div>'
            f'<p class="k">Candidato sindaco</p><h1>{nome}</h1>'
            f'<p class="area">{esc(testo(c["area"]))}</p><p class="chi">{esc(testo(c["chi"]))}</p>'
            f'<p class="lab">{esc(lab)}</p><ul>{righe}</ul>'
            f'<p class="sint"><b>In sintesi:</b> {esc(testo(s["sintesi"]))}</p>'
            '<div class="foot"><div><div class="u">farodicomo.it</div><div class="p">Le schede di tutti i candidati, con le fonti.</div></div>'
            '<div class="s">Osservatorio indipendente.<br>Passalo a chi vota a Como.</div></div></body></html>')


def main():
    with open(os.path.join(SRC, 'dati', 'candidati.json'), encoding='utf-8') as f:
        cand = [c for c in json.load(f)['candidati'] if c.get('scheda')]
    with open(os.path.join(ROOT, 'dati.json'), encoding='utf-8') as f:
        agg = json.load(f).get('aggiornato', '')
    y, m, d = (int(x) for x in agg.split('-'))
    data = f'{d} {MESI[m - 1][:3]} {y}'
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for n, c in enumerate(cand, 1):
            if SOLO and c['id'] not in SOLO:
                continue
            src = os.path.join(tmp, c['id'] + '.html')
            with open(src, 'w', encoding='utf-8') as f:
                f.write(scheda_html(c, c['scheda'], n, len(cand), data))
            png = os.path.join(OUT, c['id'] + '.png')
            subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                            '--window-size=1080,1350', f'--screenshot={png}', 'file://' + src],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print('  ', os.path.relpath(png, ROOT), f'{os.path.getsize(png) / 1024:.0f} KB')


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print('ERRORE:', e, file=sys.stderr)
        sys.exit(1)
