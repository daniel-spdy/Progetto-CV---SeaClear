# Guida di avvio e verifica SeaClear

Tutti i comandi vanno eseguiti dalla radice del repository.

## Ambiente locale CPU

Dalla radice del repository, con Python 3.13.14 su Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.\.venv\Scripts\python.exe scripts/check_environment.py --output outputs/verifiche/ambiente-locale.json
```

Se `.venv` esiste già, saltare la sua creazione. Non occorre attivarla:
i comandi indicano sempre il suo interprete. Anche nell'IDE selezionare
`.venv/Scripts/python.exe`. La cartella è esclusa da Git.

[requirements-cpu.txt](../../requirements-cpu.txt) fissa le dipendenze del profilo
Windows CPU e l'indice ufficiale di installazione. La procedura segue le
[istruzioni PyTorch](https://pytorch.org/get-started/locally/).
In Colab mantenere la coppia PyTorch/torchvision del runtime e registrarne
separatamente le versioni.

Lo script registra interprete, piattaforma, versioni, import, esito di `pip check`
e verifica dei tensori sui dispositivi disponibili. Non installa pacchetti.
Un codice di uscita 1 indica controlli da risolvere; il rapporto viene comunque
salvato. Le verifiche locali non certificano un runtime Colab.

## Prova sintetica

Con la `.venv` pronta, dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --report outputs/verifiche/batch-sintetico.json
```

Il comando legge [configs/smoke_synthetic.json](../../configs/smoke_synthetic.json),
genera i campioni in `outputs/day1-synthetic-cpu/` e verifica lettura, modello,
loss e gradienti senza aggiornare i pesi o utilizzare dati reali.
Configurazione, criteri di verifica, limiti ed evidenze salvate sono descritti
nel [registro](registro-esperimenti.md).

Per la verifica di Emilio:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --responsible "Emilio Pascadopoli" --report outputs/verifiche/batch-sintetico-emilio.json
```

`outputs/` contiene artefatti rigenerabili ed è esclusa da Git. Una nuova esecuzione
sostituisce il rapporto indicato e rigenera i file sintetici con gli stessi nomi.
Dopo la verifica, conservare le evidenze pertinenti nella propria cartella
`Documenti/evidenze/daniel/` o `Documenti/evidenze/emilio/` e
aggiungere la relativa voce al registro, con commit, configurazione, file prodotti
e istruzioni di verifica. Condividere il commit con Emilio; i campioni sintetici
si rigenerano senza trasferimenti separati.

## Google Colab: ambiente e prova sintetica

1. Committare e pubblicare su GitHub l'incremento che contiene il notebook e gli
   script aggiornati. Copiare l'hash completo con `git rev-parse HEAD`.
2. Aprire [Colab](https://colab.research.google.com/), scegliere File → Carica
   notebook e caricare [seaclear_colab.ipynb](../../notebooks/seaclear_colab.ipynb).
   In alternativa aprirlo da GitHub dopo il push.
3. Da Runtime → Cambia tipo di runtime scegliere CPU o GPU. In C01 inserire in
   `CODE_REF` l'hash completo del commit appena pubblicato e indicare il proprio
   nome in `RESPONSIBLE`. Il repository deve essere accessibile dal runtime;
   non inserire credenziali nell'URL o nel notebook.
4. Lasciare `DEVICE_REQUEST="auto"` per usare CUDA quando disponibile, altrimenti
   CPU. `DEVICE_REQUEST="cuda"` richiede invece una GPU utilizzabile e fallisce
   esplicitamente se manca. I rapporti registrano anche il dispositivo reale di
   modello, input e output, nome GPU e memoria quando disponibili.
5. Lasciare `USE_DRIVE=True` in Colab e configurare `DRIVE_SUBDIR` per una cartella
   persistente accessibile anche a Emilio. Autorizzare il montaggio richiesto dal
   servizio ed eseguire C01–C06 in ordine. Con `USE_DRIVE=False`, scaricare ZIP e
   file SHA-256 dalla C06 e verificarne la presenza sul computer prima di chiudere
   il runtime. La cartella `/content` non costituisce un salvataggio persistente.
6. Conservare cartella o ZIP della sessione: `session.json`, `environment.json`,
   `synthetic.json`, configurazione effettiva, log, snapshot del codice e fixture.
   Con Drive viene salvata anche una ricevuta con gli hash dei file copiati, poi
   riletti per verificarne l'integrità. Verificare che Emilio acceda alla cartella.
7. Aggiungere l'esito effettivo al [registro](registro-esperimenti.md) e conservare
   i rapporti nella propria cartella `Documenti/evidenze/daniel/` o
   `Documenti/evidenze/emilio/`, con nomi che distinguano
   sessione e dispositivo. Spuntare Colab nel piano solo dopo una vera esecuzione
   nel servizio e il salvataggio delle evidenze.

Il notebook richiama gli stessi script usati in locale; non installa dipendenze
del profilo Windows CPU. La cella C03b installa le sole integrazioni dichiarate in
[requirements-colab.txt](../../requirements-colab.txt), con `jedi==0.20.2` e
`pycocotools==2.0.11` per i controlli del pilota reale,
conservando PyTorch/torchvision preinstallati. Salva `runtime-install.json` e il
log dell'installazione; C04 registra anche le versioni di IPython, Jedi e Parso
nel campo `runtime_utilities`. La versione di Jedi è fissata in base al rapporto
originale della seconda prova Colab; le dipendenze indirette effettive vengono
registrate con ciascuna sessione.
Il file Colab non va installato nella `.venv` CPU per queste prove.
Se gli import
falliscono, esaminare `environment.log`; installare solo le utilità mancanti in
una cella dedicata, conservando la coppia PyTorch/torchvision del runtime. Conflitti
preesistenti di `pip check` vengono conservati e segnalati separatamente: prima
delle corse reali vanno esaminati. I risultati con queste note non equivalgono a
un ambiente senza conflitti.

La prova non esegue aggiornamenti dei pesi e non scarica pesi preaddestrati. C05
salva la configurazione effettiva e sincronizza i tempi CUDA. Su CPU il determinismo
è rigoroso; su CUDA è abilitato `warn_only=True` per il backward bilineare, con
avvisi in `synthetic.log`. Questa impostazione è esplicita nel rapporto e non
garantisce identità numerica fra esecuzioni o hardware. Riferimenti:
[determinismo PyTorch](https://docs.pytorch.org/docs/stable/generated/torch.use_deterministic_algorithms.html)
e [risorse e persistenza Colab](https://research.google.com/colaboratory/faq.html).

Dopo un riavvio rieseguire da C01 usando lo stesso commit. Ogni esecuzione genera
un nuovo ID; per verificare la copia precedente, impostare `PREVIOUS_RUN_ID` nella
C07 e rileggerne gli hash. Questa rilettura verifica i file salvati, non la ripresa
di un training: checkpoint e ripresa saranno implementati al giorno 3.

### Verifica locale del notebook

Non richiede Jupyter: compila le celle Python, ne esegue il percorso locale,
controlla copia e rilettura dei file e confronta la loss CPU con il riferimento.

```powershell
.\.venv\Scripts\python.exe scripts/check_colab_notebook.py
```

Rapporto e log vengono salvati in `outputs/verifiche/`. L'esecuzione locale non
certifica Colab, il montaggio Drive o il percorso CUDA. I risultati di questa
preparazione sono nel registro, non nel README.

## Giorno 1 di Emilio, inventario e anteprime

Il controllo dati richiede Python e Pillow. Nella copia di Emilio è stato eseguito
con Python 3.14.8 e Pillow 13.0.0, già disponibili, su CPU. L'ambiente modello
descritto sopra è separato e resta da predisporre sulla sua macchina.

```powershell
python scripts/audit_day1.py --fetch-sources --list-archive
```

Il comando scarica tre piccoli file dal repository ufficiale al commit fissato,
legge il COCO locale, costruisce l'inventario e genera nove anteprime di sviluppo.
`--list-archive` elenca il RAR con `tar`, senza estrazione. Se il dataset è altrove,
passare `--dataset-root "percorso"`. Per cambiare destinazione usare `--output`.
Gli output vanno conservati esternamente al dataset originale. Una ripetizione
usa gli stessi nomi e sostituisce gli artefatti nella destinazione indicata.

Per ripetere usando le fonti già in cache, omettere `--fetch-sources`.
Il codice degli autori viene letto con il parser AST per ricavarne il dizionario
delle categorie. Le immagini aperte e i controlli sulle annotazioni riguardano
Bistrina e Slano. L'inventario amministrativo comprende anche i siti esclusi.

I risultati sono in `outputs/giorno-01-dati/`. Il file `controllo-visivo.csv`
generato parte con lo stato `da_ispezionare`. Dopo l'ispezione, annotare l'esito
in una copia personale datata, conservando i rapporti macchina originali.
La selezione delle nove anteprime avvia il controllo dei 20 esempi di sviluppo
previsto entro il giorno 2. Le regole di maschera e il manifest pilota saranno
preparati nel prossimo incremento.

Evidenze verificate nel [rapporto di Emilio](emilio/giorno-01-dati-e-contratto.md),
con collegamenti a inventario, tassonomia, controlli, tavole e contratto iniziale.

## Giorno 2 di Emilio, pacchetto pilota

L'ambiente dati dedicato, verificato con Python 3.14.8, contiene NumPy, Pillow e
pycocotools. Si può predisporre dalla radice con questi comandi.

```powershell
python -m venv .venv-data
.\.venv-data\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv-data\Scripts\python.exe scripts/prepare_pilot.py
.\.venv-data\Scripts\python.exe scripts/check_pilot.py --root outputs/giorno-02-pilota/pacchetto --report outputs/giorno-02-pilota/verifica.json
```

Se l'ambiente esiste già, usare il suo interprete. Per rigenerare il pacchetto,
scegliere una destinazione nuova con `--output`. Lo script conserva le directory
preesistenti e rifiuta output interni al dataset originale. La copia COCO e il
mapping devono coincidere con gli hash registrati. I 20 ID sono in
[pilot_day2.json](../../configs/pilot_day2.json).

Il pacchetto `outputs/giorno-02-pilota/pacchetto-pilota.zip` è condiviso tramite
Git dal commit `23a6e40`, come eccezione per questo specifico artefatto. Sono
inclusi anche la consegna di Daniel e l'intera cartella `outputs/colab/`;
gli altri output e `.venv-data` restano esclusi da Git. Le copie di consultazione dei
metadati, le tavole e gli esiti delle verifiche sono nella cartella personale
di Emilio. L'esecuzione deve usare il manifest contenuto nel pacchetto.

Il [rapporto del giorno 2](emilio/giorno-02-pilota-e-maschere.md) descrive regole,
supporto delle maschere e limiti. La [consegna per Daniel](emilio/giorno-02-consegna-daniel.md)
specifica come leggere il pilota e restituire gli otto file di probabilità di
Slano. Il 16 dicembre 2026 Emilio ha verificato la ricezione e ricalcolato
metriche e figure dalle predizioni CPU e T4. I comandi per ripetere il ricalcolo
sono nella [chiusura del giorno 2](emilio/giorno-02-chiusura.md#riproduzione-delle-metriche).

## Giorno 2 di Daniel, ricezione e pilota reale

Il profilo locale usa `requirements-cpu.txt` per il modello e
[requirements-data.txt](../../requirements-data.txt) per il lettore reale. Nella
`.venv` già verificata di Daniel, NumPy e Pillow hanno le stesse versioni del file
dati: l'integrazione aggiunge solo pycocotools. Non occorre creare `.venv-data`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/receive_pilot.py
.\.venv\Scripts\python.exe scripts/check_pilot.py --root outputs/pilota-ricevuto --report outputs/verifiche/pilota-ricevuto.json
```

`receive_pilot.py` verifica lo ZIP originale e i 125 hash condivisi da Emilio
prima di estrarlo. La cartella `outputs/pilota-ricevuto/` deve essere nuova; se
il pacchetto è già stato ricevuto e verificato, saltare l'estrazione. Non
ricostruire o sovrascrivere lo ZIP tracciato. La verifica del pacchetto può essere
ripetuta senza aggiornare alcun peso.

### Training del pilota

La configurazione [pilot_train_day2.json](../../configs/pilot_train_day2.json)
spiega lo scopo della corsa e fissa manifest, seed, dimensione, batch, loss,
ottimizzatore e limite di aggiornamenti. L'ID `daniel-day2-pilot-002` identifica
il pilota tecnico sul pacchetto originale. Il comando seguente è già stato
eseguito: non rilanciarlo
per riprodurre le predizioni. La cartella esistente ne impedisce la sovrascrittura.

```powershell
.\.venv\Scripts\python.exe scripts/run_pilot.py
```

Il programma verifica il batch reale prima dell'ottimizzazione, poi esegue al
massimo sei aggiornamenti CPU su Bistrina. Salva log, configurazione effettiva,
snapshot del codice, checkpoint con ottimizzatore e stati casuali, probabilità
NPY e maschere PNG di Slano. Slano non sceglie checkpoint, durata o soglia.
Le inizializzazioni restano casuali e l'encoder congelato per questa prova tecnica;
i pesi preaddestrati e la configurazione definitiva A/B saranno fissati al giorno 3.

### Inferenza e valutazione senza training

Da un processo nuovo, ricaricare il checkpoint e scegliere una cartella di output
nuova. Le probabilità rimangono a 256 × 256 con padding; le maschere PNG 0/1 sono
riproiettate alla geometria originale prima della soglia 0,5.

```powershell
.\.venv\Scripts\python.exe scripts/run_pilot.py --checkpoint outputs/daniel-day2-pilot-002/checkpoint_last.pt --output outputs/verifica-checkpoint-002
.\.venv\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/pilota-ricevuto --predictions-index outputs/daniel-day2-pilot-002/index.csv --output outputs/verifica-metriche-002 --size 256 --threshold 0.5
```

La modalità `--checkpoint` esegue soltanto inferenza: non aggiunge una corsa al
budget. La ricarica dei pesi non prova ancora la ripresa del training; quella
verifica resta nella scaletta del giorno 3.

### Consegna a Emilio

`scripts/package_pilot.py` raccoglie checkpoint, indice, probabilità, maschere,
log, codice effettivo, configurazione, metriche, figure e attribuzione. Verifica
lo ZIP dopo averlo scritto e produce il relativo SHA-256. La cartella e lo ZIP
di destinazione devono essere nuovi. I percorsi predefiniti corrispondono alla
corsa 002 e alle sue cartelle di valutazione e riproduzione.

```powershell
.\.venv\Scripts\python.exe scripts/package_pilot.py
```

Il pacchetto `outputs/consegna-emilio-day2-pilot-002.zip` e il suo file
`.zip.sha256` sono condivisi dal commit `a0ff708` tramite un'eccezione in
`.gitignore`. La ricezione è documentata nella chiusura del giorno 2.
La [nota di consegna](daniel/giorno-02-consegna-emilio.md) contiene
percorso, hash, formato dei file e comandi di verifica. Gli esiti sono nel
[registro](registro-esperimenti.md) e nell'evidenza personale di Daniel.

## Giorno 2 di Daniel: profilo reale su Colab

Aprire [seaclear_pilota_colab.ipynb](../../notebooks/seaclear_pilota_colab.ipynb)
da File → Carica notebook in Colab e selezionare un runtime GPU. Questo notebook
usa lo snapshot della copia di lavoro, quindi permette la verifica prima del
commit finale. Il notebook del giorno 1 resta dedicato alla prova sintetica.

Il pacchetto viene preparato dal seguente comando, che verifica anche i due ZIP
originali e conserva commit di base, stato della copia di lavoro e hash dei sorgenti:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_colab_day2.py
```

In Colab eseguire le cinque celle in ordine. Alla prima richiesta selezionare
insieme `outputs/colab/avvio-giorno02.zip` e il suo `.zip.sha256`. Autorizzare
il montaggio di Drive. Non installare il profilo CPU: il notebook aggiunge
soltanto le dipendenze Colab e richiede un `pip check` senza conflitti.

Il profilo usa il checkpoint locale già verificato e lo stesso manifest.
Misura due batch iniziali e sei batch reali Bistrina con forward, loss e backward,
senza eseguire `Adam.step`. Verifica che pesi e buffer restino identici, poi
esporta gli otto campioni Slano e calcola le metriche. Registra GPU, memoria,
versioni, caricamento, trasferimento, tempi di calcolo, inferenza, salvataggio
locale e copia verificata su Drive. Non attesta un training GPU completo né la
ripresa dell'ottimizzatore; il tempo di aggiornamento Adam non è incluso.
Non consuma un'altra corsa e non sostituisce la configurazione definitiva A/B.

Il risultato atteso è `COLAB_REAL_PROFILE_PASSED`. Scaricare lo ZIP
`day2-colab-profile-...zip` e il relativo `.sha256` in `outputs/colab/`.
Gli stessi file rimangono in `MyDrive/SeaClear/outputs/`. Prima di spuntare la
voce GPU importare e verificare localmente l'archivio, salvare l'evidenza nella
cartella di Daniel e aggiornare registro e piano. Un eventuale errore non va
risolto riavviando il training: il notebook non esegue aggiornamenti.

La sessione reale T4 del 14 dicembre 2026 è stata importata e verificata:
[evidenza completa](daniel/giorno-02-colab-t4.json). Il suo ZIP originale
`outputs/colab/day2-colab-profile-20261214T215628Z-b0432d47.zip` e il relativo
SHA-256 sono condivisi dal commit `a0ff708` e verificati nella copia di Emilio.
Lo stesso commit contiene il pacchetto di avvio e l'archivio del giorno 1.

## Giorno 3 di Emilio, selezione del campione CPU

Per riprodurre le liste congelate a partire dall'inventario versionato e dalla
copia locale dei dati, eseguire dalla radice con una destinazione nuova.

```powershell
.\.venv-data\Scripts\python.exe -X utf8 scripts/select_day3_sample.py --output outputs/giorno-03-manifest-riproduzione
```

Il riepilogo conferma 200 immagini di Bistrina, 50 di Slano e 100 di Lokrum.
Confrontare i checksum con [p12-cpu-v1.sha256](../../manifests/p12-cpu-v1.sha256).
Lo script seleziona per metadati e controlla i duplicati esatti sui byte JPEG.
Il [rapporto di Emilio](emilio/giorno-03-campione-e-maschere.md) descrive i
percorsi, i gruppi e il trattamento dei pixel. Il giorno 4 userà soltanto il
manifest di sviluppo per generare e verificare i derivati.

## Giorno 3 di Daniel: ripresa e configurazione A/B

Risultati, scelte e limiti nella [nota di metodo e consegna](daniel/giorno-03-metodo-e-consegna.md).
Le verifiche usano la `.venv` CPU esistente; non richiedono altre dipendenze.
Con destinazioni nuove, dalla radice:

```powershell
.\.venv\Scripts\python.exe scripts/check_resume.py --output outputs/verifica-ripresa-day3
.\.venv\Scripts\python.exe scripts/profile_candidate.py --output outputs/verifica-candidato-day3
```

Il primo comando usa solo fixture sintetiche e tre processi per confrontare
training continuo e ripreso. Il secondo scarica i pesi ufficiali ImageNet
quando mancano in cache, misura Adam su fixture e caricamento/inferenza sul
pilota in `outputs/pilota-ricevuto/`. Non aggiorna il modello su dati reali.

La configurazione `configs/baseline_ab_cpu.json` contiene le scelte fissate
da Daniel, con [verifica tecnica incrociata](daniel/giorno-03-verifica-tecnica.md).
Non è il comando di avvio delle baseline. Lo script `run_pilot.py` resta dedicato
al pilota del giorno 2: non usarlo per avviare A/B con questa configurazione.
La ripresa verificata in `train_epochs` è a fine epoca su CPU, con ripristino
di Adam e degli stati casuali. L'incremento del giorno 4 collega la selezione
su validation al percorso RAW e la verifica su fixture; il pacchetto reale
resta necessario per avviare A.

Il pacchetto `outputs/consegna-emilio-day3-daniel.zip` conserva sorgenti,
rapporti, fixture, checkpoint sintetici e inizializzazione A/B. È ammesso nel
prossimo commit insieme al suo SHA-256. Emilio deve estrarlo in una cartella
nuova e verificare `receipt.json`; la struttura interna conserva i percorsi
del repository. La nota di consegna indica hash dell'inizializzazione,
tempi misurati, decisioni fissate e controlli del giorno 4 prima delle corse ufficiali.

## Giorno 4 di Daniel: preparazione di A RAW

La [nota del giorno 4](daniel/giorno-04-preparazione-raw.md) descrive prove,
artefatti, prerequisiti per Emilio e collegamento al pacchetto definitivo.
Per ripetere il percorso sintetico nella `.venv` CPU con i requisiti dati:

```powershell
.\.venv\Scripts\python.exe scripts/check_baseline.py --output outputs/verifica-raw-day4
```

Usare una cartella nuova. Servono l'inizializzazione comune del giorno 3 e il
pilota gia estratto. La prova genera solo fixture, usa quelle per i passi Adam
e verifica che il pilota non possa avviare A ufficiale. Nessuna corsa reale
parte da questo comando. Il pacchetto di consegna include checkpoint e
predizioni sintetiche e permette a Emilio di ripetere il controllo.

`scripts/run_baseline.py` controlla per default soltanto il pacchetto passato
con `--data-root`. Il training reale richiede `--train`, output nuovo e il
riferimento `--readiness-evidence` alla nota dei controlli del giorno 4.
La ripresa richiede l'ultimo checkpoint nella stessa cartella; la sola inferenza
usa `--predict-from` e un output nuovo. Le condizioni e i limiti sono nella nota:
non applicare questi comandi a un pacchetto incompleto per iniziare A in anticipo.

## A RAW: prima epoca reale completata

La [nota della prima epoca](daniel/giorno-04-A-prima-epoca.md) documenta la
corsa `outputs/A-raw-p12-cpu-v1-seed42/`, ferma dopo la prima epoca della
configurazione a 20. Sono verificati dati reali, 100 aggiornamenti, log,
ultimo/migliore, nuova inferenza e ricalcolo delle metriche sui 50 ID Slano.

La consegna `outputs/consegna-emilio-A-raw-ep01.zip`, con SHA-256 adiacente,
è ammessa nel prossimo commit. Contiene pesi, indice, probabilità, maschere,
pannelli e codice; la nota indica i comandi di verifica e la successiva ripresa.
Per continuare usare il checkpoint ultimo nella stessa cartella, conservando
questa fotografia dell'epoca 1. Non rilanciare il training da zero.

## Giorno 5 di Daniel: A RAW finale

La corsa A è ora completata: la precedente sezione conserva la fotografia
storica dell'epoca 1. La [nota finale](daniel/giorno-05-A-finale.md) riporta
configurazione, risultati, limiti e comandi di ricezione per Emilio.
La consegna attuale è `outputs/consegna-emilio-A-raw-finale.zip`, con SHA-256
adiacente e [ricevuta](daniel/giorno-05-A-consegna.json).

Per riprodurre le probabilità usare il checkpoint migliore finale, in un
output nuovo, senza training:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto --predict-from outputs/A-raw-p12-cpu-v1-seed42/checkpoint_best.pt --output outputs/verifica-inferenza-A-finale-nuova
```

Il report indica la cartella `predictions_directory` con l'indice prodotto.
Per ricalcolare le metriche passare quel `index.csv` a `evaluate_pilot.py`,
con `--size 256 --threshold 0.45` e un output nuovo. La soglia si applica
dopo la riproiezione alla risoluzione originale.

`scripts/check_raw_final.py` verifica la corsa locale completa, la nuova
inferenza salvata con suffisso `-inferenza-finale` e la valutazione con suffisso
`-valutazione-finale`; produce evidenza JSON e `curve-epoche.csv` senza aggiornare
la rete. `scripts/package_raw_epoch.py --stage finale` confeziona questi
risultati in uno ZIP nuovo; rifiuta la sovrascrittura di una consegna esistente.
La nota finale distingue le verifiche di Daniel dalle attività ancora aperte
per Emilio e dalla verifica congiunta del giorno 5.

## Giorno 6 di Daniel: White Balance e CLAHE

La [ricetta Enhanced verificata](daniel/giorno-06-enhancement.md) descrive
parametri, ordine delle trasformazioni, costo e limiti. La configurazione
`configs/enhancement_wb_clahe.json` contiene anche la spiegazione del suo uso.
L'integrazione nell'ambiente CPU esistente si installa separatamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-enhancement.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/check_enhancement.py --output outputs/verifica-enhancement-nuova
```

Richiede il pacchetto di sviluppo originale e l'inizializzazione comune,
come le verifiche di A. Usare una destinazione nuova. Controlla tutti i 250
frame, maschere, geometria e batch nel modello; genera statistiche e cinque
tavole da ispezionare. Non avvia addestramenti. Il rapporto automatico conserva
lo stato di revisione visiva pendente; l'evidenza personale attesta la revisione
successiva e conserva anche la tavola dei due casi segnalati.

`outputs/consegna-emilio-day6-enhancement.zip` include codice, ricetta,
rapporto, statistiche e tavole, con SHA-256 e `receipt.json`. La
[ricevuta di confezionamento](daniel/giorno-06-enhancement-consegna.json) riporta
hash e dimensione. La prova Enhanced è verificata su Windows CPU; non implica
una verifica del runtime Colab. Il comando di audit non avvia addestramenti;
il collegamento alla corsa B è descritto nella sezione seguente.

## Giorno 6: collegamento e avvio di B

Il [successivo incremento di B](daniel/giorno-06-B-prima-epoca.md) estende
`run_baseline.py` con `--method B_ENHANCED`. La modalita predefinita resta RAW;
per B non omettere il metodo nemmeno in inferenza o ripresa. La ricetta e
l'evidenza congelata sono caricate automaticamente dai percorsi condivisi.
Il comando controlla anche la parita dei parametri comuni con A completata.
La configurazione del giorno 3 resta immutata: la ricetta effettiva di B e
salvata come campo aggiuntivo della configurazione della corsa.

Il collaudo con sole fixture, usando una cartella nuova, si ripete con:

```powershell
.\.venv\Scripts\python.exe scripts/check_enhanced_training.py --output outputs/verifica-B-sintetica-nuova
```

La nota di avvio conserva i comandi effettivi della prima epoca e della ripresa.
Non avviare altre copie reali per verificare il codice: B è già stata eseguita nella
cartella `outputs/B-enhanced-p12-cpu-v1-seed42/`. La ripresa richiede l'ultimo
checkpoint in quella stessa cartella, con codice e configurazione invariati.

## Giorno 7: B completata, inferenza e confronto A/B

La [nota finale di B](daniel/giorno-07-B-finale.md) riporta pesi selezionati,
risultati, costi e istruzioni di verifica per Emilio. Consegna attuale:
`outputs/consegna-emilio-B-enhanced-finale.zip`, con SHA-256 e `receipt.json`.
La correzione è applicata automaticamente anche in inferenza, specificando
il metodo; non usare il comando RAW con i pesi di B.

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --method B_ENHANCED --data-root outputs/sviluppo-ricevuto --predict-from outputs/B-enhanced-p12-cpu-v1-seed42/checkpoint_best.pt --output outputs/verifica-inferenza-B-nuova
```

Usare l'indice nella cartella `predictions_directory` del rapporto per
`evaluate_pilot.py`, con `--size 256 --threshold 0.45`. Il valutatore di Emilio
`evaluate_day6_domains.py` accetta lo stesso indice e `--method B_ENHANCED`.
La nota finale contiene i comandi completi e i prerequisiti per chi riceve lo ZIP.

`check_raw_final.py --run outputs/B-enhanced-p12-cpu-v1-seed42` conserva il
nome storico e verifica ora entrambe le baseline. `check_ab_comparability.py`
confronta configurazioni, cronologie e risultati verificati. La prova
`check_two_views.py` usa soltanto fixture e inizializzazione comune, senza
addestrare o attivare C. Nessuno di questi controlli richiede nuove corse reali.

## Giorno 8: attivazione di C

La [decisione su C e il contratto delle viste](daniel/giorno-08-decisione-C.md)
aggiornano la precedente proposta di attesa. C riusa rete, inizializzazione,
dati, loss e budget di A/B. Il comando usa `--method C_SHARED`; la specifica
aggiuntiva `configs/shared_views_cpu.json` documenta alternanza, selezione del
checkpoint, media e soglie. Non modificare la configurazione comune A/B.

La prima epoca reale e la ripresa sono state avviate con:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --method C_SHARED --train --data-root outputs/sviluppo-ricevuto --output outputs/C-shared-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --stop-after-epoch 1
.\.venv\Scripts\python.exe scripts/run_baseline.py --method C_SHARED --train --data-root outputs/sviluppo-ricevuto --output outputs/C-shared-p12-cpu-v1-seed42 --readiness-evidence Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md --resume outputs/C-shared-p12-cpu-v1-seed42/checkpoint_last.pt
```

Sono comandi di provenienza, non istruzioni per creare altre copie reali.
Una sola corsa, massimo 2.000 aggiornamenti; una sola vista per passo,
con ripristino della parita alla ripresa. Ogni cartella C_RAW/C_ENHANCED/C_MEAN
contiene il proprio indice standard. Per valutare tutte le viste, l'adattatore
`evaluate_shared_views.py` richiama le funzioni di Emilio mantenendo i nomi C:
la CLI originale dei domini elenca ancora A/B e non va usata con un nome errato.

## Giorno 9: inferenza e verifica di C completata

La [nota finale di C](daniel/giorno-09-C-finale.md) riporta risultati, limiti,
tempi e consegna `outputs/consegna-emilio-C-shared-finale.zip`, con SHA-256
e `receipt.json`. La corsa reale è completata: non riavviarla da zero.
Per rigenerare le tre viste dallo stesso migliore, in una cartella nuova:

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --method C_SHARED --data-root outputs/sviluppo-ricevuto --predict-from outputs/C-shared-p12-cpu-v1-seed42/checkpoint_best.pt --output outputs/verifica-inferenza-C-nuova
.\.venv\Scripts\python.exe scripts/evaluate_shared_views.py --run outputs/verifica-inferenza-C-nuova --output outputs/verifica-metriche-C-nuova
```

Chi riceve lo ZIP può passare all'adattatore la cartella estratta, con
`report.json`, `receipt.json` e le tre cartelle degli indici alla radice.
Il ricalcolo dal pacchetto è verificato e non dipende dai percorsi originali
di Daniel. I valori delle tre soglie sono nel checkpoint e nel rapporto.
`check_shared_training.py` ricrea autonomamente le fixture e usa lo ZIP B
come riferimento del trainer precedente; servono ambiente CPU e inizializzazione
comune. Usare un output nuovo. `check_shared_final.py` verifica la corsa C
locale dopo nuova inferenza e valutazione nei percorsi con suffissi finali.

## Inferenza autonoma A/B/C e Colab

Aprire `notebooks/seaclear_inferenza.ipynb` e seguire le
[istruzioni di avvio e ripresa](daniel/giorno-10-inferenza-pulita.md).
Caricare insieme `outputs/colab/avvio-inferenza-ABC.zip` e `.zip.sha256`.
Il notebook seleziona il dispositivo effettivo e salva la sessione su Drive.
Non riavvia le corse A/B/C. La verifica locale in due kernel è completata;
Daniel ha riportato un primo avvio Colab riuscito su Tesla T4;
[esito e limiti della verifica](daniel/giorno-10-inferenza-colab-esito.json).
Entrambi gli ZIP acquisiti e ripresa Colab verificata: 20 probabilità e
20 maschere identiche tra sessioni. Il percorso da impostare è nella nota
di inferenza; Daniel conferma anche la correzione Dopamine.

## Blocco delle scelte prima della prova completa su Slano

La [revisione del commit Emilio](daniel/giorno-10-revisione-e-blocco.md)
registra l'approvazione di Daniel del perimetro A/B, C e Q3. Configurazione
vincolante: `configs/final_protocol.json`. Eseguire `scripts/verify_freeze.py`
con un `--output` nuovo dentro `outputs/` per controllare i file consegnati.
Il requisito separato `requirements-analysis.txt` serve a ripetere il grafico
di Emilio. Il controllo del blocco non autorizza Lokrum: restano commit
registrato e inferenza/valutazione complete su Slano da una copia pulita.

## Giorno 11: tutti i cinquanta Slano

Usare `notebooks/seaclear_slano.ipynb` con
`outputs/colab/avvio-slano50-ABC.zip` e SHA, mantenendo dispositivo CPU.
Non usare il vecchio pacchetto da quattro RGB.
[Guida completa, risultati e ripresa](daniel/giorno-11-replay-slano.md).
Le prove locali in due kernel e tutte le metriche sono verificate;
anche il replay completo CPU Colab è verificato:
[esito e ricomposizione ZIP](daniel/giorno-11-colab-esito.md). La consegna
`outputs/consegna-emilio-day11-slano.zip`, insieme all'avvio, contiene
tutti gli 848 file della prima sessione e le metriche per Emilio.

## Campagna finale Lokrum: predizioni e riproduzione

La [consegna finale di Daniel](daniel/giorno-11-inferenza-lokrum.md)
contiene tutte le cinque uscite sui cento ID test, nello stesso formato
richiesto dal valutatore di Emilio. Il notebook dedicato è
`notebooks/seaclear_lokrum.ipynb`, CPU, con `avvio-lokrum-ABC.zip` e SHA.
Gli archivi sono in parti ricomponibili: usare `colab_archive_parts.py restore`
con i manifest indicati nella nota. Il replay nel notebook locale è
identico al primo export ufficiale. Anche la prova CPU Colab è ora verificata:
[esito, coordinate e ricomposizione](daniel/giorno-11-lokrum-colab-esito.md).
Nessun training, nessuna modifica alle scelte congelate e nessuna metrica
di test calcolata da Daniel: riferimenti e valutazione restano a Emilio.

## Giorno 13: controllo delle tabelle e interpretazione di Daniel

Dopo la valutazione finale di Emilio, eseguire dalla radice:

```powershell
.\.venv\Scripts\python.exe scripts/analyze_final_results.py
```

Usa solo la libreria standard, verifica impronte, conteggi, metriche aggregate,
soglie e identità delle curve Q3. Genera due CSV e un rapporto di verifica in
`Documenti/evidenze/daniel/giorno-13/`. Non legge i target e non sostituisce
il ricalcolo completo dalle maschere.
[Analisi, limiti e passaggio a Emilio](daniel/giorno-13-interpretazione-finale.md).

## Giorno 14: metodo, ricalcolo e controllo della consegna

La sezione [metodo ed esperimenti](daniel/giorno-14-metodo-ed-esperimenti.md)
è pronta per la relazione. Il ricalcolo dai target e dalle predizioni
Slano usa `scripts/evaluate_slano_replay.py`, senza nuova inferenza.
`scripts/check_day14_delivery.py` verifica inoltre i checkpoint e le
ricevute degli archivi Colab ricomposti dalle parti Git.
[Prerequisiti, comandi e risultati](daniel/giorno-14-verifiche-e-consegna.md).
Emilio ha eseguito il notebook Lokrum in un kernel CPU nuovo partendo dal
pacchetto condiviso e ha ricalcolato le tabelle dalle nuove predizioni.
[Prova, istruzioni e checklist](emilio/giorno-14-prova-notebook.md).
La [verifica congiunta](emilio/giorno-14-verifica-congiunta.md) registra entrambe le approvazioni della bozza e della checklist.

Aggiornamento del 18 dicembre: Daniel ha
[rivisto e approvato bozza e checklist](daniel/giorno-14-revisione-consegna-emilio.md).
Resta la conferma personale di Emilio. Il controllo documentale è ripetibile
con `python scripts/check_final_documents.py`, senza nuova inferenza.

## Giorno 15: materiali per la consegna e la demo

Usare la [guida di consegna](../consegna.md) come punto di ingresso attuale.
La [nota individuale di Daniel](daniel/nota-individuale.md) e la
[scaletta della demo](../demo.md) sono pronte. Notebook e pacchetto di avvio
restano quelli verificati. Il controllo finale dei documenti è:

```powershell
.\.venv\Scripts\python.exe scripts/check_final_documents.py --output Documenti/evidenze/daniel/giorno-15-verifica-consegna.json
```

[Stato delle attività di chiusura](daniel/giorno-15-chiusura-materiali.md).
La prova della demo con entrambi e l'impaginazione finale restano da verificare.

Aggiornamento dopo la consegna `88456b7` di Emilio: relazione e note sono
impaginate e [verificate da Daniel](daniel/giorno-15-revisione-emilio.md).
Il giorno 14 ha entrambe le approvazioni. Restano la demo congiunta,
la disponibilità del pacchetto dei target e il controllo finale comune.

Il pacchetto dei target è stato successivamente condiviso nel commit
`7b404ff`: [ricezione e ricalcolo finale di Daniel](daniel/giorno-15-ricezione-valutazione.md)
completati. Usare `scripts/receive_evaluation.py` per verificare ed estrarre
l'originale e seguire i comandi della nota per ricalcolare i risultati dalle
predizioni salvate. Restano demo effettiva e controllo congiunto finale.
