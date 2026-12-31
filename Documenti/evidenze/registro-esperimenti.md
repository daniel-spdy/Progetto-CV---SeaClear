# Registro delle prove e dei risultati SeaClear

Questo file raccoglie risultati, esiti delle verifiche e decisioni motivate dalle
prove. La [guida di avvio](guida-avvio.md) contiene le istruzioni; il piano operativo mantiene
checklist e rimandi alle evidenze. I rapporti strutturati sono in `daniel/` ed `emilio/`, secondo il responsabile.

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
- Configurazione: [requirements-cpu.txt](../../requirements-cpu.txt), Windows,
  Python 3.13.14, pip 26.1.2, PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu,
  NumPy 2.5.4 e Pillow 13.0.0.
- Evidenza: [rapporto ambiente](daniel/giorno-01-ambiente-venv.json).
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
- Configurazione: [smoke_synthetic.json](../../configs/smoke_synthetic.json).
- Evidenza: [rapporto sintetico](daniel/giorno-01-batch-sintetico.json), con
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

## 2026-12-14 — Preparazione e verifica locale del notebook Colab

**Responsabile:** Daniel Spedicato. **Obiettivo:** predisporre l'esecuzione della
stessa prova sul runtime assegnato, con configurazione, log e salvataggio
persistente. **Questa voce riguarda la verifica locale; l'esecuzione Colab è registrata sotto.**

- Commit di base: `2d6f707592ad7bffd5aa65809c7897e94db156e3`; incremento nella copia
  di lavoro, da committare e pubblicare prima della prova Colab.
- File: [notebook](../../notebooks/seaclear_colab.ipynb), script di ambiente e prova
  sintetica aggiornati, `scripts/check_colab_notebook.py` e guida di avvio.
- Configurazione di partenza: `configs/smoke_synthetic.json`. Il notebook salva
  una configurazione effettiva per ogni sessione con ID nuovo, dispositivo reale,
  percorso degli artefatti e impostazione esplicita del determinismo.
- Evidenza: [rapporto della verifica locale](daniel/giorno-01-notebook-colab-locale.json),
  con hash del notebook e dei moduli eseguiti. Sessione, log e archivio di questa
  verifica restano in `outputs/`, rigenerabili con il comando sotto.

**Esito locale:** `PASSED`. Compilate ed eseguite sette celle Python nel percorso
locale CPU. Loss CE, Dice e totale coincidenti con il riferimento del giorno 1
(differenze assolute 0). Verificati 23 file mediante copia e rilettura SHA-256,
produzione dello ZIP e rilettura della sessione precedente nello storage locale.
Su questa macchina senza CUDA, una richiesta esplicita di CUDA è stata rifiutata
senza eseguire silenziosamente la prova su CPU.

Il controllo distingue il contesto locale da Colab. Gli script condivisi ora
supportano CPU e CUDA e registrano il dispositivo di modello, input e logits;
su CUDA rilevano memoria totale e picco allocato e sincronizzano i tempi. Nessun
modulo dati reale, formato su disco, modello o formulazione della loss modificato.
Su CUDA la configurazione del notebook abilita gli avvisi di non determinismo
per il backward bilineare; CPU mantiene il controllo rigoroso. Gli avvisi vengono
salvati nei log. La decisione riguarda questa prova tecnica: la configurazione
definitiva delle corse A/B resta da fissare al giorno 3.

**Limiti:** né Colab né Drive né il percorso CUDA sono stati eseguiti da questa
verifica locale. Nessuna GPU assegnata da Colab è attestata; la checklist resta
aperta. Nessun dato reale, aggiornamento dei pesi o consumo del budget di training.
Il notebook prepara solo ambiente e prova sintetica: training, checkpoint,
inferenza da pesi e valutazione non sono ancora implementati. La rilettura della
sessione verifica la persistenza dei file e non una ripresa del training.

**Ripetizione locale:** dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe scripts/check_colab_notebook.py
```

**Passaggio a Colab:** seguire la
[guida](guida-avvio.md#google-colab-ambiente-e-prova-sintetica), usando il commit
pubblicato di questo incremento in `CODE_REF`. Conservare l'intera cartella della
sessione o lo ZIP in uno spazio accessibile a entrambi. Aggiungere una nuova voce
con i risultati reali del runtime e i relativi rapporti; non sostituire questa
evidenza locale con un'esecuzione attribuita a Colab.

## 2026-12-14 — Verifica Colab su Tesla T4 e archivio acquisito

**Responsabile:** Daniel Spedicato. **Esito corrente:** `COLAB_SYNTHETIC_PASSED`.
Evidenza unica: [giorno-01-colab-daniel-t4.json](daniel/giorno-01-colab-daniel-t4.json),
con rapporti originali di ambiente, sessione e prova sintetica, installazione di
Jedi e verifiche d'integrità dell'archivio. I risultati riguardano il controllo
tecnico sintetico, non le prestazioni P12.

- Commit eseguito: `69521fc6347bcd4b1b068d92fdff8e89c37299e6`.
- Sessione: `day1-notebook-20261214T102049Z-b8afa8ba`.
- Ambiente: Python 3.13.18, PyTorch 2.14.1+cu130, torchvision 0.29.1+cu130,
  NumPy 2.4.6, Pillow 13.0.0, pip 26.2.2. Coppia del runtime mantenuta.
- Tesla T4, 15.637.086.208 byte di memoria totale; modello, input e output su
  `cuda:0`. Controllo ambiente e prova sintetica con codice di uscita 0;
  `pip check`: `No broken requirements found.`

| Quantità | Valore osservato |
|---|---:|
| Logits | `[3,2,256,256]` |
| Cross-Entropy | 0,6907065510749817 |
| Dice loss | 0,7442226409912109 |
| Loss totale | 1,4349291324615479 |
| Forward del singolo batch | 0,554742 s |
| Loss e backward | 0,302816 s |
| Picco di memoria allocata PyTorch | 81.480.704 byte |

Passano i controlli manuali CE/Dice, target vuoto, pixel ignorati, gradienti,
padding ed encoder congelato. La differenza CE rispetto alla CPU locale è circa
`1,19e-7`; Dice e totale coincidono. Tempi sincronizzati ma senza warmup: non sono
stime di throughput o costo del training reale. Configurazione GPU con
`warn_only=True`; nel log acquisito non risultano righe di avviso.

**Problema incontrato e risolto:** la prima sessione
`day1-notebook-20261214T101528Z-02d94897` aveva superato la prova sintetica ma
segnalava `ipython 7.34.0 requires jedi, which is not installed.` Il riepilogo di
questa prova, ricevuto tramite output incollati, è conservato nella stessa
evidenza. L'installazione mirata di **Jedi 0.20.2**, attestata da
`install-jedi.json`, ha risolto il controllo ambiente nella seconda sessione.
URL e SHA-256 del wheel sono conservati. Parso era già presente: la sua versione
non è attestata dal rapporto di installazione di quella sessione.

**Archivio e integrità:**
`outputs/colab/day1-notebook-20261214T102049Z-b8afa8ba.zip` (155.773 byte),
SHA-256 `ab9a88838a0c96e5583078e60e6cfe46cfb24a12aa0de0732456ac4e1f22c844`,
coincidente con quello prodotto da Colab. Verificati CRC dello ZIP, hash dei 24
file della ricevuta, configurazione, manifest e nove PNG. I sette file dello
snapshot coincidono con il commit eseguito. Manifest SHA-256:
`c8f06247c321fe4be1aeb47d4f9d49e075cbf0613d719d5a399601880d15ad81`.
La copia Drive è in
`/content/drive/MyDrive/SeaClear/outputs/day1-notebook-20261214T102049Z-b8afa8ba`;
ZIP, log e snapshot rigenerabili restano esclusi da Git.

**Stato:** completate le tre attività individuali del giorno 1; nessun
aggiornamento dei pesi o consumo del budget di training. Accesso di Emilio,
verifica congiunta del contratto e rilettura dopo riavvio restano da attestare.
La verifica dello ZIP non è una nuova esecuzione CUDA né una ripresa del training.

## 2026-12-14 — Dipendenze Colab riproducibili

**Responsabile:** Daniel Spedicato. [requirements-colab.txt](../../requirements-colab.txt)
fissa `jedi==0.20.2`, versione verificata nell'archivio. La cella C03b installa
le integrazioni solo in Colab, salva rapporto pip e log e include i requirements
nello snapshot. Il controllo ambiente registra IPython, Jedi e Parso in
`runtime_utilities`, senza renderli obbligatori nel profilo CPU locale.
PyTorch/torchvision del runtime rimangono invariati.

**Verifica locale del notebook aggiornato:** otto celle eseguite su CPU, loss
coincidente con il riferimento, copia e rilettura dei file verificate.
Evidenza: [giorno-01-dipendenze-colab-locale.json](daniel/giorno-01-dipendenze-colab-locale.json).
Risoluzione pip del file fissato controllata con `--dry-run`, senza installazioni
nella `.venv`. Le versioni del dry-run locale non attestano le dipendenze
indirette della sessione Colab precedente.

Ripetizione dalla `.venv`: `python scripts/check_colab_notebook.py`;
per il solo controllo delle dipendenze:
`python -m pip install --dry-run -r requirements-colab.txt`.
La nuova cella di installazione va eseguita nel servizio dopo commit e push;
le prove GPU qui registrate riguardano il commit `69521fc...`, precedente a questa
aggiunta. Istruzioni complete nella [guida](guida-avvio.md).

## 2026-12-14 — Giorno 1 di Emilio e verifica tecnica congiunta

**Responsabile** Emilio Pascadopoli, con assistenza di Codex. Commit di base
`4a2078f32de570f4a7e651166e1af72852932fda`. Lo script aggiunto e il relativo hash
sono identificati nel [rapporto macchina](emilio/giorno-01-inventario.json).
L'incremento è in working tree e il commit di consegna resta da registrare.

Inventariati 1.601 JPEG locali e collegati univocamente ai record COCO e ai
metadati sito/sensore degli autori. L'elenco RAR contiene 8.610 JPEG corrispondenti
ai nomi COCO. L'archivio è stato elencato senza estrazione. Verificati struttura
JPEG, modalità RGB e dimensioni delle 718 immagini di sviluppo. Sono state
controllate formalmente le loro 3.722 annotazioni e ispezionate nove anteprime.
Mapping per tutte le 40 categorie ricavato da un commit ufficiale fissato.

Verifica tecnica congiunta effettuata confrontando il contratto dati con codice
e rapporti di Daniel disponibili nella copia di Emilio. Restano aperti accesso
Drive, convenzione del fondo non annotato e trattamento delle sovrapposizioni.
L'ambiente dati di Emilio usa Python 3.14.8 e Pillow 13.0.0 su CPU. PyTorch è
assente localmente. **Consumo del budget di addestramento pari a zero.**

La ripetizione senza rete ha conservato gli hash di 14 artefatti. La verifica
controlla anche zero aperture di immagini test e uguaglianza dei nomi nel RAR
con il COCO. Comando, risultati, immagini, limiti e informazioni da passare a
Daniel nel [rapporto del giorno 1](emilio/giorno-01-dati-e-contratto.md).
Istruzioni nella [guida](guida-avvio.md#giorno-1-di-emilio-inventario-e-anteprime).

## 2026-12-14 — Giorno 2 di Emilio, pilota pronto per Daniel

**Responsabile** Emilio Pascadopoli, con assistenza di Codex. Commit di base
`be7247166c94907100f6327b2b1a2f5fbbb3d86b`. L'incremento è in working tree e il
commit di consegna resta da registrare. Hash dei nuovi sorgenti e configurazioni
nell'[evidenza del codice](emilio/giorno-02-codice-sha256.json).

Preparato un pacchetto di 20 immagini reali di sviluppo, 12 Bistrina/train e
8 Slano/val, con originali, maschere COCO, manifest, annotazioni selezionate e
ricevuta degli hash. Completate le ispezioni assistite dei 20 esempi. La policy
preliminare usa solo pixel annotati non ambigui. Esclusi fondo non annotato e
conflitti debris/negativi tramite `valid`. Il piccolo pilota conserva casi con
target vuoto e cavi ROV e lascia da consolidare il protocollo definitivo.

ZIP da 5.199.789 byte, SHA-256
`bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8`.
Verificati 125 hash, caso di rasterizzazione calcolabile a mano, geometria e
padding a 256 pixel. Lo ZIP è stato rigenerato identicamente byte per byte.
Il valutatore ha superato controlli numerici e una prova CLI con probabilità
artificiali, conservata negli output tecnici. Queste prove hanno consumato zero
corse di training. `pip check` superato nell'ambiente dati di Emilio.

**Stato** pacchetto disponibile localmente. Trasferimento e ricezione da parte
di Daniel da attestare. Predizioni reali, prima metrica della rete, pannello
finale e verifica congiunta del giorno 2 ancora aperti. Il
[rapporto del pilota](emilio/giorno-02-pilota-e-maschere.md) collega tutti gli
artefatti; la [consegna per Daniel](emilio/giorno-02-consegna-daniel.md) definisce
lettura e restituzione. Istruzioni nella
[guida comune](guida-avvio.md#giorno-2-di-emilio-pacchetto-pilota).

## 2026-12-14 — Nuovo pilota di Daniel sullo ZIP originale

**Responsabile:** Daniel Spedicato. Nuova corsa da zero scelta esplicitamente da
Daniel dopo la ricezione dello ZIP originale. ID `daniel-day2-pilot-002`.
Commit di base `fe8be6bd88dcaaf82b1d217bb0af3f0cb939287e`; i moduli nuovi sono
nella copia di lavoro, con hash e snapshot nell'output della corsa. Condividere
anche il commit di questo incremento prima della riproduzione da parte di Emilio.

- Configurazione: [pilot_train_day2.json](../../configs/pilot_train_day2.json),
  con descrizione del suo uso. CPU, seed 42, batch 2, 256 px, una epoca,
  massimo sei aggiornamenti, Adam a `0.001`, CE + Dice con peso 1 e smoothing
  `1e-6`, encoder congelato e pesi iniziali casuali. Soglia iniziale 0,5.
- Input: ZIP originale da 5.199.789 byte, SHA-256
  `bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8`.
  Verificati CRC, ricevuta dei 125 file e manifest; estratto senza sovrascritture
  in `outputs/pilota-ricevuto/`.
- Ricezione e risultati completi: [evidenza unica](daniel/giorno-02-pilota-originale.json).
  Include installazione, ambiente, batch, training, checkpoint, metriche,
  riproduzione e ricevuta della consegna. Tutti gli input sono Bistrina/Slano.
- Ambiente: Python 3.13.14, PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu,
  NumPy 2.5.4, Pillow 13.0.0, pycocotools 2.0.11. Installata solo la dipendenza
  mancante dal file `requirements-data.txt`; `pip check` superato. Requisito
  aggiunto anche al file Colab, senza imporre le versioni CPU a quel runtime.

**Esito tecnico:** `PASSED`. Il batch reale produce logits `[2,2,256,256]`,
target `torch.int64`, validità `torch.bool` e loss finita. Eseguiti sei aggiornamenti,
nessun batch saltato, senza consultare Slano per scegliere pesi, durata o soglia.
Conservati pesi, stato Adam e stati casuali. I parametri e le statistiche
dell'encoder coincidono con l'inizializzazione congelata.

Otto probabilità NPY `float32` 256 × 256 con padding e otto maschere PNG 0/1
1080 × 1920, riproiettate prima della soglia. `index.csv` contiene tutte e sole
le otto righe richieste. Una nuova inferenza da checkpoint, in un processo
separato e senza aggiornamenti, ha riprodotto identicamente tutti i file.
La ricarica dimostra l'inferenza dai pesi; non prova ancora la ripresa del training.

### Valutazione preliminare con il codice di Emilio

Il valutatore è stato eseguito da Daniel e ha prodotto gli otto pannelli,
ispezionati con Codex. La revisione congiunta con Emilio rimane aperta.

| Quantità | Valore |
|---|---:|
| TP / FP / FN / TN | 0 / 0 / 687.746 / 48.691 |
| IoU / Dice / recall | 0 / 0 / 0 |
| Precision | `null`, nessun pixel predetto positivo |
| Pixel validi Slano | 736.437 |
| Training, caricamento batch e checkpoint | 1,5411 s |
| Inferenza ed esportazione degli otto campioni | 1,3205 s |
| Picco di memoria del processo Python | 464.433.152 byte |

Le maschere sono vuote alla soglia iniziale. Il risultato negativo è mantenuto:
non è stata prolungata la corsa o abbassata la soglia per migliorarla. I pesi
casuali e sei passi servono alla prima verifica del percorso reale, non sono
la baseline definitiva preaddestrata. Le metriche riguardano soltanto i pixel
annotati non ambigui: il 93,4% dei pixel validi Slano è debris. Il supporto robot
è nullo; il relativo tasso di falsi positivi rimane `null`.

I tempi provengono dal piccolo pilota CPU, includono le operazioni indicate e
non sono stime delle corse complete. La memoria riguarda l'intero processo,
non soltanto i tensori. Il profilo GPU del pilota non è stato eseguito.

### Consegna pronta e attività aperte

Pacchetto `outputs/consegna-emilio-day2-pilot-002.zip`, 14.349.696 byte,
SHA-256 `96372a334cb9645cdfa2cab0bdee399e48089c47806d285c8ad862adbbd88efb`.
Verificati CRC e 59 hash interni. Contiene pesi, configurazione, codice, log,
probabilità, maschere, metriche, pannelli e attribuzione. Dettagli e comandi di
verifica nella [consegna a Emilio](daniel/giorno-02-consegna-emilio.md).
L'archivio e il file `.zip.sha256` sono ammessi da un'eccezione in `.gitignore`
per condividerli con Emilio nel prossimo commit. La ricezione resta da attestare.

Il pilota qui descritto ha consumato un addestramento. La ricarica dei pesi e
la nuova inferenza non aggiungono corse. Il budget complessivo del progetto
registra **due corse su sei: ne restano quattro**.

Restano da attestare trasferimento a Emilio, sua verifica e discussione del
pannello congiunto. Benchmark GPU eventuale e ripresa del training rimangono
nelle rispettive voci della scaletta. Le istruzioni nella guida permettono di
rieseguire inferenza e metriche senza avviare un'altra corsa.

### Pulizia degli output locali

Eliminate le copie estratte delle prove notebook del giorno 1, la simulazione
locale del salvataggio persistente, la cartella di preparazione della consegna
e la copia dell'inferenza di verifica. Prima della rimozione sono stati
verificati i CRC degli archivi e la presenza di ogni contenuto eliminato,
con identico SHA-256, negli ZIP conservati o nei relativi file di controllo.
Restano gli archivi originali, il pilota corrente con checkpoint e metriche,
il pacchetto dati estratto e i rapporti di verifica. Per rieseguire il
confezionamento servono destinazioni nuove e una nuova inferenza di verifica;
il pacchetto di consegna esistente rimane utilizzabile direttamente.

### Preparazione del profilo reale Colab

Preparati `notebooks/seaclear_pilota_colab.ipynb`, `scripts/profile_pilot.py`
e `scripts/prepare_colab_day2.py`. Il pacchetto
`outputs/colab/avvio-giorno02.zip` conserva lo snapshot del codice corrente e
i due ZIP verificati, per eseguire la prova prima del commit definitivo.
SHA-256 `d3c2ac7ade5362d4e1c07d6504e7566993cef0ac58c22a7e3dc3278e1a3860a1`.

Verificati localmente i 17 file del pacchetto, la sintassi delle cinque celle,
ricezione dati, profilo CPU, esportazione degli otto campioni e valutazione.
Pesi e buffer invariati, probabilità identiche al pilota CPU, nessun aggiornamento;
richiesta CUDA senza GPU respinta senza fallback. Evidenza:
[preparazione Colab locale](daniel/giorno-02-colab-preparazione-locale.json).
Questo controllo non attesta GPU, Colab o Drive. La voce GPU resta aperta.
Il profilo esclude Adam.step e non sostituisce la ripresa del training.
Budget complessivo invariato: due corse su sei.

Corretto il caricamento del notebook dopo il `KeyError` segnalato da Daniel:
Colab rinomina i file già presenti aggiungendo `(1)`. La cella ora individua
ZIP e SHA-256 tra i nomi restituiti dall'upload e legge lo ZIP dai byte ricevuti.
Verificati nomi normali e rinominati, rifiuto di selezioni incomplete e hash
errati, sintassi delle cinque celle. Il pacchetto di avvio resta invariato;
il suo notebook incorporato documenta la versione precedente del caricamento.
Usare il notebook aggiornato nel repository: `upload.json` nel risultato
registra la revisione del caricamento e i nomi effettivi. Prova Colab ancora aperta.

## 2026-12-14 — Profilo reale Colab T4 verificato

**Responsabile:** Daniel Spedicato. Sessione
`day2-colab-profile-20261214T215628Z-b0432d47`, snapshot di codice basato sul
commit `fe8be6bd88dcaaf82b1d217bb0af3f0cb939287e` con modifiche conservate per hash.
Il caricamento corretto è identificato da `upload-renamed-files-v2` in `upload.json`;
il notebook incluso nello snapshot di avvio conserva la versione precedente.

ZIP originale scaricato, verificato e spostato da Downloads a
`outputs/colab/day2-colab-profile-20261214T215628Z-b0432d47.zip`, con file SHA-256
adiacente. Dimensione 13.835.586 byte; SHA-256
`807964d29b091440748c42bcf75205c5119b3a7cba497386f0e5e3083db7de7a`.
Verificati CRC, elenco dei file e 51 hash della ricevuta. Archivio e SHA-256
sono ammessi da `.gitignore` per il prossimo commit condiviso con Emilio.
La sua ricezione non è ancora attestata. Il log fornito da Daniel conferma
la copia verificata anche su `MyDrive/SeaClear/outputs/`.

Evidenza completa: [profilo Colab T4](daniel/giorno-02-colab-t4.json).
Python 3.13.18, torch 2.14.1+cu130, torchvision 0.29.1+cu130, NumPy 2.4.6,
Pillow 13.0.0, pycocotools 2.0.11. Installato Jedi 0.20.2; `pip check` superato.
GPU Tesla T4 realmente utilizzata, output su `cuda:0`, memoria totale
15.637.086.208 byte. Risoluzione 256 px e batch 2 in float32.

| Misura | Valore |
|---|---:|
| Batch iniziali / batch misurati | 2 / 6 |
| Caricamento medio per batch | 0,217300 s |
| Trasferimento medio per batch | 0,001063 s |
| Forward, loss e backward medi per batch | 0,045325 s |
| Forward di validation, somma sugli otto campioni | 0,063064 s |
| Inferenza ed esportazione degli otto campioni | 1,151703 s |
| Salvataggio locale del checkpoint | 0,032552 s |
| Copia del pacchetto su Drive e verifica hash, prima dello ZIP | 0,843934 s |
| Picco di memoria tensori GPU allocata / riservata | 54.048.768 / 88.080.384 byte |

Il profilo esegue forward/loss/backward senza `Adam.step`. Non è il tempo di
un addestramento GPU completo e non permette stime affidabili a 512 px.
Il caricamento CPU pesa più del calcolo GPU in questa prova. Nessun aggiornamento;
pesi e buffer invariati. Riletto il checkpoint archiviato: coincide con lo stato
completo del pilota CPU, incluso l'ottimizzatore. Non è una prova di ripresa.

Verificati gli otto ID, NPY float32 256 × 256, riproiezione e maschere originali
1080 × 1920. Metriche ricalcolate localmente dalle probabilità archiviate:
TP 0, FP 0, FN 687.746, TN 48.691; IoU/Dice/recall 0, precision `null`.
Maschere identiche alla CPU; scarto assoluto massimo delle probabilità
`8,940697e-8`. La consegna CPU resta invariata.

Spuntata la misura GPU del giorno 2. Restano consegna tramite commit e push,
conferma e revisione con Emilio, scelta congiunta del profilo definitivo e
ripresa del training prevista al giorno 3.

Su richiesta di Daniel, ammessa nel prossimo commit l'intera cartella
`outputs/colab/`, incluso il pacchetto di avvio, per consentire a Emilio di
ripetere la prova. Istruzioni aggiunte alla consegna e alla guida comune.
La disponibilità nella copia di Emilio resta da confermare dopo commit e push.

Controllo prima del commit: aggiornate le note operative che indicavano ancora
il pilota come da eseguire. Eliminate le copie temporanee di sorgenti, dati,
checkpoint e predizioni generate dalla verifica locale del pacchetto Colab.
Conservati i rapporti `outputs/verifiche/colab-day2-locale/profilo.json`,
`metriche.json`, snapshot e log, oltre a
`outputs/verifiche/profilo-pilota-cpu-locale.json`. Gli archivi originali,
la consegna e le evidenze versionate restano intatti.

## 2026-12-16 — Chiusura tecnica congiunta del giorno 2

Nella copia di Emilio sono stati verificati SHA-256, CRC e ricevute del
pacchetto dati di Emilio e degli archivi CPU e T4 di Daniel, condivisi nei
commit `23a6e40` e `a0ff708`. Le probabilità reali sono state valutate
separatamente con il manifest originale e soglia 0,5. I risultati coincidono
con i due rapporti archiviati. Sugli otto campioni Slano si ottengono
0 TP, 0 FP, 687.746 FN e 48.691 TN. IoU, Dice e recall valgono 0.
Precision e tasso di falsi positivi sui robot restano indefiniti.

Sono stati riesaminati gli otto pannelli con assistenza di Codex. Il pannello
del checkpoint, le metriche e il controllo della consegna sono nella
[chiusura del giorno 2](emilio/giorno-02-chiusura.md). Registrato il recupero
CPU a 256 px come opzione preliminare. La revisione usa le predizioni
consegnate e lascia il budget a due corse consumate su sei. La conferma
del profilo A/B e la prova di ripresa restano al giorno 3.

## 2026-12-16 — Giorno 3 di Emilio, campione del recupero CPU

Selezione `p12-cpu-v1` congelata con seed 42 e quote proporzionali per camera.
I 20 campioni del pilota sono esclusi dallo sviluppo. I manifest separano
200 Bistrina/train, 50 Slano/val e 100 Lokrum/test. Una seconda generazione
ha riprodotto i file byte per byte e la verifica non ha rilevato JPEG identici
fra gli split. Il gruppo conservativo è il sito. Le acquisizioni disponibili
non permettono di riservare un gruppo indipendente per apprendere il gate.

Rasterizzazione COCO e validità verificate in memoria sui 250 campioni di
sviluppo, tutti con supporto dopo resize a 256 px. Su Slano risultano
9.009.753 pixel validi, di cui 8.449.896 rifiuti e zero robot. Con la stessa
policy il riferimento «tutto rifiuto» raggiunge 93,79% IoU su Slano.
Le immagini e le annotazioni di Lokrum restano riservate alla fase finale.
Dettagli, interpretazione e SHA-256 nei
[risultati del giorno 3 di Emilio](emilio/giorno-03-campione-e-maschere.md).
Il profilo definitivo A/B attende misure e configurazione di Daniel.
Corse di rete consumate da questa verifica pari a zero.

## 2026-12-16 — Daniel verifica la consegna del giorno 3

Revisionato il commit di Emilio `a455d0315cb7b7e927a3fa18259d9ac849f7e18c`:
chiusura del giorno 2, evidenze di ricezione e ricalcolo, pannello del checkpoint,
selezione del recupero CPU, codice e manifest del giorno 3, aggiornamenti al
protocollo e al piano. Il pannello è coerente con la predizione vuota già
verificata. La ricezione da parte di Emilio chiude le precedenti attività di
consegna; non serve ripetere il pilota o la prova Colab.

Eseguito nella `.venv` di Daniel `scripts/select_day3_sample.py --output
outputs/verifiche/giorno-03-ricezione-daniel`. I due CSV coincidono byte per
byte con quelli versionati; hash e quote per camera confermati. Nessuna
sovrapposizione con i 20 ID del pilota e nessun duplicato JPEG esatto tra split.
Decodificati i 250 JPEG di sviluppo: tutti RGB 1920 × 1080 e leggibili. Per
Lokrum esclusivamente selezione amministrativa e hash dei byte compressi,
senza decodifica o ispezione delle annotazioni di test.

Le cinque maschere per ciascun frame sono correttamente ancora assenti:
saranno materializzate da Emilio al giorno 4. Il manifest versionato è relativo
alla radice del repository e non può essere passato direttamente al lettore
del pilota, che risolve i percorsi rispetto alla cartella del manifest.
Il futuro pacchetto di sviluppo deve conservare gli ID e rendere coerente
questa radice, come già previsto nella consegna di Emilio.

Evidenza salvata in [ricezione dei manifest](daniel/giorno-03-ricezione-manifest.json).
Nessun aggiornamento del modello. Restano le task di Daniel del giorno 3:
ripresa verificata, misure rappresentative, scelta dei pesi iniziali e della
configurazione comune A/B. Non assegnate spunte per attività ancora da svolgere.

## 2026-12-16 — Daniel, ripresa CPU e proposta comune A/B

Implementati ripristino di modello, Adam, seed e generatori in
`src/seaclear/train.py`, con ripresa dall'ultima epoca completata. Config e
manifest devono coincidere; un checkpoint intermedio senza cursore del sampler
viene respinto. `scripts/check_resume.py` ha confrontato esecuzione continua e
interrotta/ripresa in tre processi su sole immagini sintetiche. Coincidono
esattamente pesi, Adam, loss, batch e stati casuali finali. Verificati anche i
rifiuti per config, manifest e checkpoint incompleto. Evidenza:
[ripresa sintetica](daniel/giorno-03-ripresa-sintetica.json).

Scaricati e verificati i pesi ufficiali
`MobileNet_V3_Small_Weights.IMAGENET1K_V1`. Salvato lo stato iniziale comune A/B,
prima dei passi di ottimizzazione sintetici, con SHA-256
`fde09de53659721d96b2925af5426a36964e02d486fbd58d5bfb6485dc548aad`.
Ricevuta con URL, hash completo e fonte delle condizioni d'uso.
`scripts/profile_candidate.py` ha verificato encoder e BatchNorm congelati,
decoder aggiornabile, checkpoint riletto e inferenza sul pilota.
Media dei sei batch sintetici dopo due iniziali: 0,102506 s per
forward/loss/backward/Adam; caricamento reale medio 0,148542 s/batch.
Validation di otto immagini con caricamento/forward: 1,054557 s; salvataggio
checkpoint medio 0,027961 s. Evidenza:
[profilo del candidato CPU](daniel/giorno-03-profilo-candidato-cpu.json).

Preparata `configs/baseline_ab_cpu.json`: stessa U-Net, inizializzazione,
loss e geometria, 20 epoche proposte per A e B. Stima indicativa del costo
misurato circa 21,2 minuti per due corse, circa 63,5 minuti con fattore 3.
Sono esclusi il costo Enhanced, metriche originali ed esportazione; non è
una misura completa di A/B. Servono ancora conferma congiunta, disponibilità
oraria, pacchetto di sviluppo, quasi duplicati e controlli del giorno 4.

La regressione della prova sintetica del giorno 1 è passata con loss entro
la tolleranza 1e-6 e tutti i controlli sui pixel ignorati. Rapporto in
`outputs/verifiche/giorno-03-regressione-sintetica.json`. Nessun aggiornamento
su dati reali: questa giornata non aggiunge una corsa al budget.

La [nota per Emilio](daniel/giorno-03-metodo-e-consegna.md) raccoglie decisioni,
limiti e comandi. Prima versione del pacchetto, poi sostituita ed eliminata
nel controllo prima del commit, con i seguenti dati storici:
32.513.915 byte, SHA-256
`a1539b588a0137f0483ab14ee308d07707f42b34f8ad1df1d6eb736876386426`:
CRC e 42 hash verificati; inizializzazione, checkpoint sintetici, fixture,
rapporti e sorgenti conservati. [Ricevuta](daniel/giorno-03-pacchetto-consegna.json).
ZIP e SHA-256 ammessi nel prossimo commit; ricezione di Emilio ancora da attestare.
Spuntate ripresa, misura del candidato e preparazione config; scelta definitiva
e verifica congiunta restano aperte.

Controllo finale superato: dipendenze coerenti, sintassi Python e JSON,
collegamenti dei documenti e lettura dei checkpoint direttamente dallo ZIP.
Gli hash dei sorgenti coincidono con quelli dei rapporti delle prove.
Rimossi il checkpoint artificiale usato per il test negativo e il checkpoint
successivo ai soli passi del profilo sintetico; risultati delle verifiche e
dimensioni misurate restano nei rapporti. Conservati inizializzazione comune,
due stati della ripresa e archivio di consegna verificato.

## 2026-12-16 — Scelte fissate da Daniel e chiusura tecnica del giorno 3

Daniel ha richiesto esplicitamente di fissare le scelte e completare il
controllo incrociato. Fissati CPU 256 px e batch 2, U-Net con encoder ImageNet
congelato, inizializzazione comune, CE + Dice, Adam a 0,001 e 20 epoche per
metodo, massimo 2.000 aggiornamenti. Parametri numerici invariati rispetto
alle misure già salvate; la configurazione originale della prova è conservata
separatamente in `outputs/day3-candidate-cpu/executed-config.json`.

Il [verbale tecnico](daniel/giorno-03-verifica-tecnica.md) e il
[rapporto macchina](daniel/giorno-03-verifica-tecnica.json) documentano
15 controlli superati tra consegne di Emilio e prove di Daniel: manifest,
tassonomia, siti/split, policy, profilo, inizializzazione e comparabilità A/B.
Spuntate le due voci rimaste nel giorno 3 come scelta di Daniel e verifica
tecnica incrociata nella sua copia. Il verbale non attesta una firma personale
di Emilio o una nuova ricezione, che potranno essere registrate dopo il push.
Maschere, quasi duplicati, overlay e misura sul pacchetto definitivo restano
controlli prima di A; ricetta e costo Enhanced prima di B.

Pacchetto aggiornato `outputs/consegna-emilio-day3-daniel.zip`, 32.519.319 byte,
SHA-256 `1624600b38485fa7c19e00ccd5bd68648803c891197c85613989114706b7eadc`.
Verificati CRC e 45 hash; inclusi configurazione fissata, snapshot misurato e
verbale, con inizializzazione invariata. La prima versione è stata conservata
temporaneamente e poi rimossa nel controllo prima del commit. Nessun aggiornamento del modello.

Controllo finale della consegna: inizializzazione, checkpoint di ripresa e
rapporti della prima versione coincidono con quelli della versione attuale;
la configurazione misurata è conservata byte per byte nello snapshot dedicato.
Eliminati soltanto ZIP, SHA-256 e ricevuta della prima versione superata.
Il commit deve includere lo ZIP attuale da 32.519.319 byte, il relativo SHA-256,
codice, configurazioni e le evidenze del giorno 3. La condivisione si completa
con commit e push; la ricezione di Emilio resta da registrare.

## 2026-12-16 — Preparazione del giorno 4 su fixture sintetiche

Base Git `c351585`. Aggiunti `src/seaclear/baseline.py`,
`scripts/run_baseline.py`, `scripts/check_baseline.py` e
`configs/check_baseline_day4.json`; esteso il salvataggio dei checkpoint
con metadati aggiuntivi, senza sostituire i campi della corsa.
Il percorso riusa lettore, riproiezione e metriche di Emilio.

Prova finale: `scripts/check_baseline.py --output outputs/day4-baseline-finale`.
Fixture di 6 train e 3 validation, tutte artificiali. Verificati normalizzazione
con valori analitici, rettangolo allineato, geometria orizzontale/verticale,
padding asimmetrico e riproiezione senza includere il padding. Verificati
preflight, supporto valido dopo resize, batch ignorati, training, validation
originale, migliore a IoU 0,5 e soglia finale scelta solo dopo tutte le epoche.
I tre passi effettivi per percorso sono soltanto sintetici.

Confrontati esecuzione continua e ripresa in un processo nuovo: identici pesi,
Adam, stati casuali, cronologia e migliore selezionato. Simulata l'assenza del
file migliore derivato, ricostruito dal checkpoint ultimo. Verificata anche
la finalizzazione dopo l'ultima epoca senza ulteriori aggiornamenti. Nuova
inferenza dal migliore con NPY identici. Conteggi di validation ricalcolati
indipendentemente dalle probabilità esportate.

Respinti maschere mancanti, hash errati, validità incoerente, sito di test,
percorsi esterni e sovrascrittura della corsa. Il pilota reale viene respinto
per ID diversi dai 250 congelati, senza creare la cartella di A. La verifica
del JSON fissato accetta esclusivamente la conversione LF/CRLF e continua a
rifiutare modifiche alle epoche. Nel controllo iniziale è stata individuata
e corretta la gestione dei fine riga Windows; la prova finale copre il caso.

Evidenze: [percorso sintetico](daniel/giorno-04-percorso-raw-sintetico.json) e
[regressione della ripresa](daniel/giorno-04-regressione-ripresa.json).
La regressione conferma la compatibilità del percorso del giorno 3 dopo
l'estensione del salvataggio. Nessun aggiornamento su immagini reali e nessuna
modifica alla configurazione scientifica fissata o ai formati di Emilio.

[Consegna e istruzioni](daniel/giorno-04-preparazione-raw.md).
Pacchetto `outputs/consegna-emilio-day4-preparazione.zip`, 74.847.730 byte,
SHA-256 `67fcb2d7e08849d37f0a5620a95dae4676be13be08ddf173e91f83975bbca1a0`.
Verificati CRC e 179 hash. Include fixture valida, checkpoint, predizioni,
sorgenti, rapporti e inizializzazione comune; esclude immagini reali e test.
[Ricevuta](daniel/giorno-04-pacchetto-consegna.json). ZIP e SHA-256 ammessi nel
prossimo commit; ricezione di Emilio ancora da attestare.

Spuntati controllo geometrico e predisposizione del percorso sintetico.
Restano aperti A reale, suoi log/checkpoint e verifica congiunta del giorno 4,
in attesa di maschere, quasi duplicati, overlay e misura sul pacchetto completo.

Controllo finale superato su dipendenze, sintassi, JSON, link e contenuti dello
ZIP. Rimosse le due copie intermedie della verifica e gli input volutamente
invalidi; rapporti e log intermedi conservati in
`outputs/verifiche/day4-iterazioni-locali/`. La prova finale valida e lo ZIP
restano intatti. Nessun test su dati reali è stato avviato durante la pulizia.

## Giorno 4 di Emilio — preparazione e preflight di A RAW

Il 16 dicembre 2026 la copia di Emilio ha verificato le ricevute delle due
consegne di Daniel, estratto l'inizializzazione fissata e ripetuto con esito
positivo il percorso sintetico su CPU. La prova ha confermato la ripresa esatta
e l'inferenza, con zero aggiornamenti su dati reali.

Materializzate e verificate le 1.250 maschere dei 200 JPEG Bistrina e 50 Slano.
Completato il registro P12 con 20 nuovi overlay che si aggiungono ai 20 del
pilota. Il filtro automatico su 350 JPEG ha passato 129 candidati tra split
alla verifica strutturale e nessuno è stato corroborato. Lokrum ha contribuito
solo con le impronte automatiche dei JPEG per il controllo delle contaminazioni.

Lo ZIP di sviluppo è stato rigenerato con lo stesso SHA-256. Verificati CRC,
1.504 hash, copia dei JPEG originali ed esecuzione del preflight A RAW
sulla copia estratta. Anche l'inizializzazione A/B è risultata verificata.
Il budget cumulativo resta 2/6. La chiusura congiunta attende la ricezione
nella copia di chi esegue A, l'avvio reale e la prima epoca tracciata.
[Consegna del giorno 4](emilio/giorno-04-sviluppo-e-consegna.md)
· [Rapporto dei controlli](emilio/giorno-04-verifica-sviluppo.json).

## 2026-12-16 — Daniel riceve lo ZIP originale del giorno 4

Revisionati i commit `3d4b206` e `d67f27a`: maschere, geometria, 40 overlay,
controlli delle contaminazioni e consegna originale del pacchetto di sviluppo.
Emilio ha anche verificato le nostre consegne e ripetuto il percorso sintetico.
Lo ZIP ora è effettivamente condiviso da Git; in questa ricezione non viene
rigenerato. SHA-256
`dd0b10b02ce7e94d5c84bb5b79ea8c0e6323e72d86054e1d1d9140fa8b7858f8`,
63.269.984 byte, identici alla consegna pubblicata. Confermati i due checksum,
CRC e tutti i 1.504 hash. Estratto in una cartella nuova `outputs/sviluppo-ricevuto/`.

Verificati 250 JPEG identici agli originali, COCO filtrato con 1.368 annotazioni,
40 ID distinti nel registro e relativi checksum. Riesaminati documenti e tavole
di sviluppo di Emilio, con cavo ROV, organismi e conflitti. Per duplicati e quasi
duplicati vale il controllo documentato nel suo rapporto: 129 candidati iniziali
tra split, nessuno corroborato. Questa ricezione non usa immagini di Lokrum.

Preflight locale reale PASSED: 200 Bistrina, 50 Slano, supporto originale e
ridimensionato identico a quello di Emilio, inizializzazione A/B verificata.
Provato anche il primo batch train nel modello iniziale: logits `[2,2,256,256]`,
target int64, validità bool, loss finita 1,437065 e pesi invariati. Nessun passo
di ottimizzazione e nessuna nuova corsa consumata. `pip check` superato.
Evidenza completa nella [ricezione originale](daniel/giorno-04-ricezione-originale.json);
log e rapporti intermedi in `outputs/verifiche/giorno-04-preflight-originale.*`
e `outputs/verifiche/giorno-04-batch-originale.json`.

La copia è pronta per il prossimo incremento: avvio di A RAW con config a
20 epoche e arresto dopo la prima epoca per verificare tempi, log e checkpoint.
La successiva ripresa manterrà la stessa corsa e configurazione. Il controllo
qui documentato non avvia A; le relative checklist e la chiusura del giorno 4
restano aperte fino alla prima epoca reale.

## 2026-12-16 — A RAW ufficiale, prima epoca completata

Daniel ha autorizzato l'avvio di A. Corsa `A-raw-p12-cpu-v1-seed42`, base Git
`d67f27a`, pacchetto originale estratto in `outputs/sviluppo-ricevuto/`, nota
di readiness di Emilio e inizializzazione comune del giorno 3. CPU, batch 2,
256 px, seed 42 e config a 20 epoche invariati; usato `--stop-after-epoch 1`.
Questa è A ufficiale, non un nuovo pilota. Consuma una corsa: cumulativo 3/6.

Completati 100 aggiornamenti sui 200 ID distinti Bistrina, nessun batch saltato.
Verificati encoder e buffer congelati, decoder aggiornato e Adam al passo 100.
Checkpoint ultimo/migliore riletti, con stati casuali, config, hash del manifest,
ricevuta e inizializzazione. Prima epoca 34,147902 s, di cui validation
10,159664 s; salvataggio e cronologia 0,101081 s. Ciclo ed esportazione
40,655688 s, esclusi preflight iniziale e caricamento del modello.

Validation Slano a soglia 0,5: TP 8.448.597, FP 558.000, FN 1.299, TN 1.857;
IoU 0,937910, Dice 0,967960, precision 0,938045 e recall 0,999846.
Falsi positivi bio 558.000/559.857 (99,668%); robot non definito, supporto nullo.
Il riferimento tutto rifiuto vale 0,937861 IoU, con differenza di soli
0,004914 punti percentuali: l'alta IoU preliminare riflette soprattutto il
supporto sbilanciato. Predizione quasi interamente foreground. Non modificati
iperparametri o durata; nessuna ricerca di soglia prima del completamento di A.

Nuova inferenza dal migliore in un processo distinto: identici tutti i 50 NPY
e 50 PNG, zero aggiornamenti. Il valutatore di Emilio conferma i conteggi della
validation e genera 50 pannelli. Ispezionati i casi `seaclear_04371` e
`seaclear_03924`. Corretto solo il testo del valutatore per descrivere il numero
effettivo di immagini; calcoli e formato invariati.

[Risultati e istruzioni](daniel/giorno-04-A-prima-epoca.md) ·
[Evidenza completa](daniel/giorno-04-A-prima-epoca.json).
Il packaging è stato controllato anche per nomi duplicati e poi rigenerato:
nessun cambiamento ai pesi o alle predizioni. Pacchetto finale
`outputs/consegna-emilio-A-raw-ep01.zip`, 53.086.908 byte,
SHA-256 `b6976719626a774fb963219c12d120b47b1a2caaf68a9f9bd3f5dd8b16b3b523`,
CRC e 180 hash verificati. [Ricevuta](daniel/giorno-04-A-consegna.json).
Conserva anche attribuzione, sorgenti e inizializzazione, senza duplicare il
pacchetto dati. ZIP e SHA-256 ammessi nel prossimo commit; ricezione e revisione
di Emilio restano da attestare.

Giorno 4 tecnico completato: maschere e 40 overlay di Emilio, prima epoca di A
con log/checkpoint di Daniel. Il giorno 5 proseguirà la stessa corsa dalle
epoche 2–20; non avviata una seconda corsa e non anticipata la chiusura di A.

Pulizia prima del commit: eliminata la cartella duplicata della nuova inferenza
`outputs/A-raw-p12-cpu-v1-seed42-inferenza-ep01/`, dopo avere verificato che tutti
i suoi 113 file sono conservati identici nello ZIP finale. Restano intatti
la corsa originale con checkpoint di ripresa, i dati di sviluppo e la valutazione.
Il report di nuova inferenza è incluso nello ZIP come `replay_report.json`;
per riconfezionare in futuro servirà ripetere l'inferenza, senza training,
in una cartella nuova e passarla a `package_raw_epoch.py --replay`.

## 2026-12-16 — A RAW ufficiale completata, giorno 5 di Daniel

Ripresa della stessa corsa `A-raw-p12-cpu-v1-seed42` dalle epoche 2–20,
base Git `bb443af`, configurazione del giorno 3 e pacchetto originale invariati.
Eseguiti altri 1.900 aggiornamenti: totale 2.000, 20 epoche complete e tutti
i 200 ID Bistrina distinti a ogni epoca. Nessuna nuova corsa: cumulativo 3/6.
Verificati ordine del sampler rispetto al seed, Adam al passo 2.000,
encoder e buffer congelati e stessa configurazione della prima epoca.

Migliore epoca 6 secondo IoU Slano a soglia 0,5: 0,93851112.
Dopo il completamento, la griglia fissata seleziona soglia 0,45 sul migliore:
IoU 0,93898126, Dice 0,96853052, precision 0,94264395, recall 0,99587900.
TP 8.415.074, FP 512.023, FN 34.822, TN 47.834 sui pixel validi annotati.
Il riferimento tutto rifiuto vale 0,93786100 IoU: vantaggio di soli 0,112026
punti percentuali. Falsi positivi bio 512.023/559.857 (circa 91,456%);
robot non definito, supporto nullo. Predizione foreground sul 99,587% dei pixel
delle immagini intere. Resta necessario descrivere questo limite nelle analisi.
Ispezionati nuovamente i pannelli `seaclear_04371` e `seaclear_03924`.

Somma tempi delle 20 epoche CPU: 1.071,554865 s, di cui validation 305,770842 s;
incluse scritture dei checkpoint. Somma delle due invocazioni di training
1.160,073582 s, con export e ricerca soglia, senza preparazione iniziale.
Picco osservato durante la ripresa 553.488.384 byte: massimo finale non garantito.
Tempi per batch/epoca e curva CSV conservati. Inferenza separata dal migliore:
50 NPY e 50 PNG identici byte per byte, zero aggiornamenti. Conteggi ricalcolati
indipendentemente a soglia 0,5 e 0,45, coerenti con validation e valutatore.

[Nota e istruzioni di verifica](daniel/giorno-05-A-finale.md) ·
[Evidenza completa](daniel/giorno-05-A-finale.json).
SHA-256 del migliore:
`030fde1d65e6c88e997f7b53ea6867df6139d16b87c28cc1a567b829c7ed3aa2`.
Consegna finale `outputs/consegna-emilio-A-raw-finale.zip`, 52.596.423 byte,
SHA-256 `14b17ed00adc6858d23d06cff8c346fdb29ba143fdeb9ad8b4cd67662a9ce3c1`.
CRC e 186 hash verificati; [ricevuta](daniel/giorno-05-A-consegna.json).
Include pesi, inizializzazione, predizioni, metriche, pannelli, sorgenti e log;
ZIP e SHA-256 ammessi nel prossimo commit. La consegna dell'epoca 1 resta invariata.

Completate le quattro attività di Daniel del giorno 5.

## 2026-12-16 — Chiusura tecnica congiunta del giorno 5

Emilio ha ricevuto lo ZIP finale del commit `a241142` e verificato SHA-256,
CRC e 186 hash interni. Nuova inferenza dal checkpoint migliore su CPU
con 50 NPY e 50 PNG identici agli originali, zero aggiornamenti e budget
cumulativo 3/6. Ricalcolate le metriche e confermati indipendentemente
i conteggi per tutte le 50 immagini, il supporto dei negativi e i casi
con denominatore nullo. La verifica riguarda i dati di sviluppo.

Il risultato su Slano è 93,898% di IoU, con +0,112 punti percentuali sul
riferimento tutto rifiuto. Il 91,46% dei pixel `bio` validi è ancora
predetto come rifiuto. Completati scheda dati, tabella e figura con
l'esempio qualitativo `seaclear_04371`. [Verifica di Emilio](emilio/giorno-05-verifica-RAW.md)
· [Scheda dati](../scheda-dati.md).

## 2026-12-16 — Giorno 6 di Emilio, fasce e domini

Congelate due soglie di area relativa dalle 385 istanze rifiuto rasterizzate
in training a Bistrina. Preparato il valutatore comune per A e B.
Con le probabilità di A su Slano ricostruisce i conteggi del giorno 5 e
separa telecamere, gruppo geografico e fasce. Le 216 istanze di rifiuto di
Slano sono distribuite in 113 piccole, 70 medie e 33 grandi. Tutto il supporto
valido Paralenz in Slano è annotato come rifiuto. Il supporto robot è zero
per entrambe le telecamere.

Le due copie delle predizioni A producono tabelle e rapporto identici.
Budget cumulativo 3/6. La verifica congiunta resta in attesa della ricetta
Enhanced da parte di Daniel. [Regole, tabelle e comandi di verifica](emilio/giorno-06-fasce-e-domini.md).

## 2026-12-16 — Allineamento di Daniel con il lavoro di Emilio

Controllato il commit `1399d79`: chiusura del giorno 5 e attività dati/metriche
del giorno 6 di Emilio. Nella `.venv` di Daniel sono state rigenerate le fasce
su Bistrina e le tabelle di A RAW su Slano per dominio e dimensione.
Configurazione delle fasce, righe dei CSV e tutti i 50 hash delle probabilità
coincidono con le evidenze di Emilio. Il rapporto differisce soltanto per
l'hash del sorgente con fine riga CRLF anziché LF; identità del contenuto
verificata normalizzando i fine riga. Riprodotti anche gli esempi manuali
delle metriche. Nessuna modifica ai dati o al contratto, zero aggiornamenti,
nessuna nuova inferenza, budget invariato a 3/6. Lokrum non aperto.

[Nota di ricezione e prossimo incremento](daniel/giorno-06-allineamento-emilio.md)
· [Evidenza completa](daniel/giorno-06-allineamento-emilio.json).
Il lavoro successivo di Daniel riguarda la validazione della correzione
White Balance + CLAHE e i controlli di clipping/geometria; B non avviata.

## 2026-12-16 — Giorno 6 di Daniel, validazione Enhanced

Implementata una sola ricetta deterministica: Gray World su RGB originale
con guadagni limitati a 0,8–1,25, seguito da CLAHE sul canale L di Lab uint8,
limite 2,0 e griglia 8×8. Correzione prima del letterbox condiviso con A;
annotazioni e padding non partecipano al calcolo dei guadagni. Configurazione
separata in `configs/enhancement_wb_clahe.json`, SHA-256
`f3eb01df138ca99f07b95cd1a53372d5a503a7e4d4db5f080d7f23af08fc88cb`.
Base Git `1399d79`; hash e copie dei sorgenti effettivi nel rapporto.

Aggiunto `requirements-enhancement.txt` con OpenCV headless 4.13.0.92,
installato nella `.venv` senza cambiare NumPy/PyTorch. `pip check` superato.
Verificati tutti i 200 frame Bistrina e 50 Slano: stessi ID, target, validità,
bio, robot, geometria e padding di RAW. Casi sintetici con WB e clipping
calcolati a mano, frame nero/bianco, canali nulli e dimensioni limite.
Batch Enhanced nel modello iniziale: output `[2,2,256,256]`, loss finita
1,43700838, pesi e buffer invariati, nessun backward o passo Adam.

Ispezionate cinque tavole su tutte le coppie sito/telecamera, con 15 esempi
scelti per luminosità, e i due casi segnalati dalle soglie di attenzione.
Massimo clipping WB 3,747% dei pixel in `seaclear_05157`, con riflessi rosati;
`seaclear_03964` raggiunge il 2,295%. Entrambi conservati nella consegna.
La ricetta è congelata con questi limiti; nessuna selezione tramite IoU.
Media CPU della sola correzione 0,127339 s/frame, esclusi I/O e modello.
L'audit, escluso preflight, dura 104,738482 s con controlli duplicati;
non è una misura del costo completo di B.

[Metodo, limiti e istruzioni](daniel/giorno-06-enhancement.md) ·
[Evidenza e revisione visiva](daniel/giorno-06-enhancement.json) ·
[Ricevuta della consegna](daniel/giorno-06-enhancement-consegna.json).
ZIP `outputs/consegna-emilio-day6-enhancement.zip`, 1.258.112 byte,
SHA-256 `65a3e2abd8b1d2cf204a1364fc114714899dcbb272766712b73bec6bdfd693aa`:
CRC e 27 hash interni verificati. ZIP e impronta ammessi in Git.

Completate le prime due attività di Daniel del giorno 6. Restano integrazione
e avvio di B, ricezione e revisione incrociata della ricetta da parte di Emilio.
Budget rete invariato a 3/6. Lokrum non aperto; dati, moduli e configurazione
della corsa A invariati.

## 2026-12-16 — Collegamento e avvio di B Enhanced

Esteso `run_baseline.py` con `--method B_ENHANCED`; RAW resta il default.
Modello, loss, lettore, ciclo di training, geometria, export e configurazione
comune invariati rispetto alla corsa A. Il launcher vincola ricetta e codice
all'evidenza congelata e confronta i parametri comuni con A completata.
Config effettiva, comando, Python, dipendenze, working tree e sorgenti salvati.
Base Git `1399d79`, modifiche locali non ancora committate; hash effettivi nei rapporti.

Il collaudo sintetico verifica training continuo e ripreso identici, migliore
mancante ricostruito, inferenza riprodotta, batch ignorati e rifiuto di ricetta
modificata, checkpoint del metodo errato e sovrascrittura. Verificata anche
la modalità RAW. [Collaudo](daniel/giorno-06-B-verifica-sintetica.json).

B reale avviata nella corsa `B-enhanced-p12-cpu-v1-seed42`, con arresto dopo
la prima epoca della configurazione a 20: 100 aggiornamenti, 200 ID distinti,
encoder e buffer congelati, decoder aggiornato, checkpoint riletti e 50
predizioni Slano esportate. IoU preliminare a 0,5 pari a 0,93245002.
Prima epoca 63,853245 s, di cui validation 15,282574 s; esclusi preflight
ed export finale. [Nota e ripresa](daniel/giorno-06-B-prima-epoca.md) ·
[Evidenza](daniel/giorno-06-B-prima-epoca.json).
Nuova corsa reale: cumulativo 4/6. La ripresa 2–20 mantiene lo stesso identificativo.

## 2026-12-16 — B completata e verifiche del giorno 7 di Daniel

Completate tutte le 20 epoche e 2.000 aggiornamenti; 1.900 nella ripresa,
zero nuove corse. Migliore epoca 1 a soglia 0,5; successiva griglia comune
seleziona 0,45. IoU finale Slano 0,93786100, Dice 0,96793424, precision
0,93786100 e recall 1,0. TP 8.449.896, FP 559.857, FN 0, TN 0: B coincide
con tutto rifiuto sul supporto annotato. Differenza B–A: −0,112026 punti
percentuali IoU; FP bio 100% contro 91,456% di A, robot indefinito con supporto 0.
Foreground sul 99,999974% dei pixel interi. Nessun tuning o cambio di durata
dopo il risultato; nessuna valutazione di Lokrum.

Verificati stato Adam, encoder e buffer, selezione, soglia, configurazione,
identico ordine di campionamento per tutte le epoche e parità dei supporti.
Nuova inferenza B: 50 NPY/PNG identici, conteggi indipendenti coerenti a 0,5
e 0,45. Usato il valutatore di Emilio per telecamera, gruppo e dimensione.
Ispezionati i pannelli `seaclear_04371` e `seaclear_03924`, coerenti con il
foreground quasi completo. Nuova inferenza A con il launcher aggiornato:
anche i suoi 50 NPY/PNG risultano identici alla consegna originale.

Tempi CPU B: somma epoche 1.268,243987 s, di cui validation 305,308749 s;
somma invocazioni con ricerca soglia ed export 1.333,045699 s. Esclusi
preflight iniziali. Le epoche includono caricamento, correzione e salvataggi;
le sessioni A/B sono diverse. Curve e tabella comparativa conservate.
[Risultati e istruzioni](daniel/giorno-07-B-finale.md) ·
[Verifica finale](daniel/giorno-07-B-finale.json) ·
[Comparabilità](daniel/giorno-07-confronto-AB.json).

La prova tecnica delle due viste prevista al giorno 7 usa soltanto fixture
e inizializzazione comune: batch alternato, stessa rete, due mappe ed export
verificati senza aggiornamenti. C non attivata, decisione al giorno 8.
[Evidenza tecnica](daniel/giorno-07-due-viste-sintetico.json).

Consegna `outputs/consegna-emilio-B-enhanced-finale.zip`, 53.308.229 byte,
SHA-256 `45fc5732218190ddf6542d1770fee493a2cf3062a1e6f6f1ad872aed7b96766a`:
CRC e 284 hash verificati. Include pesi, inizializzazione, predizioni, metriche,
pannelli, log, curve, sorgenti e verifiche. [Ricevuta](daniel/giorno-07-B-consegna.json).
ZIP e impronta ammessi in Git. Le consegne di A e della ricetta restano invariate.
Attività di Daniel dei giorni 6 e 7 completate; restano ricezione, revisione
incrociata e analisi degli errori di Emilio. Budget complessivo 4/6.

Pulizia prima del commit: eliminate le cartelle duplicate del ricalcolo
dei domini di B, del confronto A/B e della prova sintetica delle due viste,
dopo confronto degli hash di tutti i loro 17 file con lo ZIP finale di B.
Le copie restano anche nella corsa principale, rispettivamente in
`analisi-domini/`, `confronto-AB/` e `verifiche/due-viste/`.
Eliminati inoltre i 101 file duplicati nella sottocartella delle predizioni
della verifica aggiuntiva di A con il launcher aggiornato: tutti identici
alla consegna finale di A. Restano il rapporto di quella verifica e le sue
fonti. I percorsi originali nei comandi documentano le esecuzioni precedenti
alla pulizia; i risultati sono conservati negli archivi e nelle evidenze Git.
Nessuna rimozione dei dati, dell'inizializzazione o dei checkpoint di A/B;
conservate anche le nuove inferenze e valutazioni richieste dal controllo finale.

## 2026-12-16 — Chiusura congiunta del giorno 6 e giorno 7 di Emilio

Verificati SHA-256, CRC e ricevute degli ZIP Enhanced e B, con 27 e 284 hash.
Ripetuto l'audit cromatico su 250 frame. I risultati fotometrici per immagine,
i casi di clipping e tutti i controlli geometrici coincidono. Confermati i
100 aggiornamenti della prima epoca di B e le tabelle per dominio e dimensione.
[Verifica congiunta del giorno 6](emilio/giorno-06-verifica-congiunta.md).

Incrociati i 50 ID di Slano e i supporti A/B. Una nuova inferenza B ha riprodotto
tutte le mappe e maschere originali. Dal confronto a coppie risultano 512.023
falsi positivi biologici comuni, 47.834 presenti solo in B e 34.822 pixel di
rifiuto recuperati solo in B. La galleria include due casi di falsi allarmi, un
recupero di rifiuti e un caso Paralenz con soli positivi validi. Ripetuta su
fixture anche la prova tecnica delle due viste, con zero aggiornamenti. Budget
4/6 e Lokrum riservato. [Analisi e galleria del giorno 7](emilio/giorno-07-errori-AB.md).

## 2026-12-16 — Chiusura congiunta del giorno 7 e checkpoint tecnico del giorno 8

Ripetuti controllo di parità A/B e prova delle due viste su fixture, entrambi
superati. Le cronologie archiviate contano 20 epoche e 2.000 aggiornamenti per
metodo. Il ricalcolo a coppie riproduce le metriche dei due metodi sui 50 ID
Slano. [Chiusura congiunta del giorno 7](emilio/giorno-07-verifica-congiunta.md).

Riletti i migliori e gli ultimi checkpoint di A e B con gli hash originali.
Consolidato il confronto Slano per totale, telecamera e dimensione.
L'incrocio dei 597 file locali di Bistrina con training e pilota mostra che
tutti e tre i prefissi di acquisizione candidati sono già rappresentati nel
training. Rilevati 19 min 20 s e 22 min 13 s per le invocazioni complete
già eseguite da Daniel. Budget 4/6. La proposta di Emilio è mantenere A/B
come perimetro operativo e tenere C in attesa della decisione condivisa.
Nessun aggiornamento aggiunto e Lokrum riservato.
[Checkpoint tecnico del giorno 8](emilio/giorno-08-confronto-e-decisione.md).

## 2026-12-16 — Riscontro di Daniel sul commit aggiornato di Emilio

Controllato il commit `af51968`, con chiusura congiunta dei giorni 6/7 e
proposta tecnica del giorno 8. Ripetuto `review_day7_errors.py` sulle predizioni
originali A/B verificate e sulla nuova inferenza B già disponibile: tutte le
50 righe, le transizioni, i casi selezionati e la galleria JPEG coincidono.
Il solo hash dello script differisce per LF/CRLF, con contenuto normalizzato
identico. Confermati quattro hash dei checkpoint, risultati, tempi e conteggi
dei 597 frame Bistrina: 200 training, 12 pilota, 385 altri locali.

[Ricezione e prossimo passaggio](daniel/giorno-08-allineamento-emilio.md) ·
[Evidenza del ricalcolo](daniel/giorno-08-allineamento-emilio.json).
Nessuna correzione ai dati o ai modelli necessaria. Zero nuove inferenze o
addestramenti; budget 4/6, Lokrum chiuso. Restano da decidere C e conferma
architetturale del giorno 8. La mancanza di gruppi riservati riguarda il gate
appreso; non esclude C con fusione deterministica se si concorda il margine
di lavoro richiesto. Non registrata alcuna approvazione di Daniel sulle estensioni.

## 2026-12-16 — Decisione condivisa e avvio di C

Daniel ha successivamente riferito il consenso di Emilio a C e autorizzato
l'inizio dell'implementazione. [Decisione e specifiche prima del training](daniel/giorno-08-decisione-C.md).
Architettura definitiva U-Net con MobileNetV3-small congelato, senza nuove
architetture dopo il giorno 8. Attivate le tre viste C-RAW, C-Enhanced e media
50/50; gate appreso escluso. Configurazione aggiuntiva separata, sorgenti e
parametri effettivi salvati nella corsa sul commit di base `af51968`, con
modifiche locali tracciate per hash.

Il [collaudo sintetico](daniel/giorno-08-C-verifica-sintetica.json) verifica
training continuo e ripreso identici dopo un primo aggiornamento dispari,
migliore mancante ricostruito, batch ignorati senza avanzare vista, nove
NPY e nove PNG identici in nuova inferenza, media float32 esatta e rifiuto
di metodo o fusione errati. Regressione RAW esattamente identica allo stato
salvato prima dell'estensione del ciclo condiviso.

Prima epoca reale C verificata: 100 aggiornamenti, 50 RAW/50 Enhanced,
200 ID distinti, encoder e buffer invariati, Adam al passo 100. IoU media
preliminare 0,89046769 a soglia 0,5. La soglia resta 0,5 per tutte le viste
fino al completamento. [Evidenza della prima epoca](daniel/giorno-08-C-prima-epoca.json).
C consuma una nuova corsa: cumulativo 5/6. La ripresa prosegue le epoche
2–20 nella stessa cartella, senza aggiungere addestramenti. Lokrum chiuso.

## 2026-12-16 — C completata e consegna delle tre viste

Completate 20 epoche e 2.000 aggiornamenti di `C-shared-p12-cpu-v1-seed42`,
1.000 RAW/1.000 Enhanced. Unico migliore epoca 7, selezionato dalla IoU
aggregata della media a soglia 0,5, pari a 0,93966744. Stessa griglia A/B
sul migliore, dopo le 20 epoche: soglie C-RAW 0,50, C-Enhanced 0,30,
C-MEAN 0,45. Media float32 delle probabilità a risoluzione modello prima
di riproiezione, come fissato prima del training.

IoU finali Slano: C-RAW 0,94093675, C-Enhanced 0,93885495,
C-MEAN 0,93991214. La media supera A di 0,093088 punti percentuali ma
non supera C-RAW, che guadagna 0,195549 punti su A. FP bio rispettivamente
77,143%, 97,208%, 82,991%, con denominatore comune 559.857. Robot indefinito
per supporto nullo. Foreground intero 98,501%, 99,825%, 98,701%.
Risultati descrittivi su un solo seed e Slano; persiste lo sbilanciamento
del supporto. Ispezionati i pannelli C-RAW/C-MEAN di `seaclear_01430`.

Verificati encoder e buffer, Adam al passo 2.000, stessi parametri comuni
e ordine dei campioni di A/B, alternanza e regole di selezione. Nuova inferenza:
150 NPY/PNG identici, media esatta; conteggi indipendenti coerenti a 0,5 e alle
soglie operative. Valutazione delle tre viste con le funzioni di Emilio,
senza modificare i suoi moduli o rinominare C come A/B.

Collaudo portabile successivo: fixture ricreate e regressione RAW identica
al vero trainer precedente, recuperato dallo ZIP B verificato. Anche il
ricalcolo a partire dagli indici della consegna, senza percorsi privati di
Daniel, riproduce metriche, tabelle per domini/dimensioni e 150 pannelli.
[Risultati e istruzioni](daniel/giorno-09-C-finale.md) ·
[Verifica completa](daniel/giorno-09-C-finale.json) ·
[Portabilità](daniel/giorno-09-C-verifica-portabilita.json) ·
[Trasporto](daniel/giorno-09-C-verifica-trasporto.json).

CPU, due thread: somma epoche 1.427,002997 s, inclusi validation 519,221085 s
e salvataggi; somma invocazioni con griglia/export 1.561,315563 s, esclusi
preflight iniziali. Sorgenti e versioni effettivi nei rapporti, base Git `af51968`
con modifiche locali. SHA-256 del migliore:
`ac7a97b612d31233bd6f641a3fb6a00f40defe4a432f7b4c8d0d7a2dad785fc5`.

Consegna `outputs/consegna-emilio-C-shared-finale.zip`, 83.188.293 byte,
SHA-256 `2096b4142b7979a59fdb6837ec5f280b55e85c5d724450ad1599433afed19812`:
CRC e 580 hash interni verificati. [Ricevuta](daniel/giorno-09-C-consegna.json).
Comprende pesi unici, inizializzazione, tre indici, 150 probabilità e maschere,
pannelli, metriche, log, curve, sorgenti e verifiche. ZIP e impronta ammessi
in Git. Totale 5/6, una riserva; collaudi e inferenze aggiungono zero corse.
Lokrum chiuso. Attività di Daniel del giorno 9 verificata; ricezione,
analisi di Emilio e congelamento finale sono ancora da completare.

Pulizia prima del commit C: eliminate le due cartelle temporanee del test
di trasporto e del ricalcolo dal pacchetto ricevuto. I 155 file della prima
comprendevano metadati, indici, probabilità già identici alla consegna finale
e una ricevuta provvisoria superata dal confezionamento definitivo. I 162 file
del ricalcolo, inclusi 150 pannelli, coincidono con `evaluation/` nello ZIP.
Conservate evidenza JSON della prova, log, dati, inizializzazione, checkpoint,
cartelle della nuova inferenza e valutazione finale richieste dal controllo C.
I percorsi temporanei nei rapporti descrivono le esecuzioni precedenti alla pulizia.

## Giorno 10 — inferenza autonoma e notebook

Stato finale: incremento verificato su CPU e Colab, compresa ripresa.
Le annotazioni seguenti conservano gli esiti intermedi in ordine temporale.
Per istruzioni correnti consultare la nota di consegna aggiornata.

Daniel, base Git `3058b98` con i nuovi sorgenti: due kernel Jupyter CPU
hanno riprodotto esattamente, ciascuno, 20 NPY e 20 PNG su quattro RGB Slano
e cinque uscite A/B/C. Verificata ripartenza dalla copia persistente in un
kernel nuovo, pesi invariati, ingresso senza annotazioni o inizializzazione.
[Rapporto completo](daniel/giorno-10-inferenza-verifica.json),
[consegna e impronta](daniel/giorno-10-inferenza-consegna.json),
[istruzioni e limiti](daniel/giorno-10-inferenza-pulita.md).

Avvio condiviso `outputs/colab/avvio-inferenza-ABC.zip` (28.978.366 byte), SHA-256
`a27461d33adad7b72b37bfe11415b0860daa92af5f6e80a772e3e32c704edea3`.
Le prove con notebook eseguiti sono in `outputs/consegna-emilio-day10-inferenza.zip`
con ricevuta interna e impronta adiacente. Le versioni e i tempi effettivi
sono nei rapporti delle due esecuzioni del pacchetto di prove.

La prova reale su Colab/CUDA e la persistenza su Drive non sono ancora
verificate. Nessun aggiornamento, budget aggiuntivo zero e totale 5/6.
Nessun congelamento finale o accesso a Lokrum.

Primo avvio Colab: conflitto riportato da Daniel tra `dopamine-rl 4.1.2`
e assenza di `opencv-python`. Il notebook rimuove Dopamine, estraneo a
SeaClear, mantenendo OpenCV headless e il controllo obbligatorio delle
dipendenze. [Verifica della logica](daniel/giorno-10-correzione-dipendenze-colab.json)
con sottoprocessi intercettati; esito reale Colab ancora pendente.

Aggiornamento Colab del 2026-12-16, ore 22:58:04 UTC: Daniel riporta
PASSED su Tesla T4, 4 RGB Slano e 20 confronti, massima differenza
1,0251998901367188e-5 entro 1e-4; un pixel cambia classe entro la banda
ammessa dalla verifica. Tempi A/B/C 2,322858/2,137402/2,531172 s.
Salvataggio Drive verificato dal notebook su 109 file, ZIP SHA-256
`8fff72dc3cfd2e33ad078a592f05289eb3007fce5ff903343fcebe485233ae96`.
[Output registrato e versioni](daniel/giorno-10-inferenza-colab-esito.json).
Archivio non ancora ricevuto localmente; ripresa da nuovo runtime Colab
non ancora verificata. La correzione Dopamine è stata applicata manualmente
nel runtime: il nuovo avvio automatico resta da provare da zero.
Nessun training, budget 5/6 e Lokrum chiuso. La prova su quattro immagini
non completa l'inferenza su tutto Slano prevista dal giorno 11.

Archivio Colab ricevuto: `outputs/colab/inferenza-20261216T224903Z-1a8bf540.zip`,
33.059.723 byte. SHA-256 uguale al sidecar e all'output originale, CRC
e tutti i 109 file verificati. Ricalcolati 20 confronti, geometrie e soglie;
confermati massimo errore e unico pixel diverso, C_ENHANCED/seaclear_00057.
Tre checkpoint e RGB verificati, media C esatta.
[Verifica locale dell'archivio](daniel/giorno-10-inferenza-colab-verifica.json).
Snapshot del notebook precedente alla correzione automatica Dopamine;
prova originale valida con correzione manuale. Ripresa Colab ancora pendente.
ZIP e sidecar in `outputs/colab/` sono inclusi nella condivisione Git.

Tentativo di ripresa Colab: nuovo arresto riportato da Daniel per Dopamine.
Corretto il confronto dei metadati: `dopamine_rl`, `dopamine-rl` e
`Dopamine.RL` ora sono riconosciuti come lo stesso pacchetto. I precedenti
collaudi della cella usavano soltanto il nome con trattino. Aggiunta
regressione per underscore/punti/maiuscole; non attestare la ripresa
Colab finché non termina la sessione reale. Nessun aggiornamento della rete.

Ripresa Colab riportata da Daniel, sessione `inferenza-20261216T231043Z-5e30673a`,
2026-12-16 ore 23:12:44 UTC: Tesla T4, PASSED, quattro immagini e venti
confronti. Errore massimo 1,0251998901367188e-5 e un pixel diverso.
Tempi A/B/C 1,779235/1,441836/1,648283 s. Drive riporta 108 file verificati.
SHA-256 del secondo ZIP: `60c4a387db1c433ffa3b87afa6469b1c606506bb8b3006be98ae5b9a8dac54ed`.
[Esito registrato](daniel/giorno-10-inferenza-colab-ripresa-esito.json).
Secondo archivio da acquisire per verifica locale e confronto delle ricevute.
Rimozione Dopamine ancora manuale; installazione automatica aggiornata da
verificare separatamente. Nessun training, budget 5/6, Lokrum chiuso.

Verifica conclusiva della ripresa: secondo ZIP ricevuto in `outputs/colab/`,
33.057.095 byte, SHA-256 conforme e CRC valido; verificati 108 hash interni.
Venti probabilità e venti maschere identiche alla prima sessione, stesso
rapporto dei confronti, stessi RGB, sorgenti ripristinati e checkpoint.
Il file in meno è esclusivamente `receipt.json` dell'avvio; entrambe le
sessioni hanno la propria ricevuta persistente completa. Cambiano solo
i due rapporti di sessione e inferenza con ID, tempi e timestamp.
[Verifica dell'archivio di ripresa](daniel/giorno-10-inferenza-colab-ripresa-verifica.json).
Daniel conferma il funzionamento di Dopamine; registrata la conferma
dell'utente, senza attribuirla al contenuto dei log non presenti nello ZIP.
Incremento tecnico completato su quattro RGB Slano; inferenza completa
su Slano e congelamento finale restano attività distinte. Budget 5/6.

Revisione prima del commit: nota di consegna riordinata sullo stato finale;
confezionamento verificato anche contro notebook e requisiti superati.
Tentativo di eliminazione delle copie temporanee locali bloccato dal controllo
automatico con motivazione "blocked by policy". Nessun file eliminato da
quel tentativo; le copie restano escluse da Git. Conservati tutti gli archivi
finali, gli originali Colab e i risultati del collaudo definitivo.

## 2026-12-17 — Giorno 9 di Emilio e verifica congiunta

Ricevuta C finale con SHA-256, CRC e 580 hash verificati. La nuova inferenza
CPU riproduce 150 NPY e 150 PNG. Confermati i 50 ID, la media float32 prima
della riproiezione, l'epoca 7 e le tre soglie. Ricalcolate le metriche e
le tabelle per telecamera, gruppo e dimensione.

Sulla maschera C-MEAN fissa, entropia, disaccordo e combinato 50/50 ottengono
AUROC 0,8694, 0,7337 e 0,8460. A copertura circa 80%, l'entropia riduce il
rischio aggregato all'1,62% e mantiene il 20,84% del supporto bio, con 100%
di falsi positivi fra quei pixel. Confronto con riferimento casuale, AURC,
average precision, coperture e soglie candidate sono conservati nel rapporto.
Chiusa la verifica delle viste. Nessuna nuova corsa, budget 5/6 e Lokrum
riservato. [Verifica e analisi di Emilio](emilio/giorno-09-C-e-affidabilita.md).

## 2026-12-17 — Giorno 10 di Emilio, confronto Slano e proposta di congelamento

Rigenerate le fasce su Bistrina e le metriche per telecamera, gruppo
e dimensione delle cinque uscite di Slano. Confermate le griglie delle soglie,
le epoche selezionate e gli hash dei tre migliori checkpoint.
Consolidato il confronto Slano con il riferimento tutto rifiuto.

Verificati entrambi gli archivi della prova Colab con 109 e 108 hash interni.
Le 20 probabilità e le 20 maschere sono identiche fra le sessioni. Per la prova
scientifica si propone il profilo CPU, A/B come confronto primario, le tre
viste C come confronto secondario e Q3 con i tagli candidati di Slano.
Il verbale tiene aperti approvazione congiunta e commit finale. La verifica
completa da copia pulita resta al giorno 11. Zero nuovi addestramenti,
budget 5/6. [Verbale e impronte](emilio/giorno-10-verbale-congelamento.md).

## 2026-12-17 — Giorno 11 di Emilio, replay pulito e maschere di test

Ricostruita la consegna locale di Daniel con 848 impronte. Verificato il
congelamento `06e80f7` e ripetuti due kernel CPU da worktree pulita, ciascuno
con 250 NPY e 250 PNG identici. Ricalcolate le metriche e le dieci tabelle
su Slano, i 400 punti Q3 e i tagli congelati. Confermato anche il controllo
Colab con 11 pixel diversi, di cui uno valido.

Dopo il controllo incrociato è stato registrato l'accesso alla campagna
`p12-cpu-v1-final-v1-lokrum`. Generati 100 RGB verificati e 500 PNG binari
con il criterio approvato. Due archivi separano gli ingressi per l'inferenza
dal materiale di valutazione. Campagna pronta per le predizioni di Daniel.
Zero aggiornamenti, budget 5/6. [Prova e consegna](emilio/giorno-11-slano-e-apertura-lokrum.md).

## Revisione del commit Emilio 9cbfd9a e blocco del giorno 10

Daniel ha approvato il perimetro proposto da Emilio: confronto principale
A/B, tre viste C e Q3 secondari, riferimento CPU, gate e fusione adattiva
esclusi. Fissati checkpoint, soglie, fasce e regole in
`configs/final_protocol.json`; SHA-LF
`e1fd846743f664662ae5c3cd06a1bb2634d691fda7230fff0ae21c97959e4830`.
Ricalcolo Q3 sui 50 Slano: curva CSV e figura identiche; sole tre average
precision diverse sotto 1e-16, soglie esatte. Matplotlib 3.11.2 aggiunto
con requisiti separati e pip check superato. Nessuna modifica ai moduli
di Emilio o alle corse. [Evidenze](daniel/giorno-10-revisione-e-blocco.md).
Nuovi aggiornamenti zero, totale 5/6; Lokrum chiuso. Prima del test restano
commit effettivo e nuova prova di inferenza/valutazione su tutti i 50 Slano.

Controllo prima del commit del blocco: archivio finale, ricevuta e SHA
verificati; dipendenze coerenti. Eliminati la copia temporanea C-ricevuta,
identica alla consegna originale con 580 hash interni verificati, e il
duplicato locale del rapporto di blocco già salvato nelle evidenze.
Conservati archivi originali, checkpoint, ricalcolo Q3 e consegna per Emilio.
Per ripetere Q3, estrarre nuovamente lo ZIP C come indicato nella guida.

## Giorno 11 di Daniel: replica completa e isolata su Slano

Commit delle scelte registrato separatamente: `06e80f7f5d01208db4317401cb545c5baa7bad0e`,
protocollo immutato. Due kernel CPU nuovi hanno eseguito il nuovo notebook
sui cinquanta RGB, riproducendo 250 NPY e 250 PNG identici per esecuzione.
Tempi delle singole inferenze 24,247322 e 24,033454 s. Ricalcolate le cinque
metriche globali e per immagine con le funzioni di Emilio: coincidono con
le consegne. Anche le dieci tabelle domini/dimensioni coincidono con gli hash
di Emilio; fasce ricontrollate sui soli Bistrina.
[Rapporto e comandi](daniel/giorno-11-replay-slano.md).
[Prova dei due archivi complementari](daniel/giorno-11-trasporto-verifica.json):
tutti gli 848 file della sessione possono essere ricostruiti, senza omissioni.
Avvio in `outputs/colab/avvio-slano50-ABC.zip`, risultati e metriche in
`outputs/consegna-emilio-day11-slano.zip`, entrambi con SHA e ricevuta.
Nuova esecuzione Colab e controllo incrociato di Emilio ancora da registrare.
Nessun addestramento: totale 5/6, Lokrum chiuso.

## Giorno 11: prova completa Colab ricevuta e verificata

Sessione `slano50-20261217T100318Z-e4aaf497`, 2026-12-17 ore 10:10:36 UTC,
CPU Colab. Versioni torch 2.14.1+cpu, torchvision 0.29.1+cpu, NumPy 2.4.6,
Pillow 13.0.0, OpenCV headless 4.13.0.92. Tempi A/B/C:
8,151852 / 33,814627 / 36,417858 secondi.
Archivio 138.225.114 byte, SHA-256
`8530ee66187d9e7edebe3fa2cd9602c435727960fc5dc5129dbef0c6083ae176`,
CRC e 849 hash verificati. Ricalcolati 250 confronti, media C esatta.
Massimo scarto 1,0967254638671875e-5 entro 1e-4; 11 pixel diversi,
di cui 10 ignorati e un bio valido in C-MEAN/seaclear_00335. FP -1, TN +1
solo per C-MEAN; IoU Colab 0,9399122421288036, locale 0,9399121366928079.
Nessun riferimento scientifico sovrascritto.
[Esito completo](daniel/giorno-11-colab-esito.md),
[verifica indipendente](daniel/giorno-11-colab-verifica.json).
Per la condivisione integrale Git: due parti da 80.000.000 e 58.225.114 byte
in outputs/colab/, manifest delle parti e SHA; ricomposizione verificata
con gli stessi byte originali e rifiuto di una parte alterata. ZIP intero
conservato localmente e su Drive, escluso da Git. Nessun addestramento,
budget 5/6. Restano controllo incrociato di Emilio e registro di accesso
al test; Lokrum resta chiuso. Corretto soltanto il messaggio finale ereditato
nel sorgente del notebook, senza modificare calcolo o archivi delle esecuzioni.

Controllo prima del commit del giorno 11: verificati nuovamente tutti gli
archivi e le parti Colab. Rimossi due rapporti temporanei identici alle
evidenze o al bundle: verifica Colab finale e copia del controllo del blocco.
Conservati sessioni complete, checkpoint, metriche, pannelli e originali.
La consegna dei risultati include ora anche le evidenze Colab verificate;
il vecchio notebook di avvio resta lo snapshot effettivamente eseguito.
Il notebook sorgente differisce soltanto nel messaggio finale sul congelamento.

## Giorno 12 di Emilio — collaudo della valutazione finale su Slano

Il 2026-12-17 il valutatore ha riprodotto sui 50 frame Slano le metriche
globali delle cinque uscite e del riferimento tutto-rifiuto, le dieci tabelle
per dominio e dimensione e i 400 punti delle curve Q3. Ha generato 300 righe
per immagine e una galleria con cinque esempi selezionati automaticamente.
Le soglie di segmentazione e i tagli operativi Q3 provengono dal protocollo
congelato. Questa sessione ha usato soltanto Slano, con zero aggiornamenti e
budget 5/6. La valutazione dei 100 frame Lokrum attende l'export di Daniel.
[Comandi e controlli](emilio/giorno-12-preparazione.md) ·
[Rapporto del collaudo](emilio/giorno-12-collaudo-slano.json).

## Campagna Lokrum di Daniel dopo la consegna originale di Emilio

Base Git `c01b558`; protocollo congelato `06e80f7`. Confermati controllo
incrociato Slano e Q3 di Emilio e ricezione dello ZIP RGB originale, SHA
`757816ab7bca43475283eec80a2f3ffce77d53f7972e34ff3d1d8448425eb16a`,
32.623.104 byte e 102 hash interni. Registro di accesso salvato prima
dell'inferenza. Nessuna annotazione o maschera target test letta da Daniel.
Nuova pipeline finale collaudata prima su Slano: 250 NPY/PNG identici e
schema accettato dal valutatore di Emilio. Poi inferenza ufficiale sui
cento Lokrum, CPU due thread, batch 2, seed 42 e lato 256.
Tre migliori e cinque soglie invariati; verificati 500 NPY e PNG, geometrie
e media C float32 esatta. Tempi A/B/C 12,012819 / 37,105533 / 49,233166 s;
totale 100,457507 s.
[Consegna e istruzioni](daniel/giorno-11-inferenza-lokrum.md),
[tempi e hardware](daniel/giorno-12-lokrum-integrita-e-tempi.json).
Un kernel Jupyter nuovo riproduce 500 NPY/PNG identici alla prima inferenza;
1.651 file persistenti verificati e ripristino dei file controllato, senza
ulteriore inferenza dalla copia ripristinata. Riferimento ufficiale protetto.
Nuovo esito fisico Colab ancora da registrare. Stessa campagna, nessuna
nuova selezione e zero nuovi addestramenti: totale 5/6. Metriche di test,
Q3 finale e galleria assegnati a Emilio dopo la consegna delle predizioni.

## Riproduzione CPU Colab di Lokrum verificata

Sessione lokrum-replay-20261217T132412Z-d0769a5b, 2026-12-17 ore 13:37:50 UTC.
Torch 2.14.1+cpu, torchvision 0.29.1+cpu, NumPy 2.4.6, Pillow 13.0.0,
OpenCV headless 4.13.0.92. Tempi A/B/C 14,398981 / 50,518379 / 66,447977 s.
ZIP 255.034.760 byte, SHA-256
`3f9939d60bfbdaa2e37f20f214578ec21cbb2506444b461b010d430c21d7e234`.
CRC e 1.652 hash verificati; il file aggiuntivo rispetto alla prova locale
è receipt.json dell'avvio. Ricalcolati 500 confronti: massimo scarto
8,702278137207031e-6 entro 1e-4. Undici pixel cambiati: A 3, C-RAW 4,
C-MEAN 4, tutti nella banda numerica ammessa. Nessuna ground truth letta:
l'effetto sulle metriche test resta da valutare a Emilio.
[Esito](daniel/giorno-11-lokrum-colab-esito.md),
[verifica indipendente](daniel/giorno-11-lokrum-colab-verifica.json).
Archivio originale conservato; quattro parti e manifest/SHA condivisi in
outputs/colab/, concatenazione verificata con gli stessi byte originali.
Prima inferenza locale ufficiale e relativa consegna immutate.
Nessun aggiornamento, budget 5/6. Completata la riproduzione di Daniel;
restano valutazione e revisione finale di Emilio.

Controllo finale prima del commit Lokrum: rimossi la copia temporanea
di ripristino (643 file identici alla sessione persistente) e tre rapporti
duplicati del blocco. Una copia del controllo del blocco è ora nelle
evidenze. Conservati export ufficiale, sessioni, ZIP originali, checkpoint
e collaudo Slano. Aggiornata soltanto la confezione di consegna con istruzioni
e collegamenti portabili e prove Colab; avvio usato in Colab e predizioni
ufficiali conservano gli stessi byte. Metriche di test ancora a Emilio.

## Giorno 12 di Emilio — valutazione ufficiale su Lokrum

Il 2026-12-17, dalla consegna ufficiale di Daniel ricomposta e verificata,
sono stati valutati 100 frame e 6.237.332 pixel validi. IoU A 0,578280 e
B 0,582018, delta +0,3738 punti percentuali. B classifica tutti i pixel
validi come rifiuto, con FP bio e robot al 100%. Completate tabelle globali,
per telecamera, per fascia, Q3 e galleria con sei casi, inclusi bio e robot.
I conteggi sono stati verificati direttamente dalle maschere e due esecuzioni
hanno dato file identici. Nel replay CPU Colab gli 11 pixel cambiati sono
tutti ignorati. Tempi ufficiali verificati sul rapporto di inferenza.
Nessun nuovo addestramento, budget 5/6.
[Risultati e riproduzione](emilio/giorno-12-risultati-lokrum.md) ·
[Verifica](emilio/giorno-12-lokrum/verifica.json).

## Giorno 13 di Daniel — interpretazione dei risultati finali

Il 2026-12-17 Daniel ha controllato la consegna di Emilio del commit
`a28b715759f615ab0627e59c1e070f1aa31ee3e8`: otto hash corrispondenti,
28 file congelati invariati, stessi 100 ID per metodo, somme delle 600 righe
per immagine e 30 aggregazioni per dominio, metriche globali e soglie,
identità rischio/copertura su 400 punti Q3. Verifica aritmetica sui CSV,
senza rileggere i target o ripetere il valutatore dalle maschere.

Salvati confronto Slano/Lokrum e costi, trasferimento Q3 e interpretazione.
B supera A di 0,3738 punti di IoU ma coincide con tutto-rifiuto sul supporto
valido. Il costo osservato è 3,09 volte A per B e 4,10 volte per C a due
viste, includendo lettura, preprocessing, forward ed export. La media C è
peggiore delle due viste singole sul test. Tutti i tagli Q3 congelati
aumentano il rischio mantenuto, pur con AURC dell'entropia lievemente
migliore del casuale sull'intera curva. Nessuna nuova selezione sul test.

Il controllo di Emilio conferma che gli 11 pixel diversi nel replay Colab
sono ignorati, senza effetto sulle metriche. Script in libreria standard,
versione Python e impronte registrate nel rapporto.
[Nota e istruzioni di verifica](daniel/giorno-13-interpretazione-finale.md) ·
[Controllo](daniel/giorno-13/verifica.json).
Nuovi addestramenti e inferenze: zero. Budget invariato 5/6.
Completate le due attività di Daniel del giorno 13; discussione di Emilio
e verifica congiunta ancora da completare.

## Giorno 13 di Emilio — discussione di errori e limiti

Ricontrollate le impronte del Giorno 12, i conteggi per immagine e le
annotazioni dei casi illustrati. Il supporto valido di Lokrum è il 3,01%
dei pixel originali. Tutti i pixel robot validi provengono da Bluerobotics
HD. Il richiamo per istanza dei piccoli rifiuti supera il 99% per A e B,
mentre nei frame di sola fascia piccola i falsi positivi limitano l'IoU a
circa 0,261. Documentati copertura delle annotazioni, composizione dei
denominatori, unità di raggruppamento e portata del singolo test geografico.
Completate le due attività individuali di Emilio. Resta la conferma
congiunta del testo conclusivo e dei limiti. Budget 5/6.
[Analisi di Emilio](emilio/giorno-13-errori-e-limiti.md).

## Chiusura congiunta del giorno 13 e attività di Daniel del giorno 14

Il 2026-12-17 Daniel ha confermato conclusioni e limiti delle due note
dopo la revisione del commit di Emilio `657e298926f374609b0728c63423da874b4c7846`.
Registrata la [verifica congiunta](daniel/giorno-13-verifica-congiunta.md).
Le affermazioni su supporti per telecamera e composizione dei frame sono
state ricontrollate sui CSV: 45 frame con soli positivi validi, 6 con soli
negativi e 49 misti. Otto artefatti e 28 file congelati invariati.

Daniel ha scritto la sezione
[metodo ed esperimenti](daniel/giorno-14-metodo-ed-esperimenti.md) per la
relazione. Ha ripetuto le metriche con le funzioni di Emilio sui target
di sviluppo e sulle predizioni salvate dei 50 Slano: tutte le cinque
uscite corrispondono alle consegne, incluse metriche per immagine,
gruppi negativi, fasce e tabelle di dominio confrontabili.
[Rapporto del ricalcolo](daniel/giorno-14/ricalcolo-slano.json).

Verificati inoltre i due archivi Colab di avvio e sessione persistente,
sei parti Git, ricevute di avvio da 633 file, 1.652 hash di persistenza
e checkpoint A/B/C con le impronte del protocollo. Nessun nuovo accesso
Drive, inferenza o addestramento. Ambiente e impronte nel
[controllo del giorno 14](daniel/giorno-14/verifica.json).
[Comandi e consegna per Emilio](daniel/giorno-14-verifiche-e-consegna.md).
Completate le tre attività individuali di Daniel del giorno 14.
Restano la parte di relazione di Emilio, la sua prova del notebook e la
checklist di riproducibilità congiunta. Budget invariato 5/6.

## Giorno 14 di Emilio — bozza e riproduzione dal pacchetto condiviso

Il 2026-12-18 Emilio ha integrato dati, valutazione ed errori con il metodo
di Daniel nella [bozza della relazione](../relazione-bozza.md). Ha ricomposto
lo ZIP di avvio Lokrum dalle parti Git e verificato i 633 file. Un kernel
Jupyter CPU nuovo ha eseguito tutte le sei celle e ha prodotto 500 NPY e
500 PNG identici al riferimento. Verificati 1.652 file persistenti, lo ZIP
locale e il ripristino di 643 file. Ricalcolati i sei CSV e la galleria del
Giorno 12 a partire dal replay, con gli stessi risultati. Prova svolta su
Windows CPU, con zero aggiornamenti e budget 5/6.
[Prova e checklist](emilio/giorno-14-prova-notebook.md) ·
[Rapporto](emilio/giorno-14-notebook-verifica.json).
Entrambe le parti individuali sono completate. Resta la conferma congiunta.

## Revisione di Daniel della bozza e della prova incrociata di Emilio

Il 2026-12-18 Daniel ha rivisto il commit `ae29c19` e verificato sei righe
della tabella principale contro i CSV ufficiali, sette impronte dei risultati
e identità del notebook sorgente con quello confezionato e provato da Emilio.
Controllate sintassi delle sei celle e corrispondenza dei collegamenti locali.
La nuova esecuzione nel kernel rimane attestata dal rapporto di Emilio;
Daniel non ha ripetuto l'inferenza né richiesto un altro ZIP della sua prova.
[Revisione](daniel/giorno-14-revisione-consegna-emilio.md) ·
[Rapporto](daniel/giorno-14-revisione-consegna-emilio.json).

Daniel ha approvato esplicitamente la bozza e la checklist di riproducibilità.
Aggiornata la sola conferma a suo nome nella checklist comune; resta quella
personale di Emilio. La relazione è ancora una bozza Markdown e le 6–8 pagine
andranno verificate dopo l'impaginazione. Nessun nuovo training o inferenza;
budget invariato 5/6. Le attività del giorno 15 non sono ancora spuntate.

## Giorno 15 di Daniel — nota individuale, indice e demo preparata

Il 2026-12-18 sono state preparate la nota individuale di Daniel, la guida
di consegna attuale e la scaletta della demo. Il README aggiunge soltanto
collegamenti ai materiali; il notebook sorgente è identico a quello
confezionato e già collaudato. Nessun nuovo training o inferenza.

Il controllo documentale ha riprodotto il confronto delle sei righe
della tabella principale con i CSV ufficiali e verificato sette impronte,
le sei celle del notebook e i collegamenti dei documenti finali.
La nota conta circa 260 parole e la scaletta ha sette intervalli contigui
per 180 secondi previsti. Non sono misure di impaginazione o durata reale.
[Materiali e verifiche](daniel/giorno-15-chiusura-materiali.md) ·
[Rapporto](daniel/giorno-15-verifica-consegna.json).

Completata la prima voce individuale di Daniel del giorno 15. La prova
con Emilio e la verifica congiunta finale rimangono aperte, insieme ai
materiali finali di Emilio e alla sua conferma della checklist del giorno 14.
Gli asset dei target per il ricalcolo dovranno essere accessibili al
destinatario insieme alle predizioni e alle istruzioni. Budget sempre 5/6.

## Verifica congiunta del Giorno 14 e materiali di Emilio del Giorno 15

Il 2026-12-18 hanno approvato Emilio e Daniel la stessa bozza `ae29c19`
e la checklist già verificata. Le due dichiarazioni e l'impronta della bozza
sono nella [verifica congiunta](emilio/giorno-14-verifica-congiunta.md).

Emilio ha impaginato la relazione in sei pagine A4 e le due note in una
pagina A4. La relazione include la galleria ufficiale e la figura
rischio-copertura derivata dai CSV del Giorno 12. Verificate pagine,
figure e tabelle. La prova tecnica della traccia di Emilio ha usato una
lettura sintetica in italiano, con tutti e quattro gli interventi dentro
gli intervalli assegnati. [Materiali](emilio/giorno-15-chiusura.md) ·
[Traccia e tempi](emilio/giorno-15-prova-orale.md).

Completate le voci individuali di Emilio. Restano la prova effettiva con
entrambi, l'accesso del destinatario al pacchetto di valutazione e il
controllo finale comune. Nessuna inferenza o addestramento. Budget 5/6.

## Revisione di Daniel dei PDF e dei materiali finali di Emilio

Il 2026-12-18 Daniel ha controllato il commit `88456b7`: relazione di sei
pagine A4 e note in una pagina A4, ciascuna completa nella propria metà.
Confrontati i testi delle note con i sorgenti e controllati visivamente
rendering, tabelle, galleria e figura rischio–copertura. I PDF originali
non sono stati rigenerati. Il lettore PDF è installato soltanto in
`outputs/verifica-pdf-tools/`, fuori dall'ambiente delle corse.

Il controllo conserva hash dei PDF e della figura, versione del lettore,
confronto dei valori della tabella principale, hash dei risultati e
identità del notebook. [Revisione e ripetizione del controllo](daniel/giorno-15-revisione-emilio.md) ·
[Rapporto](daniel/giorno-15-revisione-emilio.json).
Le precedenti indicazioni su conferma di Emilio e impaginazione sono
superate dalla sua consegna e dalla revisione corrente.

Il pacchetto di valutazione Lokrum e il suo SHA restano assenti nella
copia di Daniel: disponibili soltanto gli ingressi RGB. Occorre condividere
l'originale verificato da Emilio e controllare l'accesso del destinatario.
Restano la demo effettiva con entrambi e la verifica finale comune.
Nessun training o inferenza, budget invariato 5/6.

## Ricezione del pacchetto Lokrum e ricalcolo finale di Daniel

Il 2026-12-18, ricevuti ZIP e SHA condivisi dal commit `7b404ff`, Daniel ha
verificato dimensione 33.288.642 byte, impronta originale, CRC, tutti i
605 hash della ricevuta e 606 file estratti, inclusa la ricevuta. Cento ID
test univoci e maschere originali conservate senza rigenerazione.

Eseguito il valutatore condiviso sulle predizioni ufficiali già salvate.
Cinque CSV e la galleria coincidono byte per byte con gli originali.
Tre average precision nella sintesi Q3 differiscono soltanto fino a
1,6654e-16; tutte le altre celle, soglie e curve coincidono. Il rapporto
differisce solo nell'hash del sorgente per CRLF rispetto a LF: il contenuto
normalizzato coincide. Le differenze e gli hash sono registrati nel
[rapporto della ricezione](daniel/giorno-15-ricezione-valutazione.json).
[Comandi e risultati](daniel/giorno-15-ricezione-valutazione.md).

Gli asset dei target sono ora presenti anche nella copia di Daniel e in Git.
Le precedenti note di assenza sono superate. Rimangono la demo effettiva
con entrambi e la verifica congiunta finale. Nessun nuovo training o
inferenza, budget sempre 5/6.

## Collaudo della guida in parole semplici — Daniel, 19 dicembre 2026

Letta integralmente la guida del commit `6f34cde`. Esportati in una copia
isolata 353 file tracciati, inclusi sorgenti e soli pacchetti necessari.
Ricomposti avvio e predizioni dalle parti Git e verificati 1.042 file
della consegna delle predizioni e 605 file del pacchetto di valutazione.

Creato da zero un ambiente dati Python 3.13.14 con NumPy 2.5.4, Pillow
13.0.0 e pycocotools 2.0.11, senza PyTorch. Import e `pip check` superati;
il comando di ricalcolo della guida riproduce i risultati dei 100 Lokrum,
con i soli scarti AP e il metadato dei terminatori già documentati.
PDF, note, galleria e figura si aprono dalla copia isolata.

Eseguite tutte le sei celle del notebook in un kernel Jupyter locale nuovo,
usando l'ambiente CPU del progetto e il solo pacchetto di avvio condiviso:
500 NPY e 500 PNG identici, 1.652 file persistenti verificati. Il notebook
eseguito è in `outputs/verifica-guida-daniel-20261219/notebook-eseguito.ipynb`.
Nessun nuovo accesso Colab o montaggio Drive in questo collaudo.

Aggiunto alla guida il percorso del notebook già eseguito nella copia di
Daniel. Spuntato soltanto il controllo tecnico dei materiali apribili;
demo con entrambi e accesso dell'account del docente restano aperti.
[Feedback pronto per Emilio](daniel/feedback-guida-parole-semplici.md) ·
[Rapporto del collaudo](daniel/verifica-guida-parole-semplici.json).
Riproduzione della stessa campagna, nessuna nuova selezione o modifica dei
pesi e zero aggiornamenti. Budget di addestramento invariato 5/6.

## Revisione della documentazione pre-esame — 31 dicembre 2026

Daniel ha letto i cinque commit successivi a `34cb31b`, fino a `8c71e97`:
guida ai test, relazione LaTeX, guida illustrata e nuove figure. Nessuna
modifica ai sorgenti scientifici; i 28 file congelati corrispondono agli hash.
La relazione attuale ha otto pagine A4 totali, la guida di ripasso 33 e
le note individuali una. Tabelle ed esempi puntuali verificati sulle
predizioni e maschere originali. Rigenerate in isolamento le undici figure:
pixel identici ai materiali pubblicati. Nessun PDF originale sovrascritto.

Sistemate le istruzioni iniziali che presumevano nome della cartella e
presenza di `.venv-data`; verificata la sintassi di otto blocchi PowerShell
e il comando Jupyter con l'interprete di Daniel. Il controllo dei documenti
ora verifica anche la tabella LaTeX e il PDF attualmente indicato per l'invio.
Precisata la distinzione fra relazione attuale, PDF storico e guida di ripasso.

[Esito, precisazioni e preparazione orale](daniel/revisione-pre-esame-20261231.md) ·
[Controllo documentale](daniel/revisione-documentazione-20261231.json) ·
[Riscontri numerici e figure](daniel/riscontri-pre-esame-20261231.json).
Non ripetuti training o inferenza; budget sempre 5/6. Restano da registrare
la demo con entrambi e l'effettivo accesso del destinatario alla consegna.
