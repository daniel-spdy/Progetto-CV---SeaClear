# Giorno 11 — replay completo di Slano

La prova scientifica locale è completata: due kernel Jupyter nuovi hanno
eseguito il notebook sui 50 RGB Slano, dai tre migliori checkpoint congelati.
Per ciascuna esecuzione, 250 NPY e 250 PNG sono identici alle consegne originali.
Ricalcolati conteggi, metriche per immagine, negativi difficili, telecamere e
dimensioni con le funzioni di Emilio. Tutte le verifiche coincidono.

Il notebook dedicato è `notebooks/seaclear_slano.ipynb`. Quello del giorno
10 sulle quattro immagini resta invariato. Anche il replay completo CPU Colab è ora verificato:
[esito e limiti numerici](giorno-11-colab-esito.md). Questa nuova prova
comprende tutti i 50 Slano e resta distinta dalle prove su quattro immagini.

Base Git del lavoro: `06e80f7`, con i nuovi script e notebook dell'incremento.
I pacchetti conservano il codice effettivo; il prossimo commit consegnerà
questi nuovi file senza cambiare il commit delle scelte scientifiche.

## Congelamento e indipendenza della prova

Commit di consegna registrato: `06e80f7f5d01208db4317401cb545c5baa7bad0e`.
La [ricevuta separata](giorno-11-registrazione-congelamento.json) verifica
che `configs/final_protocol.json` corrisponda ai byte del commit, normalizzando
solo CRLF/LF. Il protocollo approvato e tutti i suoi 28 file vincolati restano
immutati. Il campo nullo del vecchio snapshot non viene riscritto: il commit
effettivo è registrato dalla nuova ricevuta, evitando autoriferimenti.

Il pacchetto contiene solo RGB Slano, manifest minimo, pesi migliori, ricetta,
codice isolato e probabilità di riferimento. Nessuna annotazione, maschera
target, inizializzazione o stato del trainer viene letto dall'inferenza.
La valutazione successiva usa separatamente lo sviluppo originale verificato.
Il secondo kernel riparte dalla copia persistente del primo. Non sono state
usate le cartelle di training per caricare pesi o inizializzazione.

Il profilo scientifico approvato è CPU: il nuovo notebook richiede
`DEVICE_REQUEST = "cpu"`, anche se Colab assegna una GPU. Dimensione, batch,
normalizzazione, ricetta, checkpoint e soglie restano quelli congelati.

## Verifiche e risultati

[Notebook e ripresa](giorno-11-notebook-verifica.json) ·
[Metriche e domini](giorno-11-metriche-verifica.json) ·
[Controlli degli ingressi](giorno-11-controlli-ingressi.json).

I controlli rifiutano una sessione da sole quattro immagini, ID duplicati,
protocollo alterato e richiesta CUDA per questo replay scientifico.
L'estensione del preparatore conserva quattro immagini come impostazione
predefinita per il percorso storico; il preparatore del giorno 11 ne richiede 50.

| Uscita | IoU rifiuti | Soglia |
|---|---:|---:|
| A RAW | 0,9389812606 | 0,45 |
| B Enhanced | 0,9378610046 | 0,45 |
| C RAW | 0,9409367532 | 0,50 |
| C Enhanced | 0,9388549544 | 0,30 |
| C media | 0,9399121367 | 0,45 |

Globali, negativi e tutti i 50 risultati per immagine coincidono con le
consegne originali per ciascuna uscita. Le dieci tabelle domini/dimensioni
coincidono con gli hash registrati da Emilio. Fasce ricontrollate una sola
volta sulle 385 istanze Bistrina, senza usare Slano o Lokrum per definirle.

I tempi complessivi delle due inferenze, inclusi caricamento/esportazione
previsti dal rapporto, sono 24,247322 e 24,033454 secondi sulla CPU locale.
Sono misure delle singole sessioni, non un nuovo confronto prestazionale.
Zero aggiornamenti; budget 5/6. Lokrum resta chiuso.

## Avvio in Colab

1. Aprire il nuovo `notebooks/seaclear_slano.ipynb` in Colab con runtime nuovo.
   Lasciare `DEVICE_REQUEST = "cpu"` e `PREVIOUS_SESSION_PATH` vuoto.
2. Eseguire tutte le celle. Autorizzare Drive e caricare insieme
   `outputs/colab/avvio-slano50-ABC.zip` e `.zip.sha256`.
3. Controllare che il notebook stampi il commit congelato, 50 RGB, dispositivo
   CPU e confronto PASSED con 250 confronti. In un runtime diverso il confronto
   può essere numerico entro la tolleranza già documentata; le differenze
   saranno registrate e non sovrascriveranno i riferimenti scientifici locali.
4. Conservare output finale, cartella Drive, ZIP e SHA. Il nuovo ID inizia con
   `slano50-`. Per provare la ripresa, usare la cartella di questa nuova sessione,
   non quella da quattro immagini del giorno 10.

PyTorch del runtime viene mantenuto; installazioni e correzione Dopamine
seguono la cella già verificata. Non installare i requisiti CPU in Colab.

## Consegna a Emilio

Il pacchetto di avvio e quello dei risultati sono complementari, per evitare
di duplicare RGB, pesi e riferimenti in ogni archivio:

- `outputs/colab/avvio-slano50-ABC.zip` con SHA: tutti gli ingressi autonomi.
- `outputs/consegna-emilio-day11-slano.zip` con SHA: tutti i risultati della
  prima sessione, cache necessarie alla ricevuta, rapporti, metriche, pannelli,
  due notebook eseguiti ed evidenze della ripresa.

Per ricostruire la prima sessione completa, estrarre l'avvio in una cartella
nuova e sovrapporre il contenuto di `sessione/` del secondo archivio. Verificare
ogni file elencato nella `persistence.json` risultante con `verify_session`.
`ricostruzione.json` registra l'hash del pacchetto base. Gli archivi originali
di persistenza restano localmente e su Drive; la consegna evita soltanto di
duplicare file identici, non omette alcun file richiesto dalla ricevuta.

Emilio può così ripetere la valutazione nella propria copia. La sua voce del
giorno 11 resta aperta fino al controllo incrociato sulle nuove predizioni.
Nessuna autorizzazione al test deriva da questo pacchetto.

## Riproduzione locale

Usare destinazioni nuove nell'ambiente CPU/dati/Enhanced e notebook già
predisposto. Il notebook va eseguito dalla copia di codice preparata, come
fa il collaudo; non servono le cartelle di training.

```powershell
.\.venv\Scripts\python.exe scripts/check_slano_notebook.py --output outputs/verifica-slano-nuova
.\.venv\Scripts\python.exe scripts/evaluate_slano_replay.py --workspace outputs/verifica-slano-nuova/workspace --output outputs/metriche-slano-nuove
.\.venv\Scripts\python.exe scripts/package_inference.py --workspace outputs/verifica-slano-nuova/workspace --verification outputs/verifica-slano-nuova/report.json --output outputs/colab/avvio-slano50-nuovo.zip --evidence outputs/verifica-slano-nuova/consegna-avvio.json
.\.venv\Scripts\python.exe scripts/package_slano.py --verification outputs/verifica-slano-nuova/report.json --evaluation outputs/metriche-slano-nuove --startup outputs/colab/avvio-slano50-nuovo.zip --output outputs/consegna-slano-nuova.zip
```

Aggiornamento dopo la consegna locale: esecuzione Colab completa verificata,
849 file e 250 confronti ricalcolati. Dieci pixel diversi sono esclusi dal
supporto valido; il solo pixel valido cambia C-MEAN di un falso positivo bio.
Riferimento locale invariato. Gli archivi locali conservano la nota e il
notebook al momento della loro esecuzione; il messaggio finale sul congelamento
è corretto nel notebook sorgente per gli usi successivi. Non serve ripetere
l'inferenza per quella correzione testuale.
