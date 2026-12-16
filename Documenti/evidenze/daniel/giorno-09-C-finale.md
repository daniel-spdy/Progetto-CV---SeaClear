# Giorno 9 di Daniel: C completata, tre viste e consegna

## Corsa e selezione

Completata `C-shared-p12-cpu-v1-seed42`: 20 epoche, 2.000 aggiornamenti
complessivi, esattamente **1.000 RAW e 1.000 Enhanced**. Stessi 200 ID per
epoca, stesso ordine di A/B, inizializzazione, loss, optimizer, geometria e
configurazione comune. Un solo modello e una sola vista per aggiornamento.
Encoder e buffer congelati; decoder aggiornato. La ripresa dalle epoche
2–20 conserva gli stati casuali, Adam e la parita dell'alternanza.

La [decisione del giorno 8](giorno-08-decisione-C.md) fissa l'architettura
gia usata da A/B e le regole prima del training. Unico migliore: **epoca 7**,
scelta dalla IoU di C-MEAN a soglia 0,5, pari a 0,93966744. Sullo stesso
checkpoint, completate tutte le epoche, la griglia comune seleziona tre soglie:
RAW 0,50, Enhanced 0,30, media 0,45. Non si scelgono tre checkpoint diversi.

SHA-256 del migliore:
`ac7a97b612d31233bd6f641a3fb6a00f40defe4a432f7b4c8d0d7a2dad785fc5`.
L'ultimo conserva epoca 20, Adam al passo 2.000, RNG e copia dei pesi migliori.
La configurazione del migliore include `selected_thresholds` con i tre valori.
La ricetta WB + CLAHE resta invariata. La media float32 riguarda le probabilita
256×256 prima di rimozione padding e riproiezione, mai logits o maschere.

## Confronto su Slano

| Metodo | Epoca | Soglia | IoU | Dice | Precision | Recall | FP bio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A RAW | 6 | 0,45 | 0,93898126 | 0,96853052 | 0,94264395 | 0,99587900 | 91,456% |
| B Enhanced | 1 | 0,45 | 0,93786100 | 0,96793424 | 0,93786100 | 1,00000000 | 100,000% |
| C RAW | 7 | 0,50 | 0,94093675 | 0,96956972 | 0,95086087 | 0,98902957 | 77,143% |
| C Enhanced | 7 | 0,30 | 0,93885495 | 0,96846332 | 0,93945242 | 0,99932307 | 97,208% |
| C media | 7 | 0,45 | 0,93991214 | 0,96902547 | 0,94746055 | 0,99159493 | 82,991% |

Stessi 50 frame e 9.009.753 pixel validi; denominatore bio 559.857.
Per robot il denominatore e zero: tasso indefinito, non zero.
[CSV con tutti i conteggi](giorno-09-confronto-ABC.csv).

C-RAW supera A di **0,195549 punti percentuali IoU**, C-MEAN di 0,093088.
La media non supera C-RAW, quindi non e dimostrato un beneficio della fusione
rispetto alla migliore vista singola. C-RAW recupera piu negativi ma perde
piu positivi di A. I falsi positivi biologici restano elevati. Il riferimento
tutto rifiuto vale 0,937861 IoU e il supporto annotato e fortemente sbilanciato.
Foreground sull'immagine intera: C-RAW 98,501%, C-Enhanced 99,825%, media 98,701%.
I pixel ignorati non entrano nelle metriche: questa copertura non equivale
a un conteggio di falsi positivi nelle aree prive di etichette.

Il criterio del checkpoint C usa la media; A/B usano la propria vista singola.
Questa differenza e prestabilita e dichiarata. Le soglie sono ottimizzate
separatamente con la stessa regola. Confronti descrittivi su un solo seed e
Slano; nessuna conclusione su Lokrum. Non introdotti altri training o ricette
per inseguire i risultati. Ispezionati i pannelli C-RAW e C-MEAN di
`seaclear_01430`: persistono predizioni molto estese sul frame.

Per ogni vista, i file `giorno-09-C_*-domini.csv`, `-dimensioni.csv` e
`-rapporto.json` nella cartella di Daniel conservano le analisi delle
funzioni di Emilio, con i nomi dei metodi C corretti e le fasce gia congelate.

## Verifiche e tempi

[Verifica finale](giorno-09-C-finale.json): stesso ordine di campionamento per
tutte le epoche, contatore 1–2.000, 1.000 passi per vista, pesi iniziali comuni,
encoder invariato, Adam, criterio del migliore e tre soglie verificati.
Nuova inferenza in un processo distinto: **150 NPY e 150 PNG identici**.
La media e verificata esattamente per ogni frame. Conteggi ricalcolati
indipendentemente a soglia 0,5 e alle soglie selezionate; coincidono con
validation e valutatori. Il callback C estende il ciclo condiviso, senza
cambiare modello, loss o ottimizzazione; il ramo RAW e verificato identico
al trainer originale precedente.

Il [collaudo iniziale](giorno-08-C-verifica-sintetica.json) conserva la prova
eseguita prima del training. Il [collaudo portabile](giorno-09-C-verifica-portabilita.json)
ricrea fixture proprie e recupera il vero trainer precedente dal codice nello
ZIP finale di B, verificato per SHA-256. Non richiede cartelle di prove private.
La versione iniziale del collaudo e conservata nello ZIP sotto `verifiche/`;
il codice ripetibile attuale e `scripts/check_shared_training.py`.
Entrambe le prove usano soltanto dati artificiali per gli aggiornamenti.

CPU locale, Torch e OpenCV a due thread. Somma delle epoche, inclusi I/O,
correzione, validation e salvataggi: **1.427,002997 s**, di cui validation
519,221085 s. Somma invocazioni con griglia ed export: **1.561,315563 s**;
preflight iniziali esclusi. La validation C include due forward e tre viste.
Riferimenti A/B in sessioni diverse sulla stessa CPU; nessuna stima per GPU.
Tempi per batch ed epoca, curva CSV e versioni sono nella consegna.
La corsa e i controlli rientrano nella riserva operativa di 90 minuti pianificata.

Base Git `af51968`, con modifiche locali non ancora committate. Copie e hash
dei sorgenti effettivi, configurazioni e comandi di avvio/ripresa sono salvati
nella corsa. Totale addestramenti **5/6**, una riserva. Tutti i controlli finali
e il collaudo portabile aggiungono zero corse. Lokrum resta chiuso.

## Consegna a Emilio

`outputs/consegna-emilio-C-shared-finale.zip` e SHA-256 adiacente sono ammessi
in Git. [Ricevuta di confezionamento](giorno-09-C-consegna.json).
Le tre cartelle `C_RAW`, `C_ENHANCED`, `C_MEAN` sono alla radice, ciascuna
con indice a due colonne, NPY float32 e maschere PNG originali. Pesi unico
migliore/ultimo, inizializzazione, sorgenti, configurazioni, report, metriche,
tabelle per domini/dimensioni, 150 pannelli e log sono inclusi.

Emilio deve estrarre in una cartella nuova, verificare `receipt.json`, usare
il codice aggiornato del repository e l'inizializzazione comune disponibile
in `outputs/day3-candidate-cpu/`. I due file necessari sono anche sotto
`initialization/` nello ZIP. Serve l'ambiente CPU con requisiti dati ed
`requirements-enhancement.txt`; la sola valutazione di predizioni gia esportate
usa l'ambiente dati e non necessita di nuovi aggiornamenti della rete.

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --method C_SHARED --data-root outputs/sviluppo-ricevuto --predict-from outputs/C-finale-ricevuta/checkpoint_best.pt --output outputs/verifica-emilio-C-inferenza
.\.venv-data\Scripts\python.exe scripts/evaluate_shared_views.py --run outputs/C-finale-ricevuta --data-root outputs/sviluppo-ricevuto --output outputs/verifica-emilio-C-metriche
```

Nel rapporto ricevuto i percorsi originali sono conservati come provenienza.
L'adattatore riconosce gli indici presenti nelle tre cartelle dello ZIP e ne
controlla l'hash nella ricevuta; non richiede la cartella privata di Daniel.
Per ricalcolare un solo indice estratto, usare `evaluate_pilot.py`
con `--predictions-index outputs/C-finale-ricevuta/C_RAW/index.csv` e soglia
0,50; analogamente C_ENHANCED a 0,30 e C_MEAN a 0,45. Per una corsa locale
l'adattatore legge gli indici dal rapporto: per usarlo con una nuova inferenza,
passare `--run outputs/verifica-emilio-C-inferenza`. Non rinominare i metodi
come A/B per farli accettare dalla CLI dei domini: l'adattatore usa le funzioni
di Emilio con i veri nomi C, senza modificarne schema o codice.

Per ripetere il collaudo da un'altra copia, con ZIP B e inizializzazione:

```powershell
.\.venv\Scripts\python.exe scripts/check_shared_training.py --output outputs/verifica-C-sintetica-nuova
```

Usare destinazioni nuove. Il controllo completo sulla corsa locale usa
`scripts/check_shared_final.py`, dopo inferenza e valutazione salvate con i
suffissi `-inferenza-finale` e `-valutazione-finale`. Non rilanciare il training
reale per verificare la consegna. Emilio deve ancora attestare ricezione,
ricalcolo e confronto delle viste nella propria copia. Affidabilita, eventuale
fusione locale deterministica e congelamento finale sono incrementi successivi;
il gate appreso resta escluso.
