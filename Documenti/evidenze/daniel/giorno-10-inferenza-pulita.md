# Inferenza autonoma A/B/C — consegna verificata

Incremento completato: due esecuzioni locali in kernel Jupyter separati,
avvio Colab su Tesla T4 e ripresa da Drive. Entrambi gli archivi Colab sono
stati ricevuti e verificati localmente. Daniel conferma il funzionamento
della correzione Dopamine. Nessun addestramento e nessun accesso a Lokrum.

Base Git `3058b98`, con i nuovi sorgenti e la configurazione di questo
incremento. Il commit di consegna sarà quello creato da Daniel includendo
questi file. Versioni effettive e hash sono nei rapporti collegati.

## File per Emilio

- `outputs/colab/avvio-inferenza-ABC.zip` e `.zip.sha256`: migliori checkpoint,
  codice, configurazione, quattro RGB Slano, manifest e predizioni di riferimento.
- `outputs/colab/inferenza-20261216T224903Z-1a8bf540.zip` e `.zip.sha256`:
  prima esecuzione Colab con rapporti, codice, pesi, ingressi e risultati.
- `outputs/colab/inferenza-20261216T231043Z-5e30673a.zip` e `.zip.sha256`:
  ripresa Colab e relativi risultati.
- `outputs/consegna-emilio-day10-inferenza.zip` e `.zip.sha256`: due notebook
  eseguiti localmente, rapporti, configurazione e verifiche aggiuntive.

Tutti questi archivi sono inclusi nella condivisione Git. Non dipendono
dalle cartelle temporanee locali. [Ricevuta dell'avvio](giorno-10-inferenza-consegna.json).
I suoi flag Colab falsi descrivono la preparazione del pacchetto; gli esiti
delle esecuzioni reali sono nei rapporti Colab successivi.

## Contratto e limiti

Ingresso di soli RGB e migliori checkpoint, senza annotazioni,
inizializzazione o stato dell'ottimizzatore. Letterbox, normalizzazione e
ricetta WB/CLAHE coincidono con le consegne. Uscite A_RAW, B_ENHANCED,
C_RAW, C_ENHANCED e C_MEAN con soglie 0,45 / 0,45 / 0,50 / 0,30 / 0,45.
La media C usa probabilità float32 prima della riproiezione.

Indici standard `sample_id,probability_path`, NPY float32 256×256 e PNG L
0/1 alla risoluzione originale. Manifest RGB minimo:
`sample_id,path,site,split,sha256,source_url,license`; non sostituisce il
manifest sperimentale di Emilio. Le quattro immagini sono i primi due batch
Slano originali. Questa verifica non completa l'inferenza sui 50 campioni
prevista dal giorno 11 e non produce nuove metriche rispetto alle annotazioni.
Il profilo rifiuta input marcati test o Lokrum. Congelamento finale e revisione
congiunta di C restano aperti. Budget aggiuntivo zero, totale 5/6.

## Avvio e ripresa in Colab

1. Aprire `notebooks/seaclear_inferenza.ipynb` in un runtime Colab nuovo.
   `DEVICE_REQUEST = "auto"` sceglie CUDA se disponibile, altrimenti CPU,
   e registra il dispositivo realmente assegnato.
2. Eseguire tutte le celle. Autorizzare Drive e caricare insieme il pacchetto
   `outputs/colab/avvio-inferenza-ABC.zip` e il suo `.zip.sha256` quando richiesto.
   Upload rinominati, SHA, CRC e ricevuta interna sono controllati.
3. Conservare cartella, ZIP e SHA stampati sotto
   `/content/drive/MyDrive/SeaClear/outputs/`. Scaricare ZIP e SHA in
   `outputs/colab/` e condividerli con commit e configurazione.
4. Per ripartire dalla prima sessione, impostare nella prima cella di codice:

```python
PREVIOUS_SESSION_PATH = "/content/drive/MyDrive/SeaClear/outputs/inferenza-20261216T224903Z-1a8bf540"
```

Eseguire tutte le celle nel runtime nuovo. La ricevuta viene verificata prima
del ripristino; non occorre un nuovo upload. La sessione usa un nuovo ID.
Il notebook mantiene PyTorch/torchvision del runtime e installa i requisiti
Colab ed Enhanced. Rimuove distribuzioni OpenCV concorrenti e `dopamine-rl`,
estraneo a SeaClear e dipendente da OpenCV desktop. I nomi sono normalizzati:
`dopamine_rl` e `dopamine-rl` sono equivalenti. `pip check` rimane obbligatorio.
Non installare requisiti CPU o Jupyter locali nel runtime Colab.

## Risultati verificati

CPU Windows: due kernel nuovi hanno eseguito tutte le celle, riproducendo
ciascuno 20 NPY e 20 PNG identici ai riferimenti. Il secondo kernel riparte
dalla copia persistente. Verificati anche ingressi senza annotazioni, import
isolati, JSON CRLF, upload rinominato, pesi alterati, sovrascrittura, percorsi
esterni e rifiuto di training/test. [Prove locali](giorno-10-inferenza-verifica.json).

Colab Tesla T4: 20 confronti per sessione, tolleranza assoluta `1e-4`.
Massima differenza CPU/GPU `1.0251998901367188e-05`; un pixel diverso in
C_ENHANCED su `seaclear_00057`, entro la banda ammessa intorno alla soglia.
Le 20 probabilità e 20 maschere delle due sessioni GPU sono identiche tra
loro. Verificati pesi invariati, geometria, soglie, media C esatta e hash RGB.

| Sessione | A RAW | B Enhanced | C condiviso | File della ricevuta |
|---|---:|---:|---:|---:|
| Avvio Colab | 2,322858 s | 2,137402 s | 2,531172 s | 109 |
| Ripresa Colab | 1,779235 s | 1,441836 s | 1,648283 s | 108 |

Sono tempi di singole esecuzioni di inferenza, non un benchmark o tempi di
addestramento. L'unico file assente nella ripresa è `receipt.json` dell'avvio:
entrambe le sessioni hanno `persistence.json` completa. Cambiano soltanto i
rapporti con ID, timestamp e tempi nuovi.

Ricevute: [prima sessione](giorno-10-inferenza-colab-verifica.json),
[ripresa](giorno-10-inferenza-colab-ripresa-verifica.json).
Versioni e dettagli riportati da Daniel: [avvio](giorno-10-inferenza-colab-esito.json),
[ripresa](giorno-10-inferenza-colab-ripresa-esito.json).

Gli ZIP preservano il codice ripristinato dalla prima sessione, precedente
alla correzione automatica Dopamine. La prima prova ha usato la correzione
manuale; Daniel ha poi confermato il funzionamento della correzione.
La conferma dell'utente resta distinta dai controlli automatici degli archivi.
La [regressione dei nomi](giorno-10-correzione-dipendenze-colab.json) verifica
trattino, underscore, punti, maiuscole e blocco per conflitti residui.

## Riproduzione locale e confezionamento

Nell'ambiente CPU/data/Enhanced già predisposto:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-notebook.txt
.\.venv\Scripts\python.exe scripts/check_inference_notebook.py --output outputs/verifica-notebook-nuova
.\.venv\Scripts\python.exe scripts/package_inference.py --workspace outputs/verifica-notebook-nuova/workspace --verification outputs/verifica-notebook-nuova/report.json --output outputs/colab/avvio-inferenza-nuovo.zip
```

Usare destinazioni nuove. Il confezionamento verifica anche notebook,
configurazione e requisiti rispetto ai sorgenti correnti. La CLI
`run_inference.py` esegue soltanto inferenza; preparazione, confronto,
persistenza e collaudo sono nei rispettivi script documentati.
README resta un indice; risultati e istruzioni sono in queste evidenze.
