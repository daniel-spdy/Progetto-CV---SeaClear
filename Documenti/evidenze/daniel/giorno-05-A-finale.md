# Giorno 5 di Daniel: A RAW completata

## Configurazione e provenienza

Completata la stessa corsa `A-raw-p12-cpu-v1-seed42`: 20 epoche,
2.000 aggiornamenti Adam, 200 ID distinti Bistrina per epoca e 50 ID Slano
per validation. Ripresa dalle epoche 2–20 sul commit di base
`bb443af`, senza cambiare configurazione, sorgenti del modello, inizializzazione
o dati rispetto alla prima epoca. I sorgenti effettivi e i relativi hash sono
conservati nella corsa e nel pacchetto di consegna.

CPU locale, due thread, float32, batch 2, 256 px e seed 42. U-Net con encoder
MobileNetV3-small ImageNet congelato, inclusi i buffer; loss CE + Dice.
Configurazione fissata in `configs/baseline_ab_cpu.json`; fonti dei pesi,
versioni, hash di manifest e inizializzazione nei rapporti inclusi.
Nessuna apertura del test Lokrum. La ripresa aggiunge zero corse: totale 3/6.

## Selezione e risultati su Slano

La regola fissata seleziona l'epoca 6 per IoU a soglia 0,5:
IoU 0,93851112 e Dice 0,96828036. Completate tutte le epoche, la griglia
prestabilita sceglie la soglia 0,45 sullo stesso checkpoint.

| Metrica | Soglia finale 0,45 |
| --- | ---: |
| IoU rifiuti | 0,93898126 |
| Dice | 0,96853052 |
| Precision | 0,94264395 |
| Recall | 0,99587900 |
| TP / FP | 8.415.074 / 512.023 |
| FN / TN | 34.822 / 47.834 |

Metriche sui 9.009.753 pixel validi annotati, esclusi conflitti e aree non
annotate. Il riferimento tutto rifiuto ha IoU 0,93786100: il vantaggio finale
è appena 0,112026 punti percentuali. I falsi positivi bio sono
512.023/559.857 (circa 91,456%); per robot la metrica resta non definita,
con denominatore nullo. Il 99,587% dei pixel delle immagini intere è predetto
come rifiuto: la IoU elevata non dimostra una buona separazione del fondale.
Ispezionati nuovamente i pannelli `seaclear_04371` e `seaclear_03924`, coerenti
con questo limite. Nessuna modifica alle regole dopo avere osservato i risultati.
Il confronto scientifico richiede ancora B Enhanced e le analisi di Emilio.

## Verifiche e costi

L'[evidenza completa](giorno-05-A-finale.json) verifica ordine del sampler per
tutte le epoche, aggiornamenti 1–2.000 senza salti, stato Adam, encoder e buffer
invariati, scelta dell'epoca e della soglia. Una nuova inferenza in un processo
separato riproduce byte per byte tutti i 50 NPY e 50 PNG, senza aggiornamenti.
I conteggi sono ricalcolati indipendentemente dalle probabilità riproiettate
alla risoluzione originale, sia a soglia 0,5 sia a 0,45, e coincidono con
validation e valutatore condiviso.

Somma delle 20 epoche: 1.071,554865 s, inclusi validation e salvataggi;
validation 305,770842 s. Somma delle due invocazioni di training:
1.160,073582 s, inclusi ricerca soglia ed export, esclusa preparazione iniziale.
Sono misure sulla CPU effettiva, non stime per GPU. Il picco di memoria
osservato durante la ripresa è 553.488.384 byte; non è una misura garantita
del massimo finale. Dettagli per batch e per epoca nei log; curva tabulare
in `curve-epoche.csv` nella corsa e nello ZIP.

SHA-256 del migliore:
`030fde1d65e6c88e997f7b53ea6867df6139d16b87c28cc1a567b829c7ed3aa2`.
L'ultimo conserva epoca 20, Adam, stati casuali e copia dello stato migliore;
per inferenza usare il migliore dell'epoca 6.

## Comandi eseguiti e verifica

Dalla radice del repository, con ambiente modello già predisposto:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --train --data-root outputs/sviluppo-ricevuto --output outputs/A-raw-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --resume outputs/A-raw-p12-cpu-v1-seed42/checkpoint_last.pt
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto --predict-from outputs/A-raw-p12-cpu-v1-seed42/checkpoint_best.pt --output outputs/A-raw-p12-cpu-v1-seed42-inferenza-finale
.\.venv\Scripts\python.exe scripts/check_raw_final.py
```

Il primo comando è riportato come provenienza della ripresa già completata.
Non rilanciare il training per verificare le predizioni. Il controllo finale
legge anche la cartella della nuova inferenza e la valutazione finale;
non esegue aggiornamenti. Usare output nuovi per altre inferenze o valutazioni.

## Consegna a Emilio

`outputs/consegna-emilio-A-raw-finale.zip` e SHA-256 adiacente sono ammessi
in Git. La [ricevuta di confezionamento](giorno-05-A-consegna.json) conserva
hash, dimensioni ed esito del controllo di ogni file. La fotografia dell'epoca 1
resta separata e invariata.

Lo ZIP finale contiene indice condiviso alla radice, 50 probabilità float32
256×256 con padding, 50 maschere binarie alla risoluzione originale,
metriche e 50 pannelli, ultimo/migliore, configurazione, log, curve, sorgenti,
inizializzazione comune e attribuzione. I rapporti mantengono i percorsi
originali come provenienza; nel pacchetto l'indice è `index.csv`.

Emilio deve estrarre in una cartella nuova, per esempio
`outputs/A-raw-finale-ricevuta/`, verificare tutti gli hash di `receipt.json`
e usare il proprio percorso del pacchetto dati originale. Per ricalcolare:

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/sviluppo-ricevuto --predictions-index outputs/A-raw-finale-ricevuta/index.csv --output outputs/verifica-emilio-A-finale --size 256 --threshold 0.45
```

Per rigenerare le probabilità serve l'ambiente modello e l'inizializzazione
comune già ripristinata in `outputs/day3-candidate-cpu/`. Se manca, copiarvi
`initialization.pt` e `initialization.json` dalla cartella `initialization/`
dello ZIP, dopo la verifica della ricevuta. Config e revisione del giorno 3
sono nel repository condiviso.

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto --predict-from outputs/A-raw-finale-ricevuta/checkpoint_best.pt --output outputs/verifica-inferenza-A-finale
```

La consegna viene prodotta con `scripts/package_raw_epoch.py --stage finale`.
Ricezione e ricalcolo nella copia di Emilio restano da attestare. Le quattro
attività di Daniel del giorno 5 sono verificate; la verifica congiunta resta
aperta per scheda dati, tabella e figura a cura di Emilio.
