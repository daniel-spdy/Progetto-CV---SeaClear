# A RAW: prima epoca ufficiale e checkpoint del giorno 4

Il 16 dicembre 2026 Daniel ha autorizzato l'avvio di A RAW, dalla base Git
`d67f27a`, sullo ZIP originale di Emilio. Corsa
`A-raw-p12-cpu-v1-seed42`, CPU, 256 px e batch 2. La configurazione fissata
rimane di **20 epoche**: questa consegna fotografa l'arresto dopo la prima.
[Evidenza completa](giorno-04-A-prima-epoca.json).

## Esecuzione e verifiche

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --train --data-root outputs/sviluppo-ricevuto --output outputs/A-raw-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --stop-after-epoch 1
```

- 200 campioni distinti Bistrina, 100 aggiornamenti, nessun batch saltato.
- 50 campioni Slano, soglia 0,5 e conteggi nella geometria originale.
- Encoder e buffer identici all'inizializzazione ImageNet congelata; decoder
  aggiornato. Stato Adam verificato al passo 100.
- Checkpoint ultimo e migliore riletti; epoca completata 1, budget configurato
  20 epoche, stati casuali e cronologia conservati. Il migliore coincide con
  l'ultimo in questa prima epoca.
- Nuova inferenza in un processo distinto: tutte le 50 probabilità e maschere
  coincidono byte per byte, con zero aggiornamenti.
- Valutatore di Emilio eseguito sulle predizioni: coincide con la validation
  del ciclo di training. Generati 50 pannelli; esaminati anche i casi
  `seaclear_04371` e `seaclear_03924`.

La ricerca sulla griglia di soglie non è stata eseguita: avverrà solo sul
migliore dopo il completamento delle 20 epoche. Non sono stati modificati
iperparametri o durata in base al risultato preliminare. Lokrum resta chiuso.
Il testo del valutatore è stato corretto per descrivere il numero effettivo
di immagini anziché fissare «otto immagini pilota»; formato e calcoli invariati.

## Risultato preliminare su Slano

| Misura a soglia 0,5 | Valore |
|---|---:|
| TP / FP / FN / TN | 8.448.597 / 558.000 / 1.299 / 1.857 |
| Pixel annotati validi | 9.009.753 |
| IoU | 0,937910 |
| Dice | 0,967960 |
| Precision | 0,938045 |
| Recall | 0,999846 |
| Falsi positivi bio | 558.000 / 559.857, circa 99,668% |
| Falsi positivi robot | Indefiniti, supporto nullo |

Il riferimento costante «tutto rifiuto» raggiunge 0,937861 IoU sullo stesso
supporto. Il vantaggio di A dopo una sola epoca è circa **0,004914 punti
percentuali**: la previsione è quasi interamente foreground, anche nei pannelli.
L'IoU alta riflette soprattutto lo sbilanciamento dei pixel annotati e non
dimostra ancora una buona separazione dagli organismi. Il fondo non annotato
rimane escluso dalle metriche. Il risultato viene conservato senza tuning
anticipato; non è il confronto finale RAW/Enhanced.

## Tempi, pesi e riproducibilità

| Misura | Valore |
|---|---:|
| Prima epoca, caricamento batch, training, validation e salvataggio | 34,147902 s |
| Validation compresa nell'epoca | 10,159664 s |
| Salvataggio checkpoint e cronologia | 0,101081 s |
| Ciclo ed esportazione delle 50 predizioni | 40,655688 s |

Questi tempi escludono il preflight iniziale e il caricamento del modello.
Il rapporto completo conserva versioni e, se disponibile, la misura osservata
del processo Python; non è dichiarata come picco finale garantito.

La corsa locale è in `outputs/A-raw-p12-cpu-v1-seed42/`. Conserva
`checkpoint_last.pt`, `checkpoint_best.pt`, `epochs.json`, log dei batch,
rapporti delle invocazioni e snapshot dei sorgenti. `effective_config.json` e
`launch.json` sono stati esportati dopo il controllo dai parametri e dal
comando realmente eseguiti. Le predizioni sono nel percorso indicato dal report.

SHA-256 del migliore:
`b830f9286e47bd376dac4b0eaecd8871264cb0fe051433d01935db6d0ae29123`.
Questa corsa consuma un addestramento: totale progetto 3 su 6, restano 3.
Inferenza e ricalcolo non aggiungono corse. La continuazione resta A con lo
stesso identificativo, dati, inizializzazione e configurazione.

## Consegna a Emilio

Pacchetto `outputs/consegna-emilio-A-raw-ep01.zip` e SHA-256 adiacente,
ammessi nel prossimo commit. La [ricevuta](giorno-04-A-consegna.json) riporta
hash, dimensione e file verificati. Contiene pesi ultimo/migliore, stato Adam,
config effettiva, log, sorgenti, indice alla radice, 50 NPY, 50 PNG, metriche,
50 pannelli, rapporto di nuova inferenza e attribuzione. L'inizializzazione
comune è inclusa in `initialization/`; il pacchetto dati originale è già in Git.

Emilio può estrarre lo ZIP in una cartella nuova, per esempio
`outputs/A-raw-ep01-ricevuta/`, verificare `receipt.json` e ricalcolare:

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/sviluppo-ricevuto --predictions-index outputs/A-raw-ep01-ricevuta/index.csv --output outputs/verifica-emilio-A-ep01 --size 256 --threshold 0.5
```

Usare il percorso effettivo del pacchetto di sviluppo nella propria copia.
Il ricalcolo non richiede PyTorch. Per rigenerare le probabilità serve invece
l'ambiente modello, l'inizializzazione comune nei percorsi fissati e il pacchetto
dati verificato:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto --predict-from outputs/A-raw-ep01-ricevuta/checkpoint_best.pt --output outputs/verifica-inferenza-A-ep01
```

Ricezione e revisione delle nuove predizioni da parte di Emilio restano da
attestare. La verifica tecnica del giorno 4 dispone ora di dati controllati,
registro dei 40 overlay e prima epoca reale tracciata.

## Continuazione della stessa corsa

Per il successivo incremento, dopo aver conservato questa fotografia dell'epoca 1:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --train --data-root outputs/sviluppo-ricevuto --output outputs/A-raw-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --resume outputs/A-raw-p12-cpu-v1-seed42/checkpoint_last.pt
```

Questo comando prosegue dalle epoche 2–20. Non riavviare da zero e non cambiare
la configurazione per adeguarla al risultato preliminare. Il giorno 5 resta
aperto per completamento A, scelta finale del migliore ed esportazione definitiva.
