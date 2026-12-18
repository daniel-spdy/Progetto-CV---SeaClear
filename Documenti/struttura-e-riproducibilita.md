# Struttura tecnica e riproducibilità

Questa è una struttura da adottare man mano che i moduli servono. Partite da un percorso piccolo, dal manifest alla metrica. Aggiungete i file per fusione, affidabilità e demo quando entrano nel piano. Per responsabilità e regole sperimentali, vedere il [piano operativo](piano-operativo.md) e il [protocollo sperimentale](protocollo-sperimentale.md).

## Struttura proposta

```text
README.md                       # presentazione e indice dei documenti
Documenti/                      # piano, protocollo, decisioni e scheda dati
  evidenze/                     # documenti operativi comuni e rapporti verificati
    guida-avvio.md              # istruzioni condivise di setup e verifica
    registro-esperimenti.md     # registro condiviso di prove e risultati
    daniel/                    # evidenze prodotte da Daniel
    emilio/                    # evidenze prodotte da Emilio
requirements-cpu.txt            # dipendenze fissate per Windows CPU
requirements-colab.txt          # integrazioni del runtime Colab (Jedi e pycocotools)
requirements-data.txt           # ambiente dati isolato di Emilio, con pycocotools
requirements-enhancement.txt    # integrazione OpenCV per la correzione cromatica
requirements-notebook.txt       # esecuzione dei collaudi Jupyter locali; escluso da Colab
requirements-analysis.txt       # grafici del ricalcolo Q3; separato dalle corse
scripts/
  check_environment.py          # verifica ripetibile dell'ambiente
  check_synthetic.py            # prova giorno 1 senza aggiornamenti dei pesi
  check_colab_notebook.py       # verifica locale delle celle e della persistenza
  audit_day1.py                 # inventario e anteprime annotate dello sviluppo
  prepare_pilot.py              # pacchetto reale del giorno 2 e tavole annotate
  check_pilot.py                # integrità, maschere e geometria del pilota
  evaluate_pilot.py             # metriche e pannelli dalle predizioni di Slano
  select_day3_sample.py         # selezione ripetibile train/val/test per il recupero CPU
  receive_pilot.py              # ricezione e verifica dello ZIP originale di Emilio
  run_pilot.py                  # pilota CPU o sola inferenza dal checkpoint
  package_pilot.py              # archivio verificato da consegnare a Emilio
  prepare_colab_day2.py         # snapshot verificato per Colab prima del commit
  profile_pilot.py              # tempi del pilota reale senza aggiornare i pesi
  check_resume.py               # confronto sintetico continuo/ripreso in processi nuovi
  profile_candidate.py          # pesi ImageNet e costi CPU senza training reale
  package_day3.py               # inizializzazione comune e verifiche per Emilio
  run_baseline.py               # controllo pacchetto, A RAW/B Enhanced, ripresa e inferenza
  check_baseline.py             # percorso RAW completo su fixture sintetiche
  package_day4.py               # checkpoint e predizioni della preparazione sintetica
  package_raw_epoch.py          # consegne parziale e finale di A/B, con pesi e predizioni
  check_raw_final.py            # verifica delle 20 epoche, selezione e inferenza di A/B
  check_enhanced_training.py    # ripresa esatta e inferenza di B su sole fixture
  check_ab_comparability.py     # stessi dati, ordine, budget e riepilogo A/B su Slano
  check_two_views.py            # prova tecnica delle due viste su fixture, senza attivare C
  check_shared_training.py      # collaudo C: alternanza, ripresa esatta e media
  check_shared_final.py         # verifica finale C e confronto A/B/C
  evaluate_shared_views.py      # adattatore delle funzioni di Emilio ai tre indici C
  package_shared.py             # pesi unici C e tre viste verificate per Emilio
  prepare_inference.py          # soli RGB e migliori checkpoint per la prova autonoma
  run_inference.py              # inferenza A/B/C senza target o aggiornamenti
  compare_inference.py          # confronto esatto o numerico con probabilità consegnate
  inference_session.py          # copia persistente verificata e ripartenza
  check_inference_notebook.py   # due kernel reali e controlli degli ingressi
  package_inference.py          # pacchetto di avvio locale e Colab verificato
  verify_freeze.py              # impronte e scelte approvate, senza autorizzare il test
  prepare_slano.py              # 50 RGB e registrazione del commit del blocco
  check_slano_notebook.py       # replay completo in due kernel CPU con ripresa
  evaluate_slano_replay.py      # metriche e domini con le funzioni di Emilio
  package_slano.py              # risultati completi senza duplicare gli ingressi
  verify_colab_slano.py         # confronto indipendente e impatto dei pixel diversi
  colab_archive_parts.py        # ZIP Colab suddivisi con ricomposizione e SHA
  prepare_campaign.py           # ricezione e copie isolate della campagna congelata
  run_campaign.py               # inferenza finale CPU, senza opzioni di training
  verify_campaign.py            # geometria e soglie senza ground truth di test
  verify_colab_campaign.py      # verifica indipendente dei 500 confronti Colab Lokrum
  check_lokrum_notebook.py      # riproduzione nel notebook e ripristino dei file
  package_campaign.py          # consegna ufficiale e avvio Colab in parti
  check_enhancement.py          # audit RGB, clipping, geometria e batch senza training
  package_enhancement.py        # ricetta e tavole verificate da condividere con Emilio
configs/                        # profilo, mapping, configurazioni delle corse
manifests/                      # CSV selezionati e relative impronte
src/seaclear/
  baseline.py                   # preflight, validation originale e ciclo RAW CPU
  synthetic.py                  # fixture e lettore solo sintetici di Daniel
  data.py                       # lettura manifest e annotazioni, maschere
  enhancement.py                # White Balance e CLAHE
  shared_views.py               # alternanza C, validation sulle due viste ed export della media
  inference.py                  # lettore RGB autonomo e dispositivo CPU/CUDA effettivo
  campaign.py                   # lettore autorizzato per Lokrum e pipeline congelata
  model.py                      # segmentatore e loss
  train.py                      # training, checkpoint e ripresa
  predict.py                    # inferenza da un checkpoint
  evaluate.py                   # metriche e tabelle dai file di predizione
  fusion.py                     # se si attiva Q2
  reliability.py                # se si attiva Q3
notebooks/
  seaclear_colab.ipynb           # ambiente e prova sintetica del giorno 1
  seaclear_pilota_colab.ipynb    # profilo reale GPU e salvataggio verificato su Drive
  seaclear_inferenza.ipynb      # inferenza autonoma A/B/C, Drive e ripresa verificati
  seaclear_slano.ipynb          # replay scientifico CPU sui 50 Slano, locale e Colab
  seaclear_lokrum.ipynb         # riproduzione dei 100 Lokrum della stessa campagna
data/                           # derivati locali, separati dagli originali
outputs/                        # checkpoint, predizioni, metriche, log e figure
output/pdf/                     # PDF finali versionati della relazione e delle note
app/                            # eventuale dimostratore
```

Il dataset già presente resta nella sua cartella. Passate la radice dei materiali come parametro o configurazione locale. Versionate codice, configurazioni, manifest, mapping e documentazione. Prima del primo commit con artefatti, verificate le esclusioni per immagini, archivi, cache e checkpoint. Per maschere e pesi grandi, predisponete un pacchetto o un link accessibile ai destinatari, con le licenze pertinenti. Tenete le metriche e le figure finali esportate insieme alle istruzioni per rigenerarle.

## Convenzioni per codice e spiegazioni

Scrivere commenti e docstring in italiano. Spiegare i passaggi non immediati e
il motivo delle scelte, soprattutto per geometria, pixel validi, congelamento
dei parametri e riproducibilità. I rapporti storici e gli snapshot delle prove
restano invariati anche se contengono testi precedenti in inglese.

Durante ciascun incremento descrivere obiettivo e file coinvolti, spiegare i
passaggi principali mentre vengono svolti e riportare esito e verifiche finali.

## Contratti tra dati, modello e valutazione

| Oggetto | Formato proposto e controllo alla consegna |
|---|---|
| **Manifest** | CSV UTF-8. Colonne del corso `sample_id,path,group_id,split,source_url,license,label_path`, con `label_path` facoltativa nello schema. Aggiungere `site,camera,source_image_id,dataset_version,mask_path,valid_path` per questo progetto e `train_role` se si riservano gruppi per Q2. `sample_id` univoco. Percorsi relativi alla radice dichiarata, con `/`. Se `label_path` indica il JSON condiviso, `source_image_id` identifica il record. Verificare esistenza, corrispondenze e gruppi. |
| **Riferimento** | RGB e PNG lossless a un canale per target e validità, con valori 0 e 1. Salvare separatamente i negativi osservabili `bio` e `robot` e, quando utili, i riferimenti alle istanze originali. Nel target 1 indica `debris`. Nella validità 1 indica un pixel incluso nel calcolo. Applicare la stessa trasformazione geometrica a immagine e maschere, con interpolazione nearest neighbor sulle maschere discrete. |
| **Ingresso modello** | Immagine RGB e maschere allineate quando servono al training. Salvare regola di resize, eventuale padding, normalizzazione e risoluzione effettiva. Per un frame nuovo basta l'RGB e la configurazione di inferenza. |
| **Predizioni** | Una mappa di probabilità `debris` in `float32` tra 0 e 1 per immagine e metodo, per esempio un array `.npy` per campione. Salvare alla risoluzione del modello e registrare forma originale, resize e padding. Il valutatore rimuove il padding, riproietta le probabilità e applica la soglia nella geometria di valutazione. Allegare un indice con `sample_id`, metodo, split, checkpoint, soglia e percorsi. Per C conservare RAW e Enhanced e, quando previste, probabilità fusa, mappa dei pesi e incertezza. |
| **Risultati** | CSV o JSON con ID della corsa, metodo, split, gruppo di aggregazione, conteggi, denominatori e metriche. Il valutatore collega predizioni e target con `sample_id` e verifica completezza, dimensioni e valori ammessi. Se un confronto usa un sottoinsieme, indicare gli ID o il criterio e i conteggi. |

Per Colab, confezionate il materiale con `manifest.csv` e `data/` alla radice dello ZIP se usate l'importatore del notebook comune. Verificate i percorsi relativi dopo la copia. Usate un pacchetto di sviluppo con train e validation e un pacchetto di test separato da aprire nella fase finale. Registrate l'hash del manifest completo e la relazione con i due manifest di trasporto, mantenendo gli stessi ID. Riferimento: [avvio operativo del corso](Progetti%20Computer%20Vision/Avvio_operativo.md).

La verifica tecnica del 14 dicembre 2026 dettaglia identità `seaclear_<ID COCO a
cinque cifre>`, geometria e convenzioni dei tensori nel
[contratto iniziale del giorno 1](evidenze/emilio/giorno-01-dati-e-contratto.md#contratto-iniziale-e-verifica-con-le-evidenze-di-daniel).
L'inventario è distinto dal manifest pilota. Il gruppo iniziale è conservativo
per sito; i candidati prefissi video sono documentati separatamente. Per il pilota
del giorno 2 è stata adottata la policy preliminare sui soli pixel annotati non
ambigui. Fondo senza annotazioni e conflitti debris/negativi sono esclusi tramite
la maschera di validità. La scelta e i limiti sono nel
[rapporto del giorno 2](evidenze/emilio/giorno-02-pilota-e-maschere.md).

Prima delle corse complete, misurate lo spazio occupato da immagini, maschere, predizioni e checkpoint su un piccolo lotto. Una sola mappa `float32` per ciascuna di 500 immagini a 1920 × 1080 occupa circa 3,9 GiB. La stessa quantità di mappe a 512 × 512 occupa circa 0,49 GiB. Riproiettate un'immagine per volta durante il calcolo delle metriche e salvate a piena risoluzione gli overlay della galleria. Per i metodi C, confrontate entropia e disaccordo nella stessa geometria di valutazione e fissate la sequenza di riproiezione, fusione e calcolo dell'incertezza nel protocollo.

## Informazioni da salvare con ogni corsa

Registrare gli esiti nel [registro delle prove e dei risultati](evidenze/registro-esperimenti.md),
collegando i rapporti nella cartella personale `evidenze/daniel/` o `evidenze/emilio/`
e gli artefatti della corsa. Guida e registro restano condivisi nella radice di
`evidenze/`, senza copie personali. Il README mantiene solo presentazione e indice;
le istruzioni sono nella [guida di avvio](evidenze/guida-avvio.md).
Le checklist del piano rimandano alle
evidenze senza duplicare i risultati.

Le prove generano rapporti temporanei in `outputs/`; dopo la verifica si conserva
la copia pertinente nella cartella del responsabile. Quando si riorganizzano i
file, i contenuti storici dei rapporti (commit, comandi eseguiti e hash) rimangono
invariati: si aggiornano i collegamenti della documentazione e gli script attuali.

- ID univoco, domanda sperimentale, responsabile, commit del codice, configurazione effettiva, seed, profilo, percorso al manifest e SHA-256.
- Versioni Python e dipendenze, dispositivo realmente usato, memoria, durata, fonte e licenza dei pesi iniziali. In Colab conservate anche le informazioni sul runtime e la versione della coppia PyTorch/torchvision.
- Dati e trasformazioni effettive, epoche previste ed eseguite, numero di aggiornamenti, criterio di checkpoint, soglia scelta e risultati di Slano.
- Checkpoint migliore per inferenza, ultimo checkpoint per ripresa con stato dell'ottimizzatore e dello scheduler se usato, epoca e stato necessario a riprendere la stessa sequenza. Loggate interruzioni, variazioni del runtime e stato finale della corsa.
- Predizioni, metriche, figure e il comando o la sequenza di celle che le rigenera. Registrate una convenzione unica per individuare gli artefatti a partire dall'ID della corsa.

Il notebook di consegna richiama gli stessi moduli usati in locale. Prevedete celle distinte per setup e verifica del dispositivo, preparazione dei percorsi, caricamento dei pesi, inferenza e valutazione. L'eventuale training va tenuto in celle esplicitamente selezionabili. Il percorso normale di valutazione parte dai pesi forniti o dalle predizioni salvate.

## Verifiche prima della consegna

| Controllo | Evidenza richiesta |
|---|---|
| **Dati** | Verifica automatica di ID, file, gruppi e split. Un caso annotato, uno con maschera vuota e uno con area ignorata confermano manualmente le regole del loader. Registro dei 40 overlay di sviluppo. |
| **Modello e correzione** | Prima inferenza su frame reale, maschera della forma attesa, probabilità finite. RAW ed Enhanced hanno la stessa geometria. Un resize con padding permette di verificare che la maschera rimanga allineata dopo la riproiezione. |
| **Metriche** | Almeno un esempio con TP, FP e FN calcolati a mano, uno con pixel ignorati e uno con denominatore nullo. Confrontare stessi ID e maschere A/B. Se si attiva la fusione, verificare che pesi 0, 1 e 0,5 riproducano RAW, Enhanced e media. |
| **Ripresa** | Riapertura di un processo o runtime e caricamento del checkpoint. Registrare epoca e stato ripristinati e verificare che la corsa continui dal punto previsto. |
| **Riesecuzione senza training** | Da un clone pulito e dai materiali consegnati, Daniel verifica che il valutatore ricalcoli metriche e figure da predizioni salvate. Emilio verifica che il notebook carichi i pesi e produca predizioni su un campione di sviluppo. Concordare in anticipo quali valori confrontare e la tolleranza numerica quando cambia l'hardware. |
| **Pacchetto finale** | README operativo, notebook Colab e codice, versioni, manifest, configurazioni, riferimenti e licenze, maschere derivate, pesi o link, metriche CSV/JSON, figure replicabili e galleria degli errori. Aggiungere relazione di 6–8 pagine, demo di circa tre minuti e nota di mezza pagina a persona. Verificare che entrambe le persone possano accedere agli asset e spiegare l'intero esperimento. |

### Nota breve per ogni decisione importante

```text
Giorno e responsabili
Decisione presa
Evidenza e alternative considerate
Commit, config, manifest o artefatto interessato
Effetto su confronti e scadenze
```

Tenete traccia almeno di scelta del profilo CPU/Colab, regola per annotazioni ambigue, gruppi interni, corse disponibili e congelamento finale. Per ogni prova annotate se è sintetica, di sviluppo o parte della campagna finale. Questa traccia permette di ricostruire risultati e contributi individuali quando scrivete la relazione.

## Artefatti Colab

Conservare in `outputs/colab/` sia i pacchetti da caricare nel runtime
sia gli archivi delle sessioni scaricate, con i rispettivi file `.sha256`.
La cartella è condivisa tramite Git secondo le esclusioni del repository.
Le evidenze testuali restano in `Documenti/evidenze/` per responsabile;
i notebook sorgente restano in `notebooks/`.

Gli ZIP completi con prefisso `slano50-` restano originali locali; per Git
si condividono nella stessa cartella parti `.partNNN`, manifest `.parts.json`
e SHA originale. La ricomposizione conserva tutti i byte e verifica le
impronte. Non cambia il formato di manifest, predizioni o metriche.
