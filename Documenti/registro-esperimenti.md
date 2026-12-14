# Registro delle prove e dei risultati SeaClear

Questo file raccoglie risultati, esiti delle verifiche e decisioni motivate dalle
prove. La [guida di avvio](guida-avvio.md) contiene le istruzioni; il piano operativo mantiene
checklist e rimandi alle evidenze. I rapporti strutturati sono in `evidenze/`.

Per ogni nuova prova registrare data, responsabile, obiettivo, commit di base e
commit di consegna quando disponibile, configurazione, dati e hash del manifest,
dispositivo, file prodotti, esito, limiti e comando di verifica. Indicare il consumo
del budget: i controlli sintetici restano nel log tecnico, mentre i piloti su dati
reali seguono il conteggio prudente del protocollo. Le nuove voci si aggiungono in
ordine cronologico, conservando anche gli esiti negativi.

## 2026-12-14 — Ambiente locale CPU

**Responsabile:** Daniel Spedicato. **Obiettivo:** predisporre un ambiente isolato
e verificare dipendenze e tensori prima di introdurre il segmentatore.

- Commit di base: `5db51f9833ea5064b7d10987a3f4358db7234105`.
- Commit di consegna: `19a5172d19acfafdf040bd0449bc2213ad842ec7`.
- Configurazione: [requirements-cpu.txt](../requirements-cpu.txt), Windows,
  Python 3.13.14, pip 26.1.2, PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu,
  NumPy 2.5.4 e Pillow 13.0.0.
- Evidenza: [rapporto ambiente](evidenze/giorno-01-ambiente-venv.json).
- File condivisi: dipendenze, `scripts/check_environment.py`, `.gitignore`,
  documentazione e rapporto; `.venv` resta locale.

**Esito:** `READY_FOR_SYNTHETIC_CHECK`. Import delle quattro dipendenze e operazione
su tensore CPU superati; `pip check` non segnala conflitti. CUDA non è disponibile
in questa installazione CPU: il controllo non stabilisce la presenza di altre GPU
utilizzabili con altri runtime. Il primo controllo nell'interprete di base aveva
rilevato le dipendenze assenti; la configurazione operativa usa la `.venv`.

**Ripetizione:** dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe scripts/check_environment.py --output outputs/verifiche/ambiente-locale.json
```

Nessun dato o manifest utilizzato, nessun addestramento eseguito. Questa verifica
non certifica modello, loss o Colab.

## 2026-12-14 — Batch sintetico, modello e loss

**Responsabile:** Daniel Spedicato. **Obiettivo:** verificare il percorso dal
manifest alla loss senza utilizzare immagini reali o aggiornare i pesi.

- ID: `day1-synthetic-cpu`; tipo: controllo tecnico sintetico.
- Commit di base: `19a5172d19acfafdf040bd0449bc2213ad842ec7`.
  Codice e rapporto prodotti nella copia di lavoro, da includere nel prossimo
  commit di consegna. Gli hash del codice eseguito sono nel rapporto.
- Configurazione: [smoke_synthetic.json](../configs/smoke_synthetic.json).
- Evidenza: [rapporto sintetico](evidenze/giorno-01-batch-sintetico.json), con
  configurazione effettiva, versioni, dispositivo, hash e tempi.
- Manifest generato: `outputs/day1-synthetic-cpu/manifest.csv`, SHA-256
  `c8f06247c321fe4be1aeb47d4f9d49e075cbf0613d719d5a399601880d15ad81`.
- File prodotti: manifest e nove PNG in `outputs/day1-synthetic-cpu/data/`;
  artefatti rigenerabili, esclusi da Git. Manifest e `data/` sono alla radice del
  pacchetto, secondo il contratto condiviso.

### Configurazione e convenzioni della prova

Tre campioni artificiali: `synthetic_00`, `synthetic_01`, `synthetic_02`.
Comprendono un target vuoto e una regione ignorata che attraversa anche il target.
I metadati `SYNTHETIC`, `synthetic-v1`, `acquisizione_locale` e
`synthetic_project_fixture` identificano materiale generato dal codice del
progetto, senza immagini del dataset o licenze attribuite a dati reali.

La candidata è una U-Net con encoder MobileNetV3-Small di torchvision e decoder
locale, 2.121.186 parametri totali e 1.194.178 addestrabili. Pesi casuali da seed
42, encoder congelato anche nelle statistiche BatchNorm, CPU e due thread PyTorch.
Non sono stati scaricati pesi. Architettura, loss e pesi preaddestrati definitivi
restano da scegliere e verificare al giorno 3.
Riferimento API: [MobileNetV3-Small](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html).

Resize con proporzioni preservate e padding centrato a 256 px: bilineare per RGB,
nearest-neighbor per entrambe le maschere, padding non valido. RGB normalizzato
con media `[0.485,0.456,0.406]` e deviazione `[0.229,0.224,0.225]`.
Il batch restituisce RGB `float32 [B,3,H,W]`, target `long [B,H,W]` e validità
`bool [B,H,W]`. La probabilità `debris` è il canale 1 della softmax dei due logits.

Loss candidata: `CE + 1.0 * DiceLoss`, con CE media e soft Dice della classe
rifiuti aggregati su tutti i pixel validi del batch; smoothing `1e-6` al numeratore
e denominatore. Le maschere senza rifiuti contribuiscono alla penalizzazione dei
falsi positivi. Queste convenzioni non fissano le metriche di Emilio.
Un batch interamente ignorato viene rifiutato con `ValueError`: il futuro trainer
dovrà saltarlo senza aggiornare i pesi.

### Risultati e verifiche

**Esito:** `PASSED`.

| Quantità | Valore osservato |
|---|---|
| RGB | `[3,3,256,256]` |
| Target | `[3,256,256]` |
| Logits | `[3,2,256,256]` |
| Probabilità debris | `[3,256,256]`, finite in `[0,1]` |
| Cross-Entropy | 0,69070643 |
| Dice loss | 0,74422264 |
| Loss totale | 1,43492913 |

Superati i controlli di calcolo manuale CE/Dice, target vuoto, invarianza della loss
modificando target e logits ignorati, gradiente nullo sui pixel ignorati, padding
escluso, gradienti del decoder finiti e non nulli, encoder congelato e statistiche
BatchNorm invariate. Una seconda esecuzione in un processo nuovo ha restituito gli
stessi hash di codice, configurazione, manifest e PNG e gli stessi valori della
loss su questa macchina. Il rapporto locale della ripetizione è rigenerabile in
`outputs/day1-synthetic-cpu/repeat.json`.

Nel rapporto salvato il forward del singolo batch ha richiesto circa 0,179 s e
loss più backward circa 0,210 s su CPU. Sono tempi senza warmup di una prova
tecnica, non stime del throughput di addestramento.

**Limiti:** pesi casuali, zero aggiornamenti e zero corse consumate del budget;
nessuna misura di prestazione P12. Nessun dato reale o Lokrum aperto. Colab non
verificato. Il lettore `synthetic.py` riguarda solo questa prova: `data.py`, mapping
delle annotazioni, maschere e metriche reali rimangono di Emilio. Revisione
congiunta del contratto ancora aperta.

### Ripetizione e consegna a Emilio

Dalla radice del repository, con la `.venv` configurata:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --report outputs/verifiche/batch-sintetico.json
```

Per Emilio, conservando il rapporto di Daniel:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --responsible "Emilio Pascadopoli" --report outputs/verifiche/batch-sintetico-emilio.json
```

Risultato atteso: `PASSED`. Con lo stesso ambiente e configurazione gli hash del
manifest e dei PNG devono coincidere. I valori manuali della loss sono controllati
con tolleranza assoluta `1e-6`; non si richiede identità numerica del modello su
hardware diverso. Una nuova esecuzione sostituisce il rapporto indicato e rigenera
i file sintetici con gli stessi nomi. Condividere commit, configurazione, codice,
rapporto e comando; i campioni si rigenerano senza trasferimenti separati.
