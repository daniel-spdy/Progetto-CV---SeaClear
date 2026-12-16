# Giorno 4 di Daniel: percorso A RAW verificato su fixture

Incremento del 16 dicembre 2026, dalla base Git `c351585`. Non è stata avviata
la baseline su dati reali. Il lavoro prepara quanto possibile prima delle
maschere e dei controlli di Emilio.

## Risultati verificati

[Rapporto completo](giorno-04-percorso-raw-sintetico.json): prova superata con
6 campioni train e 3 validation esclusivamente artificiali, due epoche,
CPU, 256 px e batch 2. I nomi Bistrina/Slano nella fixture esercitano il lettore
condiviso; `dataset_version=synthetic-baseline-v1` e `source_url=synthetic://fixture`
identificano la provenienza artificiale. Non sono campioni del dataset SeaClear.

- Normalizzazione verificata con RGB costante e valori attesi analitici.
- Resize e padding orizzontale, verticale e asimmetrico verificati, con maschere
  discrete allineate e padding escluso dalla validità. Un rettangolo ha posizione
  attesa nota; una probabilità costante torna alla geometria originale senza
  incorporare il padding.
- Training, validation e selezione del migliore nella geometria originale,
  con le funzioni di metrica di Emilio. Probabilità riproiettate prima della soglia.
- Salvataggio dell'ultimo checkpoint a ogni epoca, con Adam, stati casuali,
  ordine dei batch, cronologia e stato del migliore incorporato.
- Esecuzione continua e ripresa in un processo nuovo producono checkpoint
  identici, inclusi migliore, loss e selezione. Verificata anche la ricostruzione
  del file migliore mancante e la finalizzazione dopo l'ultima epoca con zero passi.
- Batch interamente ignorati saltati e registrati. Tre aggiornamenti sintetici
  effettivi per percorso, entro il tetto della prova.
- Scelta della soglia solo sul checkpoint migliore dopo tutte le epoche;
  verificate le regole di parità. Inferenza in un nuovo processo con NPY identici.
- Conteggi di validation verificati indipendentemente dalle probabilità esportate.
- Pacchetti respinti per maschera mancante, hash errato, validità incoerente,
  sito di test o percorso esterno. Il pilota reale viene respinto per ID diversi
  dal campione definitivo, prima della creazione della cartella della corsa.
- Configurazione fissata riconosciuta sia con LF sia con CRLF; modificare le
  epoche produce un rifiuto. Non si ignorano modifiche ai parametri.

Le metriche e la soglia della fixture verificano il programma: non misurano
prestazioni sui rifiuti reali. La configurazione ufficiale del giorno 3 è invariata.
La [regressione della ripresa precedente](giorno-04-regressione-ripresa.json)
conferma che l'estensione dei checkpoint non rompe il percorso del giorno 3.

## File e comandi

- `src/seaclear/baseline.py`: preflight, validation originale, ciclo RAW e selezione.
- `scripts/run_baseline.py`: controllo, training esplicito, ripresa e sola inferenza.
- `scripts/check_baseline.py`: fixture e verifiche in processi nuovi.
- `configs/check_baseline_day4.json`: scopo e limiti della prova sintetica.

Per ripetere la prova dalla radice con una destinazione nuova:

```powershell
.\.venv\Scripts\python.exe scripts/check_baseline.py --output outputs/verifica-raw-day4
```

Serve l'inizializzazione comune del giorno 3 in
`outputs/day3-candidate-cpu/initialization.pt`, con ricevuta JSON adiacente,
e il pacchetto pilota già verificato in `outputs/pilota-ricevuto/`.
La `.venv` deve avere i requisiti CPU e dati già dichiarati. Non serve Colab.

La prova verificata qui è in `outputs/day4-baseline-finale/`. Conserva
`effective_config.json`, `package/`, `frozen-development.csv`, `continuous/`,
`interrupted/`, `replay/`, rapporti e log. I sottopercorsi `predictions-...`
indicati nei rapporti contengono `index.csv`, NPY float32 e maschere PNG.
`epochs.json` contiene loss, ID e metriche; i log `batches-*.jsonl` aggiungono
tempi di calcolo, validation, salvataggio e completamento dell'epoca.
Ogni invocazione ha un rapporto separato e conserva i precedenti.

## Collegamento al futuro pacchetto di Emilio

Non viene modificato il formato condiviso: `manifest.csv`, percorsi relativi,
PNG 0/1 e ricevuta degli hash restano quelli del pilota. Il preflight confronta
gli ID e i metadati con il manifest congelato, verifica tutte le maschere e il
supporto prima e dopo resize. Il JSON delle annotazioni deve essere filtrato
ai soli ID di sviluppo. Non si apre il COCO originale completo o il test.

Il percorso del pacchetto si passa con `--data-root`: non occorre modificare
la configurazione scientifica per risolvere la diversa radice di trasporto.
Con i file reali disponibili, il comando seguente farà soltanto il controllo:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto
```

L'avvio reale richiede `--train`, una cartella nuova e `--readiness-evidence`
con il percorso alla nota già condivisa che attesta maschere, quasi duplicati
e overlay del giorno 4. Non è imposto un nuovo schema a Emilio. Il software
registra quel riferimento con hash: non certifica il contenuto della nota né
sostituisce la revisione umana. Questa fase resta da eseguire dopo la consegna.
Non usare il pacchetto pilota da 20 campioni come sostituto del campione A/B.

La ripresa usa `--train --resume <stessa-cartella>/checkpoint_last.pt` e
`--output <stessa-cartella>`. Verifica config, hash del manifest e della ricevuta,
inizializzazione e sorgenti salvati. Si riparte dall'ultima epoca completata;
il lavoro di eventuali epoche interrotte resta nei log e va conteggiato nel costo.
CUDA, training Enhanced e ripresa da metà epoca non sono attestati.

La modalità `--predict-from <checkpoint_best.pt>` con output nuovo esporta
validation senza aggiornamenti. Il migliore contiene la soglia selezionata;
il checkpoint ultimo mantiene pesi e Adam dell'ultima epoca, anche se il migliore
appartiene a un'epoca precedente.

## Consegna a Emilio

`outputs/consegna-emilio-day4-preparazione.zip` e il relativo `.sha256` sono
ammessi nel prossimo commit. La [ricevuta](giorno-04-pacchetto-consegna.json)
indica hash, dimensione e file verificati. Contiene sorgenti, fixture valida,
checkpoint e predizioni della prova, evidenze e inizializzazione comune.
Esclude dati reali e test; il pilota originale è già condiviso nel repository.

Estrarre in una cartella nuova e verificare `receipt.json`. Se l'inizializzazione
non è già disponibile nella copia di Emilio, recuperare dallo ZIP i file
`outputs/day3-candidate-cpu/initialization.pt` e `initialization.json`, mantenendo
gli stessi percorsi nella copia del repository; non sovrascrivere file diversi.
Se manca il pilota estratto, usare `scripts/receive_pilot.py` sullo ZIP originale
già versionato. Eseguire poi il comando di verifica sintetica sopra.

Ricezione e verifica nella copia di Emilio restano da attestare. Restano aperti
l'avvio reale di A, il controllo dei dati definitivi e il checkpoint del giorno 4.
