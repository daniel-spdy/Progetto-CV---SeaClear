# Inferenza scientifica sui cento Lokrum

Verificati i commit di Emilio `65abc89` e `c01b558`. Il primo chiude il
controllo incrociato Slano e registra la campagna; il secondo condivide lo
ZIP RGB originale. La base Git di questo incremento è `c01b558`, con nuovi
sorgenti nella copia di lavoro conservati nelle consegne. Le scelte scientifiche
restano quelle del commit `06e80f7`: nessuna modifica ai 28 file congelati,
ai tre migliori checkpoint, alle cinque soglie o alla ricetta Enhanced.

## Ricezione e prerequisiti

Ricevuto `outputs/p12-cpu-v1-final-v1-lokrum/ingressi-rgb-lokrum.zip`,
32.623.104 byte, SHA-256
`757816ab7bca43475283eec80a2f3ffce77d53f7972e34ff3d1d8448425eb16a`.
CRC, 102 hash interni, cento ID e ordine coincidono con la consegna e il
manifest congelato. L'archivio contiene RGB e metadati, senza maschere o COCO.
[Ricezione](giorno-11-ricezione-lokrum.json).

Prima dell'inferenza è stato salvato il [registro di Daniel](giorno-11-accesso-inferenza-lokrum.json),
collegato all'accesso di Emilio e alla sua verifica pulita su Slano. È la
stessa campagna `p12-cpu-v1-final-v1-lokrum`, non una nuova selezione sperimentale.
L'inferenza usa solo RGB: il pacchetto di valutazione rimane a Emilio.

## Collaudo prima del test

Il percorso di sviluppo originale mantiene il rifiuto di Lokrum. Il nuovo
lettore di campagna riusa esattamente `RGBDataset.__getitem__` congelato,
con un controllo separato dei cento ID autorizzati. Restano gli stessi
preprocessing, forward ed export A/B/C. La CLI non accetta opzioni di training,
nuove soglie o nuovi iperparametri.

Prima di usare Lokrum è stata eseguita la nuova pipeline sui 50 Slano:
250 NPY e 250 PNG identici byte per byte al replay ufficiale. Schema del
rapporto e cinque indici accettati dalle funzioni del valutatore finale
di Emilio. [Collaudo](giorno-11-pipeline-finale-collaudo.json).

Il test richiede quel collaudo con gli stessi hash di codice. Verificate
anche guardie contro split errato, uso del lettore di sviluppo sul test e
sovrascrittura dell'export ufficiale. [Controlli](giorno-11-lokrum-guardie.json).

## Prima inferenza ufficiale

Riferimento locale:
`outputs/p12-cpu-v1-final-v1-lokrum-inferenza/predictions/`.
Il rapporto alla radice e le cartelle A_RAW, B_ENHANCED, C_RAW, C_ENHANCED,
C_MEAN corrispondono al contratto richiesto da Emilio. Ogni cartella contiene
100 righe di indice, 100 probabilità NPY float32 256×256 e 100 PNG L 0/1
alla risoluzione originale. Le soglie sono 0,45 / 0,45 / 0,50 / 0,30 / 0,45.

Verificate tutte le 500 probabilità e maschere: geometria, ID, valori finiti,
intervallo [0,1], ricostruzione dalla soglia e media float32 di C prima della
riproiezione. [Verifica dell'export](giorno-11-lokrum-predizioni-verifica.json).
Le immagini e le maschere di riferimento di test non sono state usate per
misurare qualità, scegliere parametri o selezionare un checkpoint.

CPU effettiva: Intel64 Family 6 Model 204 Stepping 2, GenuineIntel; due thread,
batch 2, seed 42, lato 256 e float32. I tempi osservati sono:

| Modello | Secondi |
|---|---:|
| A RAW | 12,012819 |
| B Enhanced | 37,105533 |
| C condiviso, due forward | 49,233166 |
| Totale, inclusi carico e controlli dei pesi | 100,457507 |

Per modello il tempo comprende lettura batch, preprocessing, forward ed
export; esclude costruzione e verifica iniziale del modello. Il totale
esclude la ricezione ZIP e la verifica indipendente successiva. Versioni,
hardware e impronta del rapporto sono nel [registro dei tempi](giorno-12-lokrum-integrita-e-tempi.json).
Non sono stati eseguiti stress test, esclusi dal perimetro congelato.

## Riproduzione e Colab

`notebooks/seaclear_lokrum.ipynb` riproduce la stessa campagna e confronta
le uscite con la prima inferenza ufficiale. Il notebook è stato eseguito
interamente in un kernel CPU nuovo: 500 NPY e PNG identici. Verificati anche
1.651 file persistenti e copia di ripristino; non è stata rilanciata un'altra
inferenza dalla copia ripristinata. [Prova](giorno-11-lokrum-notebook-verifica.json).
Il riferimento ufficiale non viene sovrascritto.

La nuova esecuzione CPU Colab è completata e verificata:
[esito e archivio integrale](giorno-11-lokrum-colab-esito.md). Le istruzioni
seguenti restano valide per una riproduzione della stessa campagna:

1. Aprire `notebooks/seaclear_lokrum.ipynb` in un runtime nuovo.
2. Lasciare `DEVICE_REQUEST = "cpu"` e il percorso di sessione precedente vuoto.
3. Eseguire tutte le celle e caricare insieme
   `outputs/colab/avvio-lokrum-ABC.zip` e il relativo `.zip.sha256`.
4. Conservare output finale, cartella Drive, ZIP e SHA del nuovo ID
   `lokrum-replay-...`. Non si tratta di un altro training o di una nuova
   scelta di modello: la campagna e le soglie restano identiche.

Su CPU Windows con le versioni di riferimento il confronto è esatto; su
altro runtime usa la tolleranza 1e-4 già fissata. Eventuali differenze
restano separate dall'export scientifico consegnato a Emilio. Per riprendere
da Drive usare il percorso della nuova sessione Lokrum. Il vecchio pacchetto
Slano non viene riutilizzato come insieme di test.

## File da condividere con Emilio

Gli ZIP interi sono conservati localmente; Git condivide parti `.partNNN`,
manifest `.parts.json` e SHA, che ricostruiscono gli stessi byte. Il manifesto
di consegna registra le impronte di entrambi gli archivi.

```powershell
python scripts/colab_archive_parts.py restore outputs/consegna-emilio-lokrum.zip.parts.json
python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
```

`outputs/consegna-emilio-lokrum.zip` contiene l'export ufficiale alla radice,
codice e provenienza. Dopo aver verificato SHA e `receipt.json`, estrarlo in
una cartella nuova. Emilio può usare il comando della propria guida del
giorno 12 con `--predictions` rivolto a quella radice, senza cambiare formati
o rinominare i metodi. La valutazione finale e le figure spettano a lui.

Il pacchetto di avvio Colab contiene pesi, codice, RGB e probabilità della
prima inferenza come riferimenti per la sola riproduzione, non ground truth.
I pacchetti sono autonomi dalle cartelle di training del computer di Daniel.

## Provenienza e ripetizione controllata

Il comando storico della prima inferenza è:

```powershell
.\.venv\Scripts\python.exe outputs/p12-cpu-v1-final-v1-lokrum-inferenza/code/scripts/run_campaign.py --workspace outputs/p12-cpu-v1-final-v1-lokrum-inferenza --output outputs/p12-cpu-v1-final-v1-lokrum-inferenza/predictions --split test
```

La destinazione esiste ed è protetta da sovrascrittura. Per una riproduzione
usare il notebook e una cartella nuova della stessa campagna; conservare
gli eventuali output parziali in caso di interruzione. Nessuna osservazione
del test autorizza a modificare configurazione o soglie.

Budget aggiuntivo zero, totale 5/6. Completate predizioni di Daniel e verifiche
di integrità/tempi; restano metriche, Q3, denominatori e revisione visiva finale
di Emilio. In questa consegna non vengono dichiarati risultati di qualità Lokrum.

Aggiornamento Colab: 1.652 file verificati, 500 confronti numerici PASSED,
scarto massimo 8,702278137207031e-6 e 11 pixel diversi entro la banda
ammessa. Nessun riferimento locale sovrascritto e nessuna metrica di
qualità test calcolata da Daniel. Il replay completo è condiviso in quattro
parti con SHA originale in outputs/colab/. Le consegne create prima di
questo esito conservano il proprio snapshot e le ricevute originali.
