# Giorno 11 di Emilio — verifica pulita e preparazione di Lokrum

## Controllo incrociato su Slano

Ho ricostruito la prima sessione di Daniel a partire dallo ZIP di avvio e dalla consegna complementare. Entrambe le ricevute corrispondono agli archivi e la sessione ricostruita verifica tutti gli 848 file. Poi ho ripetuto il replay in una worktree pulita del commit `e52047a`, con il protocollo congelato del commit `06e80f7` e l'ambiente CPU del progetto. I due kernel nuovi hanno riprodotto ciascuno **250 mappe NPY e 250 maschere PNG** identiche agli originali. La valutazione ha usato il pacchetto di sviluppo estratto nella worktree con ricevuta verificata. Sono identici i risultati globali e per immagine delle cinque uscite, i denominatori e le dieci tabelle per dominio e dimensione. [Rapporto del controllo incrociato](giorno-11-verifica-slano.json) · [Consegna di Daniel](../daniel/giorno-11-replay-slano.md).

Ho ricalcolato Q3 dalle nuove predizioni. I quattro indicatori, i 400 punti delle curve e i tre tagli operativi coincidono con Slano al congelamento. Ho verificato anche l'archivio Colab ricostruito dalle due parti. I 250 confronti rientrano nella tolleranza prevista. Degli 11 pixel diversi, uno è valido e modifica un falso positivo bio di C-MEAN. Il replay CPU locale bit per bit rimane il riferimento scientifico. [Esito Colab](../daniel/giorno-11-colab-esito.md) · [Protocollo congelato](../../../configs/final_protocol.json).

## Accesso alla campagna Lokrum

Concluso il controllo su Slano, ho registrato l'accesso prima di aprire i JPEG e le annotazioni di Lokrum. La campagna usa il commit congelato, il manifest originale dei 100 ID e la policy sui pixel validi già approvata. Il registro conserva l'orario, l'hash del manifest e il collegamento al riscontro Slano. [Registrazione dell'accesso](giorno-11-accesso-lokrum.json) · [Commit congelato](../daniel/giorno-11-registrazione-congelamento.json).

Materializzate e controllate **500 maschere binarie** nella geometria originale, cinque per frame. Sono `target`, `valid`, `bio`, `robot` e `conflict`. La rilettura verifica dimensioni, valori 0/1 e coerenza di validità e conflitti. I JPEG sono copie byte per byte e il COCO di valutazione contiene solo le annotazioni dei 100 ID congelati. I percorsi del manifest portabile sono relativi alla radice del pacchetto. [Verifica delle maschere e impronte](giorno-11-maschere-lokrum.json).

I file locali sono dentro `outputs/p12-cpu-v1-final-v1-lokrum/`.

| Consegna | Uso |
|---|---|
| `ingressi-rgb-lokrum.zip` | Daniel usa i 100 JPEG e il manifest RGB con gli hash per l'inferenza scientifica. |
| `pacchetto-lokrum-valutazione.zip` | Emilio usa JPEG, maschere, manifest e COCO filtrato per la valutazione dopo la consegna delle predizioni. |

Il notebook di sviluppo è dedicato a Slano. Per le predizioni finali serve il percorso della campagna Lokrum, con lo stesso profilo CPU, i migliori checkpoint e le soglie congelate. Le predizioni sono ancora assegnate a Daniel. La preparazione ha prodotto ingressi e riferimenti con zero passi di ottimizzazione. Il budget resta **5/6**.

## Riproduzione di Emilio

Dalla radice della worktree pulita, con gli archivi originali presenti e il pacchetto di sviluppo verificato ed estratto, eseguire il replay e il ricalcolo in nuove destinazioni:

```powershell
python scripts/check_slano_notebook.py --output outputs/replay
python scripts/evaluate_slano_replay.py --workspace outputs/replay/workspace --output outputs/metriche
```

Il generatore delle maschere usa l'ambiente dati e verifica il registro di accesso e l'evidenza Slano prima di leggere il dataset. Per riprodurre le maschere della stessa campagna usare una cartella nuova:

```powershell
.\.venv-data\Scripts\python.exe scripts/prepare_lokrum_masks.py --output outputs/p12-cpu-v1-final-v1-lokrum-ricalcolo
```

[Generatore](../../../scripts/prepare_lokrum_masks.py) · [Checklist](../../piano-operativo.md#giorno-11)
