# Consegna del pilota di Daniel a Emilio

Aggiornamento del 16 dicembre 2026. Gli archivi CPU e T4 sono stati ricevuti
tramite il commit `a0ff708` e verificati nella copia di Emilio. Il ricalcolo
delle metriche e il pannello sono nella [chiusura del giorno 2](../emilio/giorno-02-chiusura.md).

Questa nota descrive i file da trasferire e come verificarli. La corsa è
`daniel-day2-pilot-002`, eseguita da zero sullo ZIP originale di Emilio dopo
l'autorizzazione di Daniel.

## Codice, configurazione e dati

- Commit di base: `fe8be6bd88dcaaf82b1d217bb0af3f0cb939287e`. Condividere anche il
  prossimo commit che contiene questo incremento: il codice eseguito era nella
  copia di lavoro e ne sono salvati hash e snapshot nel pacchetto della corsa.
- Configurazione: [pilot_train_day2.json](../../../configs/pilot_train_day2.json).
- Manifest originale: SHA-256
  `1a01cb0e7a85069eae94e86244c753445e905ddf72e6b65ab8ee5a4b6e74a7d6`.
- ZIP originale ricevuto: SHA-256
  `bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8`.
- [Evidenza completa](giorno-02-pilota-originale.json): ricezione, ambiente,
  installazione, batch reale, training, riproduzione, metriche e consegna.

## File pronti da trasferire

Archivio locale `outputs/consegna-emilio-day2-pilot-002.zip`, 14.349.696 byte.
SHA-256 `96372a334cb9645cdfa2cab0bdee399e48089c47806d285c8ad862adbbd88efb`.
Il file `.zip.sha256` adiacente riporta lo stesso hash. I 59 file della ricevuta
sono stati riletti e verificati dopo l'archiviazione. Lo ZIP e il file SHA-256
sono inclusi nelle eccezioni di `.gitignore`: aggiungerli al prossimo commit
e condividerlo con Emilio. La ricezione resta da confermare dopo il suo aggiornamento
del repository.

Estrarre lo ZIP in una cartella nuova, per esempio `outputs/predizioni-daniel/`.
Alla radice si trovano `index.csv`, `probabilities/`, `masks/`, checkpoint,
configurazione effettiva, report, log, snapshot del codice, attribuzione e ricevuta.
La sottocartella `evaluation/` contiene la valutazione eseguita da Daniel con il
codice di Emilio e gli otto pannelli. `provenance/` conserva i controlli preliminari.

- `index.csv` contiene esattamente `sample_id,probability_path`, con tutti e soli
  gli otto ID di Slano e percorsi relativi alla cartella dell'indice.
- Le probabilità sono NPY `float32`, 256 × 256 con padding.
- Le maschere sono PNG a un canale 0/1, 1080 × 1920 dopo riproiezione e soglia 0,5.
- `checkpoint_last.pt` contiene pesi dopo sei aggiornamenti, ottimizzatore e stati
  casuali. SHA-256:
  `0e5eaae6c000b2ecd2aafb98a65370760c09dccf2b19228353db94dae83ac59a`.

## Verifica di Emilio senza training

Nell'ambiente dati di Emilio, con il pacchetto originale già estratto:

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/giorno-02-pilota/pacchetto --predictions-index outputs/predizioni-daniel/index.csv --output outputs/verifica-predizioni-daniel-002 --size 256 --threshold 0.5
```

Risultati attesi sui pixel validi: TP 0, FP 0, FN 687.746, TN 48.691; IoU, Dice e
recall 0, precision `null`. Il supporto robot in Slano è assente: il suo tasso di
falsi positivi rimane `null`. Il risultato negativo è conservato senza modificare
la soglia o ripetere il training per migliorare la metrica.

Per rigenerare le probabilità dai pesi nella `.venv` di Daniel, dopo l'estrazione
del pacchetto originale in `outputs/pilota-ricevuto/`:

```powershell
.\.venv\Scripts\python.exe scripts/run_pilot.py --checkpoint outputs/predizioni-daniel/checkpoint_last.pt --output outputs/verifica-checkpoint-daniel-002
```

Questa modalità non esegue aggiornamenti. Nella verifica CPU di Daniel, tutte le
probabilità e le maschere erano identiche byte per byte dopo la ricarica in un
processo nuovo. Su hardware diverso non si richiede identità numerica assoluta.

## Limiti e conferme ancora necessarie

Pesi iniziali casuali, encoder congelato e sei passi servono alla prima verifica
tecnica; questo non è l'addestramento della baseline definitiva. Le maschere
predette sono vuote alla soglia iniziale, senza ottimizzazione su Slano. Il
supporto del pilota comprende solo pixel annotati non ambigui e non permette
conclusioni sulla segmentazione dell'intero fondale.

Il budget complessivo registra due corse su sei. La ripetizione
dell'inferenza non aggiunge corse. Ricezione di Emilio, sua verifica e discussione
congiunta del pannello restano da attestare. La ricarica dei pesi dimostra l'inferenza, non ancora la ripresa
dell'ottimizzatore prevista al giorno 3.

## Evidenza aggiuntiva Colab T4

Il profilo reale è completato e verificato nella
[evidenza GPU](giorno-02-colab-t4.json). Il relativo archivio è separato dalla
consegna CPU, che resta invariata:

- `outputs/colab/day2-colab-profile-20261214T215628Z-b0432d47.zip`, 13.835.586 byte.
- SHA-256 `807964d29b091440748c42bcf75205c5119b3a7cba497386f0e5e3083db7de7a`;
  file `.zip.sha256` adiacente. Entrambi sono ammessi da `.gitignore` per il
  prossimo commit. La ricezione da parte di Emilio resta da confermare.

L'archivio conserva 51 file verificati: sorgenti, log, versioni, checkpoint
ricopiato e riletto, probabilità, maschere, metriche e pannelli. Dopo l'estrazione
in una cartella nuova, le predizioni GPU si trovano in `profile/index.csv` e
le metriche in `evaluation/metriche.json`. Per verificarle usare il comando
di valutazione precedente con l'indice GPU e una destinazione nuova.

T4 effettivamente usata (`cuda:0`), 256 px, batch 2: media forward/loss/backward
0,045325 s dopo due batch iniziali, senza `Adam.step`. Non è un addestramento GPU
completo. Tutti i pesi e buffer sono invariati; metriche e maschere coincidono
con CPU. Massimo scarto assoluto delle probabilità rispetto a CPU:
`8,940697e-8`. Non serve sostituire la consegna CPU con queste predizioni.

## Ripetere la prova Colab dalla cartella condivisa

L'intera cartella `outputs/colab/` è ammessa da `.gitignore` per il prossimo
commit: contiene il pacchetto di avvio del giorno 2 con SHA-256, l'archivio
originale del giorno 1 e il risultato T4 del giorno 2 con SHA-256.

Dopo aver aggiornato il repository, Emilio può aprire in Colab il notebook
aggiornato `notebooks/seaclear_pilota_colab.ipynb`, selezionare un runtime GPU
e caricare insieme `outputs/colab/avvio-giorno02.zip` e il suo `.zip.sha256`.
Eseguire le cinque celle in ordine, come nella guida comune. Usare il notebook
del repository: quello incorporato nel pacchetto precede la correzione dei
nomi rinominati dall'upload. Il pacchetto conserva lo snapshot di Daniel e il
profilo lo identifica come responsabile; per attribuire una nuova esecuzione
a Emilio annotare il suo nome e il nuovo ID nella nota di verifica condivisa.
La prova non esegue aggiornamenti. Per il solo ricalcolo locale delle metriche
è sufficiente l'archivio del risultato, senza aprire Colab.
