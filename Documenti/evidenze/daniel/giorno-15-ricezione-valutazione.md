# Giorno 15 — ricezione dei target e ricalcolo finale di Daniel

Il 18 dicembre 2026 Daniel ha ricevuto i due file del commit
`7b404ff636aebbae59ab95abfc592068ae7acf53`: pacchetto di valutazione
Lokrum originale e checksum. Entrambi sono versionati e accessibili da
un clone del repository, con le attribuzioni conservate nello ZIP.

## Ricezione verificata

- Archivio: `outputs/p12-cpu-v1-final-v1-lokrum/pacchetto-lokrum-valutazione.zip`.
- Dimensione: 33.288.642 byte.
- SHA-256: `82315ba70c0e973a33f4fe6a01e9220cdc1e8a175eb797a8919aa782a1a60e92`.
- CRC valido e tutti i 605 hash della ricevuta corrispondenti.
- Verificati 606 file estratti, inclusa la ricevuta, e 100 ID test univoci
  di Lokrum. Destinazione: `outputs/p12-cpu-v1-final-v1-lokrum/pacchetto/`.

Le maschere originali non sono state modificate o rigenerate. Lo script
verifica percorsi e impronte prima dell'estrazione e rifiuta di sovrascrivere
una destinazione esistente diversa dal pacchetto.
[Rapporto di ricezione e confronto](giorno-15-ricezione-valutazione.json).

## Ricalcolo dalle predizioni ufficiali

Daniel ha eseguito il valutatore condiviso usando il pacchetto ricevuto
e le predizioni della prima inferenza CPU locale sui 100 Lokrum.
`globali.csv`, `domini.csv`, `dimensioni.csv`, `per-immagine.csv`,
`q3-curve.csv` e `galleria.jpg` sono identici byte per byte agli originali.
Per ripetere il confronto da checkout con terminatori diversi, lo script
normalizza CRLF→LF nei soli CSV e conserva gli hash dei byte effettivi.

La sintesi Q3 differisce soltanto nelle ultime cifre di tre average
precision, con scarto massimo 1,6654 × 10⁻¹⁶. Conteggi, soglie, curve
e tutti gli altri indicatori coincidono. Il controllo ammette soltanto
per queste AP uno scarto assoluto entro otto volte l'epsilon float64
e registra le differenze; conteggi e soglie non hanno tolleranze.

Il rapporto JSON differisce soltanto nell'impronta del sorgente del
valutatore: la copia Windows usa CRLF, quella di riferimento LF.
Normalizzando i terminatori di riga l'hash del contenuto coincide.
Non ci sono altre differenze nel rapporto. Non sono stati adattati
modelli, soglie o indicatori ai risultati del ricalcolo.

Versioni e hash dei risultati sono nel rapporto della ricezione. Gli
otto file completi rimangono in `outputs/giorno-15-lokrum-ricalcolo-daniel/`;
le tabelle ufficiali di Emilio restano il riferimento del repository.

## Riproduzione

Dalla radice del repository, con l'ambiente del progetto predisposto:

```powershell
.\.venv\Scripts\python.exe scripts/receive_evaluation.py
.\.venv\Scripts\python.exe scripts/evaluate_final_campaign.py --split test --data-root outputs/p12-cpu-v1-final-v1-lokrum/pacchetto --predictions outputs/p12-cpu-v1-final-v1-lokrum-inferenza/predictions --output outputs/giorno-15-lokrum-ricalcolo-daniel
.\.venv\Scripts\python.exe scripts/receive_evaluation.py --results outputs/giorno-15-lokrum-ricalcolo-daniel
```

Il valutatore richiede una destinazione nuova. Per ripetere sullo stesso
computer usare un suffisso diverso e passare la stessa cartella a
`--results`. In un clone dove mancano le predizioni locali, ricomporre
`outputs/consegna-emilio-lokrum.zip` dalle parti Git ed estrarlo in una
cartella nuova, usando quella radice come `--predictions`.
La [guida della consegna ufficiale](giorno-11-inferenza-lokrum.md)
descrive ricomposizione e verifica. Non serve ripetere l'inferenza.

## Stato della consegna

La ricezione e il ricalcolo nella copia di Daniel sono completati.
I target non sono più un materiale mancante: ZIP e SHA sono già in Git.
Restano la prova effettiva della demo con Emilio e Daniel e la verifica
congiunta conclusiva. L'accesso a un eventuale ambiente o account del
docente va verificato al momento dell'invio. Nessun nuovo addestramento
o inferenza, budget invariato 5/6.
