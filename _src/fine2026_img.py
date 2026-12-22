#!/usr/bin/env python3
"""Genera l'immagine 1080x1350 "Como a fine 2026 in 10 numeri" (immagini/como-fine-2026.png)
dai dati di _src/dati/fine2026.json. Richiede Google Chrome (rendering headless):
    python3 _src/fine2026_img.py
"""
import html
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'immagini', 'como-fine-2026.png')
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')

CSS = '''*{box-sizing:border-box;margin:0;padding:0}html,body{width:1080px;height:1350px}
body{background:#0f3b57;color:#e6edf1;font-family:Inter,sans-serif;padding:56px 72px 52px;display:flex;flex-direction:column}
.top{display:flex;align-items:center;gap:20px;font:600 26px Archivo,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:#bcd3e2}
.top img{width:58px;height:58px}.top .d{margin-left:auto;font:500 23px Inter,sans-serif;letter-spacing:0;text-transform:none;color:#93b3c7}
.k{font:700 22px Archivo,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#f2c46d;margin:30px 0 6px}
h1{font:800 58px/1.02 Archivo,sans-serif;color:#fff;margin-bottom:22px}
ol{list-style:none}li{display:grid;grid-template-columns:40px 215px 1fr;align-items:baseline;gap:0 16px;border-top:1px solid #24506c;padding:11px 0}
li:last-child{border-bottom:1px solid #24506c}
.i{font:700 20px Archivo,sans-serif;color:#93b3c7}.n{font:800 40px/1 Archivo,sans-serif;color:#f2c46d;white-space:nowrap}
.t{font-size:22px;line-height:1.27;color:#fff}
.foot{margin-top:auto;display:flex;align-items:flex-end;justify-content:space-between;border-top:2px solid #f2c46d;padding-top:22px}
.u{font:800 42px Archivo,sans-serif;color:#fff}.p{font-size:23px;color:#bcd3e2;margin-top:6px}.s{font-size:21px;color:#93b3c7;text-align:right;line-height:1.4}'''


def main():
    with open(os.path.join(ROOT, '_src', 'dati', 'fine2026.json'), encoding='utf-8') as f:
        d = json.load(f)
    e = html.escape
    righe = ''.join(f'<li><span class="i">{i}</span><span class="n">{e(x["n"])}</span><span class="t">{e(x["t"])}</span></li>'
                    for i, x in enumerate(d['numeri'], 1))
    pagina = (f'<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><link rel="stylesheet" href="file://{ROOT}/fonts.css">'
              f'<style>{CSS}</style></head><body>'
              f'<div class="top"><img src="file://{ROOT}/favicon.svg" alt="">Il Faro di Como<span class="d">Como 2027 · dati al 22 dic 2026</span></div>'
              f'<p class="k">Fine anno</p><h1>{e(d["titolo"])}</h1><ol>{righe}</ol>'
              '<div class="foot"><div><div class="u">farodicomo.it</div><div class="p">Le fonti di ogni numero, in homepage.</div></div>'
              '<div class="s">Osservatorio indipendente.<br>Passalo a chi vota a Como.</div></div></body></html>')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'p.html')
        with open(src, 'w', encoding='utf-8') as f:
            f.write(pagina)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                        '--window-size=1080,1350', f'--screenshot={OUT}', 'file://' + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('  ', os.path.relpath(OUT, ROOT), f'{os.path.getsize(OUT) / 1024:.0f} KB')


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as e:
        print('ERRORE:', e, file=sys.stderr)
        sys.exit(1)
