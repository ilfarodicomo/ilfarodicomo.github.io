#!/usr/bin/env python3
"""Genera le tavole per tema: temi/<id>/tavola.png (1080x1350) e temi/<id>/anteprima.png (1200x630).

I testi vengono da _src/dati/tavole.json. Va rilanciato quando cambiano:
    python3 _src/tavole_img.py
Richiede Google Chrome installato (rendering headless).
"""
import json
import os
import subprocess
import sys
import tempfile

from schede_img import CHROME, MESI, ROOT, SRC, esc

CSS = '''*{box-sizing:border-box;margin:0;padding:0}
body{background:#0f3b57;color:#e6edf1;font-family:Inter,sans-serif;display:flex;flex-direction:column}
.top{display:flex;align-items:center;gap:18px;font:600 26px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#bcd3e2}
.top img{width:54px;height:54px}.top .d{margin-left:auto;font:500 23px Inter,sans-serif;letter-spacing:0;text-transform:none;color:#93b3c7}
h1{font:800 68px/1.02 Archivo,sans-serif;color:#fff}h1 span{color:#f2c46d}'''
TAV = '''html,body{width:1080px;height:1350px}body{padding:48px 60px 44px}h1{margin:30px 0 24px}
.r{display:grid;grid-template-columns:232px 1fr;gap:24px;flex:1;align-items:center;border-top:1px solid #24506c}
.n{font:800 32px/1.1 Archivo,sans-serif;color:#fff}.u{display:block;font:500 20px/1.25 Inter,sans-serif;color:#93b3c7;margin-top:6px}
.t{font-size:28px;line-height:1.3}
.foot{display:flex;align-items:flex-end;justify-content:space-between;border-top:2px solid #f2c46d;padding-top:20px}
.w{font:800 36px Archivo,sans-serif;color:#fff}.s{font-size:21px;color:#93b3c7;text-align:right;line-height:1.4}'''
ANT = '''html,body{width:1200px;height:630px}body{padding:56px 68px}h1{font-size:92px;margin:auto 0 26px}
.nomi{font-size:33px;color:#bcd3e2;line-height:1.4;margin-bottom:auto}.w{font:800 38px Archivo,sans-serif;color:#fff;border-top:2px solid #f2c46d;padding-top:22px}'''


def pagina(css, corpo):
    return (f'<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><link rel="stylesheet" href="file://{ROOT}/fonts.css">'
            f'<style>{CSS}{css}</style></head><body>{corpo}</body></html>')


def scatta(h, w, a, png):
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'p.html')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(h)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                        f'--window-size={w},{a}', f'--screenshot={png}', 'file://' + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('  ', os.path.relpath(png, ROOT), f'{os.path.getsize(png) / 1024:.0f} KB')


def main():
    with open(os.path.join(SRC, 'dati', 'tavole.json'), encoding='utf-8') as f:
        tavole = json.load(f)
    for k, t in tavole.items():
        y, m, d = (int(x) for x in t['aggiornata'].split('-'))
        data = f'{d} {MESI[m - 1][:3]} {y}'
        out = os.path.join(ROOT, 'temi', k)
        os.makedirs(out, exist_ok=True)
        top = f'<div class="top"><img src="file://{ROOT}/favicon.svg" alt="">Il Faro di Como<span class="d">Como 2027 · {data}</span></div>'
        h1 = f'<h1>{esc(t["titolo"])}<br><span>{esc(t["occhiello"])}</span></h1>'
        righe = ''.join(f'<div class="r"><div class="n">{esc(r["nome"])}<span class="u">{esc(r["ruolo"])}</span></div>'
                        f'<div class="t">{esc(r["breve"])}</div></div>' for r in t['righe'])
        scatta(pagina(TAV, top + h1 + righe + f'<div class="foot"><div class="w">farodicomo.it/temi/{k}</div>'
                      '<div class="s">In ordine alfabetico.<br>Tutte le fonti sul sito.</div></div>'), 1080, 1350, os.path.join(out, 'tavola.png'))
        nomi = ' · '.join(esc(r['nome']) for r in t['righe'] if not r.get('attesa'))
        scatta(pagina(ANT, top + h1 + f'<p class="nomi">{nomi}</p><p class="w">farodicomo.it</p>'), 1200, 630, os.path.join(out, 'anteprima.png'))


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print('ERRORE:', e, file=sys.stderr)
        sys.exit(1)
