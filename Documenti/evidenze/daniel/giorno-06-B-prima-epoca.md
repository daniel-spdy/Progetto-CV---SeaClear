# Giorno 6 di Daniel: collegamento e avvio di B Enhanced

## Integrazione e collaudo

`scripts/run_baseline.py` accetta ora `--method B_ENHANCED`; senza l'opzione
resta A RAW. B usa lo stesso `train_raw`, modello, loss, optimizer, regola del
migliore, griglia delle soglie ed export di A. Il nome storico `train_raw`
identifica la funzione condivisa; la vista dipende dal dataset passato.
I moduli `baseline.py`, `model.py`, `train.py`, `data.py`, `predict.py` ed
`evaluate.py` e la configurazione comune del giorno 3 non sono stati modificati.

B avvolge entrambi i dataset in `EnhancedDataset`: la stessa correzione è
applicata in training, validation, ricerca soglia e inferenza. Il comando
controlla ricetta e codice rispetto all'evidenza congelata e rifiuta modifiche.
La configurazione effettiva comprende ricetta e hash di riferimento; l'hash
grezzo locale è conservato separatamente per distinguere conversioni LF/CRLF.
Nella corsa reale i campi comuni devono coincidere esattamente con A finale,
compresi dati, maschere, inizializzazione, seed e budget.

Il [collaudo sintetico](giorno-06-B-verifica-sintetica.json), eseguito con
`scripts/check_enhanced_training.py`, verifica training continuo e ripreso
in processi distinti: ultimo e migliore identici, inclusi Adam e stati casuali.
Provati migliore mancante ricostruito, batch senza pixel validi saltati,
tre NPY/PNG riprodotti identici e rifiuto di ricetta cambiata, checkpoint
del metodo sbagliato e sovrascrittura. Verificata anche A RAW con la stessa
configurazione comune. Soli PNG artificiali per questi aggiornamenti.

## Prima epoca reale

Corsa `outputs/B-enhanced-p12-cpu-v1-seed42/`, configurazione comune a
20 epoche e arresto a fine epoca 1. Verificati 100 aggiornamenti Adam,
200 ID Bistrina distinti senza salti, loss finite, encoder e buffer invariati,
decoder aggiornato e 50 NPY float32 256×256 con 50 maschere Slano esportate.
Il checkpoint migliore è ancora l'epoca 1, con soglia 0,5; nessuna ricerca
di soglia prima del completamento delle 20 epoche.

IoU preliminare Slano 0,93245002, Dice 0,96504438,
TP 8.397.063, FP 555.480, FN 52.833, TN 4.377. Supporto valido invariato.
Non è il risultato finale né una base per cambiare iperparametri.
Prima epoca CPU 63,853245 s, inclusi validation 15,282574 s e
scritture; preflight iniziale ed export finale esclusi da questo tempo.
[Evidenza della prima epoca](giorno-06-B-prima-epoca.json).

Base Git `1399d79`, con modifiche locali non ancora committate. Copie e hash
dei sorgenti effettivi, configurazione, versione Python, dipendenze, comando
e stato della working tree sono conservati prima del primo aggiornamento.
I file `launch-*.json` distinguono avvio e ripresa. Le consegne originali
di A e della validazione cromatica restano immutate; i loro sorgenti sono
fotografie storiche, mentre l'entry point attuale supporta entrambi i metodi.

Questa è una nuova corsa reale: totale 4/6, due ancora disponibili.
La continuazione usa lo stesso identificativo e non aggiunge addestramenti.

## Comandi eseguiti

Con integrazione `requirements-enhancement.txt` installata e dati verificati:

```powershell
.\.venv\Scripts\python.exe scripts/check_enhanced_training.py --output outputs/giorno-06-B-sintetico
.\.venv\Scripts\python.exe scripts/run_baseline.py --method B_ENHANCED --train --data-root outputs/sviluppo-ricevuto --output outputs/B-enhanced-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --stop-after-epoch 1
.\.venv\Scripts\python.exe scripts/run_baseline.py --method B_ENHANCED --train --data-root outputs/sviluppo-ricevuto --output outputs/B-enhanced-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --resume outputs/B-enhanced-p12-cpu-v1-seed42/checkpoint_last.pt
```

L'ultimo comando prosegue dalle epoche 2–20 con configurazione invariata.
Non avviare B da zero. Durante la ripresa i checkpoint correnti vengono
aggiornati; questa evidenza conserva configurazione e hash osservati all'epoca 1.
Completamento, soglia finale, nuova inferenza e confronto A/B saranno
documentati separatamente al giorno 7. Lokrum resta chiuso.
