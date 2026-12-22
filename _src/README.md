# Sorgenti del sito

Il sito pubblicato (pagine `index.html`, `candidati/`, `temi/`, `conti/`, `voto/`, `progetto/`, `cerca.json`, `stile.css`, `faro.js`, `sitemap.xml`, `404.html`, `metodo.html`) è **generato**: non va modificato a mano. Si modificano i file qui dentro.

- `dati/*.json`: candidati e schede, matrice "chi dice cosa", calendario e decisioni, edifici, conti, sondaggi, glossario, fonti, pagine (titoli, descrizioni, menu).
- `testi/*.html`: i testi delle pagine. Segnaposto `{{componente}}` per le parti generate dai dati.
- `modelli/`: modello di pagina (`base.html`), stile, script, illustrazione, 404 e reindirizzamento.
- `../dati.json` (alla radice): novità della settimana, data del voto, corsa dei candidati. Lo aggiorna la routine del lunedì; il build lo legge.

Marcatori nei testi e nei dati:

- `[[parte-dell-url]]` o `[[a|b]]`: nota fonte. Cerca la prima fonte di `dati/fonti.json` il cui URL contiene il testo. `[[!a|b]]` mostra un solo pulsante "fonti".
- `((termine))` o `((testo visibile|termine))`: parola del glossario (`dati/glossario.json`), con definizione a comparsa.
- `data-sondaggio` su un elemento: cifre di sondaggio. Dal quindicesimo giorno prima del voto (data_voto meno 15 giorni; senza data, dal 31 marzo 2027) il build le toglie.

## Come si aggiorna

1. Modifica i dati o i testi (oppure `dati.json` alla radice).
2. Rigenera: `python3 _src/build.py` (solo Python 3, nessuna dipendenza). Il build si ferma con un errore se un JSON è malformato, se una nota non trova la fonte o se un termine non è nel glossario.
3. Controlla in locale: `python3 -m http.server 8766 --bind 127.0.0.1` dalla radice e apri http://127.0.0.1:8766/
4. Commit di sorgenti e file generati insieme.

Opzioni: `--oggi AAAA-MM-GG` simula la data di generazione (utile per provare il divieto sui sondaggi), `--out CARTELLA` scrive altrove.

Altre immagini: `python3 _src/fine2026_img.py` genera `immagini/como-fine-2026.png` (sezione "Como a fine 2026 in 10 numeri" in home, dati in `dati/fine2026.json`).
