# Pacchetto pilota del giorno 2 per Daniel

Sono pronti 12 campioni Bistrina/train e 8 Slano/val, con le maschere e gli ID definiti nel contratto. Tutte le 20 immagini sono state ispezionate con Codex. Il [rapporto di Emilio](giorno-02-pilota-e-maschere.md) spiega selezione, regole e limiti. Usa questo documento insieme al codice aggiornato del repository.

## File da condividere

- ZIP nella copia di Emilio `outputs/giorno-02-pilota/pacchetto-pilota.zip`, 5.199.789 byte.
- SHA-256 `bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8`.
- [Configurazione del pilota](../../../configs/pilot_day2.json), codice `data.py`, `check_pilot.py`, `evaluate.py` e `evaluate_pilot.py` nello stesso incremento Git.

Codice, manifest e maschere documentate appartengono all'incremento `6ff5a9a`;
lo ZIP originale è stato aggiunto nel successivo commit `23a6e40`.

Lo ZIP è stato condiviso nel commit `23a6e40` ed è tracciato da Git come eccezione
alla regola generale che esclude `outputs/`. Dopo aver aggiornato il repository,
Daniel lo trova nel percorso indicato sopra; un eventuale trasferimento via Drive
deve conservare lo stesso SHA-256. Verifica l'hash prima di estrarlo nella cartella
nuova `outputs/pilota-ricevuto/`. Alla radice devono trovarsi `manifest.csv`,
`data/`, `pilot.json`, `taxonomy.json`, `ATTRIBUZIONE.txt` e `receipt.json`.
Conserva gli ID e i percorsi relativi; non modificare lo ZIP tracciato.

## Lettura e controllo

Nell'ambiente CPU di Daniel, aggiungi la sola dipendenza per la rasterizzazione se manca.

```powershell
.\.venv\Scripts\python.exe -m pip install pycocotools==2.0.11
.\.venv\Scripts\python.exe scripts/check_pilot.py --root outputs/pilota-ricevuto --report outputs/verifiche/pilota-ricevuto.json
```

In Colab puoi aggiungere `%pip install pycocotools==2.0.11` e registrare le versioni effettive di NumPy, Pillow e PyTorch del runtime. Usa gli script del commit condiviso e il percorso effettivo del pacchetto estratto. `requirements-data.txt` descrive l'ambiente dati isolato di Emilio.

Il lettore reale restituisce array NumPy compatibili con il collate standard di PyTorch. Esempio del collegamento da verificare nella tua parte.

```python
from seaclear.data import PilotDataset
from seaclear.model import segmentation_loss
from torch.utils.data import DataLoader

train_data = PilotDataset("outputs/pilota-ricevuto/manifest.csv", split="train", size=256)
val_data = PilotDataset("outputs/pilota-ricevuto/manifest.csv", split="val", size=256)
train_loader = DataLoader(train_data, batch_size=2, shuffle=True, num_workers=0)
batch = next(iter(train_loader))
logits = model(batch["image"].to(device))
loss = segmentation_loss(logits, batch["target"].to(device), batch["valid"].to(device))
```

Avvia il codice dalla radice con `src/` nel percorso Python, come negli script esistenti. Il modello e la loss sono quelli di Daniel. Il pilota usa due logits, softmax e canale 1 per debris. Il target ha dtype int64, la validità bool, l'immagine float32 CHW normalizzata come nella fixture sintetica.

**Usa sempre `valid` nella loss.** Nel pilota i pixel senza annotazione e le sovrapposizioni debris/bio o debris/robot hanno validità zero. La regola è denominata `annotated_only_exclude_cross_group_overlap_v1`. Il padding è anch'esso ignorato. Le prime metriche riguarderanno questo supporto annotato. Registra eventuali batch senza pixel validi e saltali senza aggiornamento.

## Risultato da restituire a Emilio

Esegui pochi aggiornamenti su Bistrina e la prima inferenza su tutti gli otto ID di Slano. Registra il pilota nel budget delle corse come previsto dal protocollo. Conserva seed, configurazione, inizializzazione effettiva dei pesi, checkpoint, commit, versioni, aggiornamenti eseguiti, dispositivo e tempi misurati. Il primo output serve a verificare il percorso reale del giorno 2.

Per ciascun campione Slano salva un array `.npy` float32 HW della probabilità debris. La forma può essere 256 × 256, con il padding ancora presente e la geometria prevista dal lettore, oppure 1080 × 1920 dopo la corretta riproiezione. Fornisci un CSV `index.csv` con colonne `sample_id,probability_path`, una riga per ciascun ID Slano. I percorsi delle probabilità sono relativi alla cartella di `index.csv`. La soglia iniziale proposta è 0,5 e va registrata. Per la riproducibilità accompagna l'indice con configurazione, report della corsa e hash del checkpoint.

Il valutatore di Emilio applica la soglia nella geometria originale. Per riproiettare parte dalle probabilità, rimuove il padding, applica il resize bilineare e poi binarizza. I target rimangono quelli originali.

Comando predisposto per il rientro delle predizioni, con percorsi da adattare.

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/giorno-02-pilota/pacchetto --predictions-index outputs/predizioni-daniel/index.csv --output outputs/giorno-02-risultati-reali --size 256 --threshold 0.5
```

Il programma richiede tutte e sole le otto predizioni di Slano, produce metriche globali e per immagine e genera otto pannelli RGB/riferimento/predizione. I rapporti usano `null` per denominatori nulli e riportano il supporto di `bio` e `robot`. La verifica congiunta del giorno 2 si chiuderà dopo aver esaminato questi risultati e la stima delle risorse.
