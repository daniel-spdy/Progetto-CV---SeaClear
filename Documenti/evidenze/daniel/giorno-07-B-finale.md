# Giorno 7 di Daniel: B completata e confronto A/B su Slano

## Corsa, selezione e riproducibilità

Completata `B-enhanced-p12-cpu-v1-seed42`: 20 epoche e 2.000 aggiornamenti
Adam. La [prima epoca](giorno-06-B-prima-epoca.md) è stata verificata prima
della ripresa delle epoche 2–20. Un solo nuovo addestramento, totale progetto
4/6; restano due corse. Controlli sintetici, inferenze e ricalcoli non aggiungono
addestramenti. Nessuna apertura di Lokrum.

Il migliore secondo IoU Slano a soglia 0,5 è l'epoca **1**, IoU 0,93245002.
Le 20 epoche sono state comunque eseguite con la configurazione fissata:
la regola di selezione può scegliere epoche diverse per A e B.
Dopo il completamento la stessa griglia di A seleziona per B la soglia **0,45**.
Il migliore contiene quindi i pesi dell'epoca 1; l'ultimo conserva epoca 20,
Adam, stati casuali, cronologia e copia dello stato migliore.

SHA-256 del migliore:
`110bc01a87b75ef54007127cac436a8f88ddb829c2d50d1687dd1a3896afaf54`.
La ricetta WB + CLAHE è quella [congelata al giorno 6](giorno-06-enhancement.md),
senza variazioni durante la corsa. Base Git `1399d79`, con modifiche locali
non ancora committate: ogni invocazione conserva comando, Python, stato della
working tree, copie e hash dei sorgenti effettivi. La consegna include tali
fotografie, senza attribuire al commit di base modifiche che non contiene.

## Confronto controllato sullo sviluppo

| Misura | A RAW | B Enhanced |
| --- | ---: | ---: |
| Epoca selezionata | 6 | 1 |
| Soglia operativa | 0,45 | 0,45 |
| IoU rifiuti | 0,93898126 | 0,93786100 |
| Dice | 0,96853052 | 0,96793424 |
| Precision | 0,94264395 | 0,93786100 |
| Recall | 0,99587900 | 1,00000000 |
| TP | 8.415.074 | 8.449.896 |
| FP | 512.023 | 559.857 |
| FN | 34.822 | 0 |
| TN | 47.834 | 0 |
| Falsi positivi bio | 91,456% | 100,000% |
| Supporto bio | 559.857 | 559.857 |
| Falsi positivi robot | Indefinito | Indefinito |
| Supporto robot | 0 | 0 |

Stessi 9.009.753 pixel validi annotati. B perde **0,112026 punti percentuali
di IoU** e coincide con il riferimento tutto rifiuto su quel supporto.
Il 99,999974% dei pixel delle immagini intere è predetto come rifiuto.
Il recall perfetto non indica una buona separazione: B non recupera alcun
vero negativo annotato. Ispezionati i pannelli `seaclear_04371` e
`seaclear_03924`, coerenti con questa estensione quasi completa del foreground.

Il valutatore di Emilio conferma IoU 0,91208846 sui 36 frame Bluerobotics HD
e 1,0 sui 14 Paralenz. Nei frame Paralenz tutti i pixel validi sono rifiuti:
il valore perfetto non misura la capacità di respingere negativi.
Recall medio e mediano per istanza valgono 1 in tutte le fasce; le IoU dei
frame con una sola fascia sono 0,62888684, 0,68449882 e 1,0 per piccola,
media e grande, con gli stessi 7/6/2 frame di A.

Questo è un risultato negativo del confronto sul singolo seed e sullo
sviluppo Slano. Non dimostra che la correzione peggiori sempre, né costituisce
un risultato sul test. Non sono state cercate altre ricette dopo averlo osservato.

[Tabella A/B](giorno-07-confronto-AB.csv) ·
[Verifica della comparabilità](giorno-07-confronto-AB.json) ·
[Telecamere e gruppo](giorno-07-B-domini.csv) ·
[Dimensioni](giorno-07-B-dimensioni.csv) ·
[Rapporto del valutatore di Emilio](giorno-07-B-domini.json).

## Verifiche e costi effettivi

L'[evidenza finale](giorno-07-B-finale.json) verifica Adam al passo 2.000,
encoder e buffer invariati, stessa configurazione della prima epoca,
regola del migliore e della soglia. Nuova inferenza B in un processo distinto:
50 NPY e 50 PNG identici byte per byte; conteggi ricalcolati indipendentemente
sia a soglia 0,5 sia a 0,45 e coerenti con validation e valutatore condiviso.

Il controllo A/B verifica stessi ID e supporti positivi/negativi per ogni
immagine, stessi dati, inizializzazione, loss, ciclo, geometria e ordine di
tutti i campioni nelle 20 epoche. I soli parametri aggiuntivi di B descrivono
la ricetta Enhanced. `run_baseline.py` è stato esteso; i moduli scientifici
condivisi e la configurazione del giorno 3 sono rimasti identici a quelli di A.
Una nuova inferenza di A con il launcher aggiornato ha riprodotto tutti i
50 NPY/PNG originali. [Verifiche aggiuntive](giorno-07-B-verifiche-finali.json).

| Tempo CPU misurato | A RAW | B Enhanced |
| --- | ---: | ---: |
| Somma delle 20 epoche, con validation e salvataggi | 1.071,554865 s | 1.268,243987 s |
| Di cui validation | 305,770842 s | 305,308749 s |
| Somma invocazioni, con ricerca soglia ed export | 1.160,073582 s | 1.333,045699 s |
| Export finale, incluso caricamento dei batch | 9,564340 s | 11,791252 s |

Sono esclusi i preflight iniziali. Due thread Torch, due thread OpenCV per B,
stessa CPU locale e sessioni diverse. I tempi delle epoche includono I/O e
correzione; `compute_seconds` nei log riguarda solo il calcolo dopo il caricamento.
Il lettore Enhanced rilegge l'RGB: anche questo costo è incluso in B.
Queste misure descrivono l'implementazione attuale; non sono stime per GPU.
CSV per epoca in `curve-epoche.csv` della corsa e dello ZIP;
[tabella dei tempi](giorno-07-tempi-AB.csv).

## Prova tecnica delle due viste

Eseguito `scripts/check_two_views.py` sulle sole fixture artificiali del
collaudo B, usando l'inizializzazione comune non addestrata. Verificati
allineamento RAW/Enhanced, batch alternato `[2,3,256,256]`, stessa rete,
due mappe `[2,256,256]` ed export nel contratto condiviso. Pesi e buffer
invariati, zero aggiornamenti. [Evidenza](giorno-07-due-viste-sintetico.json).
Questo completa la prova tecnica prevista al giorno 7: **C non è attivata**,
non esistono risultati di C e la decisione resta al checkpoint del giorno 8.

## Consegna a Emilio e comandi di verifica

`outputs/consegna-emilio-B-enhanced-finale.zip` e SHA-256 adiacente sono ammessi
in Git. La [ricevuta](giorno-07-B-consegna.json) conserva hash, dimensione e
numero di file controllati. Include ultimo/migliore, inizializzazione comune,
config effettiva e ricetta, log, curve, sorgenti, indice alla radice, 50 NPY,
50 PNG, 50 pannelli, metriche, tabelle per domini/dimensioni, confronto A/B,
rapporti delle verifiche e fixture tecniche. Le consegne di A restano invariate.

Emilio può estrarre in `outputs/B-enhanced-finale-ricevuta/`, verificare
`receipt.json` e utilizzare il proprio percorso del pacchetto di sviluppo.
Servono il codice aggiornato del repository e l'inizializzazione comune in
`outputs/day3-candidate-cpu/`; se manca, ripristinare i due file da
`initialization/` dello ZIP, dopo la verifica della ricevuta.
Per la nuova inferenza serve anche l'integrazione `requirements-enhancement.txt`.
Non rilanciare il training per verificare la consegna.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-enhancement.txt
.\.venv\Scripts\python.exe scripts/run_baseline.py --method B_ENHANCED --data-root outputs/sviluppo-ricevuto --predict-from outputs/B-enhanced-finale-ricevuta/checkpoint_best.pt --output outputs/verifica-emilio-B-inferenza
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/sviluppo-ricevuto --predictions-index outputs/B-enhanced-finale-ricevuta/index.csv --output outputs/verifica-emilio-B-metriche --size 256 --threshold 0.45
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto evaluate --method B_ENHANCED --threshold 0.45 --predictions-index outputs/B-enhanced-finale-ricevuta/index.csv --output outputs/verifica-emilio-B-domini
```

Usare destinazioni nuove. Il solo ricalcolo delle metriche non richiede Torch
o OpenCV. Per i controlli locali sulla corsa completa:

```powershell
.\.venv\Scripts\python.exe scripts/check_raw_final.py --run outputs/B-enhanced-p12-cpu-v1-seed42
.\.venv\Scripts\python.exe scripts/check_ab_comparability.py --output outputs/confronto-A-B-slano-nuovo
.\.venv\Scripts\python.exe scripts/check_two_views.py --output outputs/verifica-due-viste-nuova
```

La confezione usa `scripts/package_raw_epoch.py --method B_ENHANCED --stage finale
--run outputs/B-enhanced-p12-cpu-v1-seed42` su una destinazione nuova.
Le quattro attività di Daniel del giorno 7 sono verificate. Restano ricezione
e revisione di Emilio, incrocio delle predizioni nella sua copia e analisi
degli errori/galleria; le verifiche congiunte dei giorni 6 e 7 restano da attestare.
