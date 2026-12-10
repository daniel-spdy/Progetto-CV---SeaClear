# SeaClear — Specifica scientifica, tecnica e sperimentale del progetto

**Corso:** Computer Vision  
**Traccia:** P12 – Segmentare i rifiuti sul fondale  
**Titolo del progetto:** SeaClear  
**Gruppo:** due studenti  
**Sottotitolo descrittivo:** Adaptive and Reliability-Aware Underwater Debris Segmentation  
**Stato:** progettazione; nessuna implementazione o prestazione sperimentale è ancora attestata da questo documento.

## 1. Contesto, finalità e modalità di collaborazione

Stiamo preparando il progetto finale universitario di Computer Vision. Abbiamo scelto la traccia P12 del professore e abbiamo già scaricato il dataset SeaClear. Non vogliamo limitarci alla soluzione minima proposta: intendiamo sviluppare un sistema più interessante dal punto di vista scientifico e applicativo, mantenendo tutti i requisiti della traccia, un protocollo sperimentale rigoroso e un carico di lavoro realistico per due studenti in circa 15 giornate lavorative.

Agisci come collaboratore tecnico e scientifico. Aiutaci a prendere decisioni motivate, a comprendere i metodi che utilizziamo e a costruire successivamente un progetto modulare, riproducibile e spiegabile all'esame. Non anticipare fasi non autorizzate: procederemo per incrementi, su nostra indicazione.

Questo documento è la specifica di riferimento del progetto, non un incarico operativo autonomo. Serve a comprendere cosa intendiamo costruire, quali domande vogliamo studiare e quali vincoli rispettare. Le attività saranno autorizzate separatamente dagli studenti, una fase alla volta. Non interpretare la lettura del documento come autorizzazione ad avviare lo sviluppo o a modificare il repository.

Il nome SeaClear è il nome adottato per il nostro progetto didattico; il dataset pubblico omonimo è una risorsa di terzi e il nostro lavoro non rappresenta il progetto di ricerca ufficiale SeaClear.

### 1.1 Obiettivi scientifici

- **Q1 — Correzione del colore:** a parità di rete, dati e budget, la correzione classica migliora la segmentazione sul sito geografico mai osservato durante lo sviluppo?
- **Q2 — Fusione adattiva:** un modello che sfrutta RAW ed Enhanced può ottenere risultati migliori rispetto alle singole rappresentazioni e alla loro media non adattiva?
- **Q3 — Affidabilità:** il disaccordo cromatico e l'entropia della predizione riescono a identificare gli errori meglio della sola confidenza?
- **Q4 — Robustezza:** come si modificano prestazioni e capacità di segnalare errori quando le condizioni visive peggiorano artificialmente?

Q1 è il confronto obbligatorio; Q2 e Q3 costituiscono il contributo metodologico proposto; Q4 è un'estensione sperimentale subordinata alle risorse. La metrica primaria proposta è la IoU della classe `debris` su Lokrum; l'affidabilità richiede metriche proprie. Non presupporre che la correzione, la fusione o l'indicatore d'incertezza funzionino meglio: anche risultati negativi sono scientificamente validi se documentati.

### 1.2 Risultato atteso a livello funzionale

Dato un frame RGB, il sistema restituisce una maschera binaria dei rifiuti, le mappe di probabilità RAW ed Enhanced, la probabilità fusa, una mappa dei pesi di fusione, una mappa di incertezza e le regioni candidate alla revisione umana. La ground truth serve per l'addestramento e la valutazione, mai come input dell'inferenza. L'obiettivo applicativo è un prototipo di supporto alla percezione visiva di un operatore ROV, non un sistema autonomo di navigazione o raccolta dei rifiuti.

Schema logico:

```text
Frame RGB
  |-- analisi delle caratteristiche visive locali e globali
  |-- RAW -----------------------> modello C --> P_raw ---+
  |-- correzione --> Enhanced ---> modello C --> P_enh ---+--> fusione adattiva --> P_final --> maschera binaria
                         descrittori visivi ------------+          |                 |
                       P_raw, P_enh e P_final ---------------------> incertezza ----> regioni da verificare
```

I modelli A e B sono i riferimenti sperimentali indipendenti; il modello C è il segmentatore condiviso tra le due viste.

## 2. Materiali di riferimento

Nel repository o nell'archivio fornito dal professore cerca la cartella `Progetti Computer Vision/`, che contiene:

| File | Cosa consultare |
|---|---|
| `Catalogo_progetti_Computer_Vision.md` | Sezione P12, «Segmentare rifiuti marini senza confonderli con organismi e robot», e sezione «Protocollo comune e consegna». Fonte primaria dei requisiti. |
| `Catalogo_progetti_Computer_Vision.docx` | Versione del catalogo, da confrontare se necessario. |
| `Progetti_finali_Computer_Vision_2026-12-09_studenti.pdf` | Slide della traccia P12 e indicazioni generali su metodo e valutazione. |
| `Avvio_operativo.md` | Istruzioni operative, manifest, verifica dati e ambiente. |
| `Avvio_progetto_Colab.ipynb` | Notebook di avvio comune; non contiene un segmentatore P12 già pronto. |
| `manifest_esempio.csv` | Schema di esempio del manifest; le righe sono segnaposto, non campioni reali. |

Gli altri strumenti dedicati a Coralscapes e FLSea sono relativi soprattutto ad altre tracce: non vanno integrati automaticamente in SeaClear. L'eventuale ZIP interno contiene materiali da consultare solo se necessario.

Leggi anche il README e il `.gitignore` esistenti, se disponibili. Il dataset è già stato scaricato dagli studenti: individua, se accessibile, la sua posizione e i metadati con una semplice ispezione non distruttiva. Non riscaricarlo, non estrarre archivi voluminosi, non rinominare file e non modificare dati o documenti del professore. Se non è accessibile nel tuo ambiente, dichiaralo e non inventare percorsi, struttura delle annotazioni o statistiche locali.

In caso di divergenza tra questo brief e le istruzioni ufficiali, segnala la divergenza e dai priorità al materiale del professore per i requisiti di consegna. Distingui sempre i vincoli ufficiali dalle nostre proposte progettuali.

## 3. Traccia P12: requisiti da preservare

Il problema è individuare quali pixel di un'immagine subacquea appartengano a rifiuti e verificare quanto la segmentazione cambi in un sito geografico mai visto. Il confronto obbligatorio valuta l'effetto della correzione classica del colore, non il semplice miglioramento estetico dell'immagine. Particolare attenzione va prestata alla confusione fra rifiuti, organismi marini e componenti del robot (ad esempio cavi del ROV).

### Dataset e protocollo geografico

- **Dataset:** SeaClear Marine Debris Detection & Segmentation Dataset, 8.610 immagini RGB, 40 categorie con poligoni/box, cinque siti e più telecamere, secondo il catalogo.
- **Fonte ufficiale:** <https://data.4tu.nl/datasets/4f1dff25-e157-4399-a5d4-478055461689>
- **Licenza:** CC BY 4.0, secondo il catalogo; conservare fonte, attribuzioni e versione del rilascio.
- **Codice ufficiale:** <https://github.com/adjuras/seaclear-dataset>
- **Articolo primario:** <https://pure.tudelft.nl/ws/portalfiles/portal/219869498/s41597-024-03759-2.pdf>

| Split | Sito | Disponibilità dichiarata nel catalogo | Campione massimo previsto |
|---|---|---:|---:|
| `train` | Bistrina | 3.652 | 2.000 |
| `val` | Slano | 239 | 200 |
| `test` | Lokrum | 972 | 500 |
| | **Totale del campione** | | **2.700** |

Marseille e Jakljan restano esclusi dal percorso minimo. Questi sono limiti proposti dal professore, non conteggi già verificati sul nostro dataset locale. Il sito è l'unità di separazione tra domini; per il manifest bisogna identificare anche i gruppi di acquisizione indipendenti (scene, immersioni, sequenze o identificativi equivalenti, se realmente disponibili) e tenere nello stesso split tutte le varianti e i quasi duplicati. Non usare uno split casuale per immagine al posto dello split geografico. Eventuali ulteriori split interni per apprendere parametri vanno creati all'interno del training, per gruppi; Slano serve per selezionare soglie, epoche e configurazioni. Lokrum resta escluso da ogni decisione di sviluppo, incluse taratura e scelta della correzione. Il test si apre una sola volta nella fase finale, con tutti i metodi e gli stress test già definiti.

### Target e annotazioni

Segmentazione semantica binaria: rifiuto (`1`) / non rifiuto (`0`). La maschera deriva dall'unione rasterizzata dei poligoni della supercategoria `debris`. `bio` e `robot` restano negativi osservabili e vanno conservati separatamente per l'analisi dei falsi positivi. Leggere la tassonomia reale, non dedurre le classi dal colore delle maschere. Definire, dopo aver esaminato la documentazione delle annotazioni, il trattamento di pixel non annotati, eventuali regioni ignorate, sovrapposizioni e maschere vuote. Non assumere che qualunque area non annotata sia un negativo certamente verificato. Le trasformazioni cromatiche non devono cambiare le maschere o l'allineamento geometrico.

### 3.1 Analisi esplorativa del dataset e data audit

Il dataset è già stato scaricato, ma la sua effettiva struttura locale non è ancora documentata in questo brief. Prima di progettare il loader occorrerà verificare la versione del rilascio, la struttura di directory, i formati e gli identificativi reali. Il catalogo riporta un archivio RAR di circa 1,71 GB; non assumere che la nostra copia sia ancora compressa o che usi uno specifico formato JSON/COCO. Consultare il codice e la documentazione ufficiali per interpretare correttamente le annotazioni.

Analisi richieste sui dati di sviluppo:

| Aspetto | Verifica e utilità |
|---|---|
| Inventario | File leggibili, estensioni, risoluzioni, associazione immagine–annotazione, immagini mancanti o corrotte, versione del rilascio. |
| Provenienza | Sito, telecamera, sessione/sequenza/gruppo di acquisizione se disponibili; documentare i metadati mancanti. |
| Tassonomia | Categorie, ID, supercategorie, frequenze di annotazioni e immagini per categoria; mapping verificato a `debris`, `bio`, `robot`. |
| Distribuzione del target | Immagini con e senza rifiuti, percentuale di pixel positivi validi, dimensioni relative delle annotazioni, sbilanciamento. |
| Caratteristiche visive | Istogrammi, luminosità, contrasto, dominanti cromatiche e nitidezza per sito e camera di sviluppo; esempi rappresentativi. |
| Qualità delle annotazioni | Poligoni malformati, sovrapposizioni, regioni non valutabili, oggetti piccoli, cavi, organismi e rifiuti incrostati. |
| Duplicati | Hash per copie byte-identiche, identificativi di origine e, se necessario, hash percettivi per candidati quasi duplicati, con controllo manuale. |
| Campionamento | Criteri riproducibili, seed fisso e campioni selezionati identici per tutti i metodi. |

Non usare statistiche di Lokrum per scegliere il metodo, i descrittori, i parametri di correzione o le soglie. Prima del test finale sono ammessi soltanto i controlli amministrativi necessari a definire e congelare il manifest (esistenza file, identificativi, sito, gruppi e assenza di contaminazioni), senza analizzare qualitativamente le immagini del test per indirizzare lo sviluppo. Le analisi per dominio relative a Lokrum saranno parte del report finale. Conservare separatamente il manifest di selezione e gli eventuali rapporti di audit.

### 3.2 Manifest e preparazione delle maschere

Il manifest deve contenere almeno `sample_id`, `path`, `group_id`, `split`, `source_url`, `license`; `label_path` è facoltativo nello schema comune ma utile nel nostro task. Metadati aggiuntivi proposti: `site`, `camera`, `source_image_id`, `dataset_version`, `mask_path` e, se disponibili, identificativi di sequenza/sessione. Non inventare campi a partire da supposizioni. Usare percorsi relativi e mantenere il manifest immutato fra le corse confrontate.

Workflow previsto:

1. Leggere la tassonomia ufficiale e collegare ogni annotazione alla sua immagine.
2. Rasterizzare i poligoni `debris` nella geometria originale e unirli nella maschera binaria. Conservare anche maschere di riferimento `bio` e `robot` e, se il formato lo permette, le istanze originali per il raggruppamento per dimensione.
3. Definire una maschera dei pixel validi coerente con la documentazione del dataset: il protocollo comune del professore richiede di ignorare le etichette non annotate. Distinguere il background effettivamente valido dalle regioni non annotate/ignorate secondo le convenzioni del rilascio; non dare per scontata la completezza delle annotazioni. Stabilire e documentare la gestione delle sovrapposizioni ambigue.
4. Applicare identiche trasformazioni geometriche a immagine, maschera e validità. Per le immagini usare interpolazione adeguata; per maschere discrete nearest-neighbor; escludere eventuale padding dalla valutazione.
5. Salvare maschere lossless, verificare dimensioni, ID e valori ammessi e conservare l'associazione con i dati originali.
6. Controllare visivamente 40 immagini annotate di sviluppo con overlay, come richiesto dalla P12, includendo cavi e organismi. Verificare anche immagini senza rifiuti e casi difficili.

La data augmentation geometrica deve mantenere l'allineamento. Le trasformazioni cromatiche non alterano la ground truth. Non modificare i file raw; utilizzare artefatti derivati separati.

### 3.3 Vincoli del metodo e della valutazione

Il catalogo propone MobileNet/DeepLab oppure una piccola U-Net preaddestrata, risoluzione di riferimento 512 pixel, loss Cross-Entropy + Dice. Confrontare originale e corretto mantenendo uguali dati, architettura e protocollo. Metriche richieste: IoU e Dice della classe rifiuti, precision e recall a livello di pixel, falsi positivi su `bio` e `robot`, risultati per telecamera e dimensione dei rifiuti. Mostrare variabilità tra gruppi quando possibile. Un risultato negativo è accettabile se motivato scientificamente.

Budget comune: massimo sei addestramenti della rete (baseline, varianti, ripetizioni), GPU da 8 GB consigliata, nessuna nuova architettura dopo il giorno 8. Recupero CPU: 200/50/100 immagini rispettivamente train/validation/test, risoluzione 256 pixel, encoder congelato. Se la conversione instance è problematica, completare la segmentazione semantica mediante unione dei poligoni. Non serve aggiungere detection come compito obbligatorio per un gruppo di due studenti.

## 4. Il progetto esteso: SeaClear

SeaClear è un sistema di Computer Vision per la percezione visiva subacquea, pensato come prototipo di supporto a un operatore ROV. Non deve soltanto segmentare i rifiuti: deve studiare quando conviene privilegiare le informazioni dell'immagine originale o di quella corretta e individuare regioni potenzialmente inaffidabili.

La domanda principale della P12 resta intatta. La nostra estensione scientifica è verificare se una fusione adattiva delle predizioni RAW ed Enhanced migliori la segmentazione rispetto alle baseline e a una fusione non adattiva, e se il disaccordo fra rappresentazioni aiuti a segnalare gli errori.

### 4.1 Underwater Image Analysis

Analisi delle caratteristiche visive globali e locali: istogrammi RGB, dominanti cromatiche in CIELAB, luminosità, contrasto locale, saturazione HSV, gradiente e nitidezza (ad esempio varianza del Laplaciano). Questi descrittori potranno alimentare la fusione, invece di essere semplici grafici descrittivi. Il set definitivo di feature sarà scelto in una fase successiva.

Per ciascun descrittore occorre definire unità, scala, finestra locale e modalità di normalizzazione. Una lista iniziale ragionevole di feature per la fusione è: contrasto locale RAW/Enhanced, variazione di contrasto, luminosità locale, variazione cromatica in LAB, nitidezza locale e confidenza delle predizioni. Evitare feature ridondanti e finestre troppo costose; confrontare un numero contenuto di descrittori. Le statistiche per normalizzare feature apprese devono provenire dallo sviluppo, non dal test.

Output previsti: statistiche per immagine, mappe locali allineate alle probabilità di segmentazione e visualizzazioni diagnostiche. I descrittori misurano caratteristiche dell'immagine, non profondità, distanza reale o torbidità fisica.

### 4.2 Underwater Image Enhancement

Proposta iniziale: White Balance con guadagni limitati e CLAHE sulla luminanza. Definire un'unica pipeline classica, deterministica e riproducibile, mantenendo la geometria. Non usare GAN o modelli generativi. Parametri e ordine delle operazioni saranno verificati soltanto sui dati di sviluppo e poi congelati.

Il White Balance dovrà attenuare gli sbilanciamenti cromatici senza amplificare eccessivamente canali poveri di informazione; CLAHE opererà sulla luminanza in uno spazio colore appropriato. La sequenza proposta è bilanciamento cromatico seguito da contrasto locale. Documentare parametri, comportamento su immagini scure, clipping e artefatti. La pipeline dovrà restituire un'immagine delle stesse dimensioni della RAW. Il confronto visivo e gli istogrammi sono diagnostici, non metriche sostitutive della segmentazione.

La correzione va applicata nello stesso modo a training, validation e test del metodo Enhanced, senza accedere alle annotazioni in inferenza. Non utilizzare copie elaborate preesistenti senza ricostruire la loro relazione con gli originali e senza verificare la corrispondenza con la pipeline sperimentale.

### 4.3 Dual-View Segmentation

Proponiamo tre configurazioni della stessa architettura leggera (candidata: U-Net con encoder MobileNetV3 preaddestrato, da confermare in seguito):

| Configurazione | Training | Inferenza e ruolo |
|---|---|---|
| A | RAW | RAW: baseline obbligatoria |
| B | Enhanced | Enhanced: variante obbligatoria |
| C | RAW + Enhanced | Due viste della stessa scena: modello condiviso per SeaClear |

Per C, alternare le rappresentazioni senza raddoppiare il numero di aggiornamenti rispetto ad A e B. Mantenere campioni sorgente, inizializzazione comparabile per seed, loss e budget coerenti. La rete C produce due mappe di probabilità allineate pixel per pixel, `P_raw` e `P_enh`. Non sono due reti indipendenti.

La loss candidata è `L = L_CE + lambda * L_Dice` (peso iniziale e formulazione da confermare), calcolata sui pixel validi. Definire il formato di logits, probabilità e target in modo coerente: ad esempio due logits con softmax e cross-entropy, oppure un logit con BCEWithLogits, dichiarando la convenzione. Usare la stessa formulazione per A, B e C. L'encoder preaddestrato va documentato con fonte e licenza dei pesi.

Il protocollo deve fissare dimensioni di input, resize/padding, normalizzazione, batch size, ottimizzatore, learning rate, scheduler, epoche, seed, criterio di checkpoint e soglia. Se si cambia budget per necessità di memoria, confrontare nuovamente tutti i metodi in condizioni comparabili. Se si usa early stopping, adottare la stessa regola su Slano e riportare gli aggiornamenti realmente eseguiti. Le augmentations devono essere equivalenti; non introdurre una forte color augmentation in una sola configurazione, perché confonderebbe l'effetto studiato. Misurare il costo della doppia inferenza del modello C.

### 4.4 Adaptive Fusion Engine — contributo metodologico principale

Combinare le due mappe mediante un peso spazialmente variabile:

`P_final(x,y) = (1 - alpha(x,y)) * P_raw(x,y) + alpha(x,y) * P_enh(x,y)`

`alpha` appartiene a [0,1]. Quando vale 0 si privilegia RAW, quando vale 1 Enhanced; 0,5 corrisponde alla media semplice. Una possibile formulazione è una funzione sigmoide leggera che riceva descrittori visivi locali, variazioni indotte dalla correzione e informazioni sulle predizioni. Si potranno apprendere pochi parametri su dati di training opportunamente separati per gruppi (preferibilmente con predizioni non ottenute su esempi usati per addestrare la rete, compatibilmente con il budget). La validation guida la selezione, mai il test. Il disegno esatto del fitting va deciso prima di implementare; non aggiungere addestramenti non contabilizzati. La mappa dei pesi permette di interpretare dove viene privilegiata ciascuna rappresentazione. Confrontare obbligatoriamente il contributo della fusione con la media 50/50: non presupporre che la fusione adattiva sia superiore.

#### Formulazione candidata e procedura di apprendimento

Una soluzione leggera e interpretabile è `alpha(x,y) = sigmoid(w^T f(x,y) + b)`, dove `f` raccoglie i descrittori locali e le informazioni derivanti dalle due predizioni. I parametri `w` e `b` possono essere ottimizzati minimizzando una loss binaria della probabilità fusa rispetto alla ground truth, con regolarizzazione e campionamento dei pixel che tenga conto dello sbilanciamento. Non serve costruire una seconda grande CNN. È una proposta da verificare, non un algoritmo già scelto definitivamente.

Per evitare di imparare il gate su predizioni eccessivamente ottimistiche, il percorso preferibile è riservare all'interno di Bistrina gruppi dedicati al fitting della fusione, prima degli addestramenti. Il train effettivo del segmentatore resterà identico per A, B e C; il gruppo riservato resta nello split train del manifest, con un ruolo interno documentato. Slano è usato per selezione e soglie. In caso di insufficienza dei gruppi, valutare alternative non apprese oppure un fitting di sviluppo esplicitamente separato per gruppi; documentarne i limiti e mantenere Lokrum intatto. Non creare cross-validation costose senza contabilizzare gli addestramenti.

Confronti diagnostici: singole viste C-RAW e C-Enhanced, media 50/50, eventualmente un peso globale costante scelto su validation e gate locale. Se il gate converge a un peso quasi costante o non supera la media, analizzare il risultato anziché aumentare arbitrariamente la complessità. Visualizzare i pesi e confrontarli con i cambiamenti di contrasto/colore e con errori, senza interpretarli come prove causali.

### 4.5 Reliability & Decision Engine

Misurare la sensibilità cromatica delle predizioni con `D = abs(P_raw - P_enh)` e l'incertezza della probabilità finale mediante entropia binaria. Studiare un indicatore combinato e la possibilità di segnalare regioni da far revisionare all'operatore. I tre stati di visualizzazione previsti sono rifiuto, non rifiuto e regione da verificare. L'incertezza non è una terza classe semantica e non va presentata come probabilità calibrata di errore senza verifica. Due predizioni concordi possono essere entrambe sbagliate.

Valutare la capacità di individuare errori mediante AUROC per error detection e curve risk-coverage; confrontare con sola confidenza/entropia e revisione casuale. Considerare la copertura dei pixel di rifiuto e gli effetti dello sbilanciamento del fondo. La maschera binaria completa resta disponibile e valutata con le metriche obbligatorie.

Una formulazione candidata utilizza l'entropia binaria normalizzata `H(p) = -[p log(p) + (1-p) log(1-p)] / log(2)` con clipping numerico; `D = |P_raw - P_enh|`; e un indicatore `U = beta * H(P_final) + (1-beta) * D`, con `beta` definito su sviluppo. L'entropia è elevata per probabilità vicine a 0,5, mentre il disaccordo può essere elevato anche quando entrambe le viste sono singolarmente molto sicure. Il risultato è un indicatore d'incertezza, non una stima dimostrata della probabilità di errore.

La soglia di segmentazione e la soglia d'incertezza saranno congelate prima del test. La decisione selettiva conserva la maschera completa, ma aggiunge un flag di revisione per i pixel o le regioni incerte. Le componenti connesse e le operazioni morfologiche possono supportare la visualizzazione; ogni post-processing che modifica la maschera valutata deve essere dichiarato e comparato in modo equo. Il modello non identifica automaticamente la categoria biologica o il tipo di rifiuto: le annotazioni multicategoria servono per audit, non per attribuire etichette non predette.

### 4.6 Robustness Laboratory e SeaClear Control Center

Se il tempo lo consente, realizzare stress test a severità predefinite (riduzione illuminazione, dominante cromatica, sfocatura, simulazione semplificata della torbidità). Usare gli stessi campioni e le stesse perturbazioni per tutti i metodi, senza addestramenti aggiuntivi. Non confondere le degradazioni sintetiche con un modello fisico verificato dell'ambiente marino.

Per ogni degradazione fissare in anticipo poche severità e una trasformazione riproducibile, ad esempio riduzione di intensità/gamma, guadagni cromatici controllati, blur gaussiano e velo a basso contrasto come approssimazione della torbidità. Applicare la perturbazione al frame RAW e ricavare da esso l'Enhanced con la pipeline congelata; usare maschere identiche. Misurare caduta assoluta della IoU e Dice rispetto al frame non perturbato, falsi positivi sui negativi osservabili e cambiamento della capacità di identificare gli errori. Non scegliere severità in base ai risultati sul test e non considerare le copie perturbate come immagini indipendenti.

Prototipo applicativo facoltativo in Streamlit: caricamento immagine, visualizzazione RAW/Enhanced, maschere e overlay, mappa di fusione, mappa di incertezza e regioni da revisionare. Non controlla realmente un robot. Le componenti connesse sono regioni candidate, non necessariamente singoli oggetti; la percentuale di pixel non equivale a superficie fisica, massa o volume di rifiuti.

## 5. Piano sperimentale e fattibilità

| Confronto | Scopo |
|---|---|
| A RAW vs B Enhanced | Rispondere alla domanda originale della P12 |
| C RAW vs A RAW; C Enhanced vs B Enhanced | Isolare l'effetto del training misto |
| C RAW vs C Enhanced | Studiare la sensibilità del modello condiviso |
| C fusione media vs C fusione adattiva | Isolare il contributo metodologico di SeaClear |
| Confidenza vs disaccordo/entropia combinati | Verificare l'utilità del Reliability Engine |
| Stress test (facoltativo) | Valutare la robustezza a perturbazioni controllate |

Tre configurazioni di training, eventualmente due seed per configurazione (massimo sei corse complessive della rete, inclusi eventuali addestramenti ausiliari). Le altre valutazioni riutilizzano i checkpoint, salvo diversa scelta esplicitamente contabilizzata. Riportare anche costo computazionale, tempi di inferenza e limiti. Pianificare lo studio di ablation senza promettere miglioramenti prima dei risultati.

Priorità: (1) percorso obbligatorio P12 completo; (2) fusione adattiva con confronto contro media e singole viste; (3) analisi dell'incertezza; (4) stress test e interfaccia. Ridurre prima le estensioni non essenziali se il budget è insufficiente. Roadmap orientativa: giorni 1–5 dati e baseline, 6–10 confronto e sviluppo del contributo, 11–13 test congelato e analisi, 14–15 riproducibilità, relazione e demo. Stack candidato: Python, PyTorch/torchvision, OpenCV, NumPy, SciPy, scikit-learn, Pandas, Matplotlib, Streamlit (solo per demo), Git e Colab. Le versioni delle dipendenze saranno scelte e registrate durante la fase di sviluppo autorizzata.

### 5.1 Metriche e analisi degli errori

La valutazione deve essere eseguita sui pixel validi e sulle stesse immagini per tutti i metodi. Definire TP, FP, FN e TN a livello di pixel per il target `debris`.

| Metrica | Definizione e interpretazione |
|---|---|
| IoU debris (primaria) | `TP / (TP + FP + FN)`; misura la sovrapposizione fra segmentazione e ground truth. |
| Dice debris | `2*TP / (2*TP + FP + FN)`; altra misura di sovrapposizione. |
| Precision | `TP / (TP + FP)`; quanti pixel predetti rifiuto sono corretti. |
| Recall | `TP / (TP + FN)`; quanti pixel veri di rifiuto vengono recuperati. |
| Falsi positivi bio/robot | Per ciascuna supercategoria negativa osservabile, pixel predetti debris nella sua maschera valida negativa / pixel validi di quella maschera. Riportare anche denominatori e frequenze. |
| Boundary F1 (aggiuntiva) | Confronto tra contorni predetti e GT con tolleranza spaziale fissata prima del test. |
| Error Detection AUROC (aggiuntiva) | Usare l'errore binario della classificazione come target e l'incertezza come score per misurare la capacità di ordinare errori e predizioni corrette. |
| Risk–Coverage (aggiuntiva) | Ordinare i pixel per incertezza; a ogni copertura misurare l'errore tra i pixel accettati. Riportare anche copertura del foreground e comportamento su bio/robot per evitare risultati dominati dal background. |
| Costo computazionale | Tempi di preprocessing e inferenza, latenza end-to-end, memoria e dispositivo; comparare singola e doppia vista. |

Fissare la convenzione di aggregazione (ad esempio confusion matrix globale come primaria e risultati per immagine/gruppo come secondari) e la gestione delle maschere vuote, dei denominatori nulli e dei casi privi di classe positiva. Non sostituire arbitrariamente i valori indefiniti con 0 o 1. Non usare l'accuracy globale come unica misura.

Per il confronto dell'incertezza, utilizzare le stesse predizioni finali e cambiare solo il criterio di ordinamento (casuale, entropia/confidenza, disaccordo, indicatore combinato). Se fattibile riportare area sotto la risk–coverage curve e precision–recall per la rilevazione degli errori, dato il loro possibile sbilanciamento. Le soglie operative selettive sono definite su Slano; la maschera binaria completa continua a essere valutata anche senza astensione.

Analizzare risultati per telecamera e dimensione dei rifiuti, come richiesto dal docente. Le classi di dimensione saranno definite a partire dall'area relativa dei poligoni/istanze su dati di sviluppo e mantenute fisse; occorre chiarire come aggregare gli errori su immagini con oggetti di dimensioni differenti e riportare quanti oggetti supportano ogni gruppo. Non trasformare una misura in pixel in massa, volume o area reale. Mostrare variabilità tra scene/sequenze se i metadati lo consentono; eventuale bootstrap per gruppi, non per pixel. Se i gruppi non sono ricostruibili, dichiarare il limite. Confronti fra telecamere o siti possono riflettere differenze nella composizione delle scene, non solo il dispositivo.

Preparare una galleria qualitativa di successi e fallimenti: falsi allarmi su organismi e parti del ROV, oggetti piccoli o incrostati, maschere incomplete, errori ai contorni, predizioni stabili ma errate, casi in cui la correzione aiuta o danneggia. Se un tipo di errore non è osservato, mostrare negativi difficili classificati correttamente e dichiararne l'assenza. Non selezionare solo esempi favorevoli.

### 5.2 Organizzazione tecnica e riproducibilità

Struttura logica suggerita (non struttura già esistente e non obbligo di creazione immediata):

```text
SeaClear/
  data/              # raw non versionati e artefatti derivati
  configs/           # configurazioni, seed, parametri congelati
  src/               # dataset, preprocessing, modelli, training, fusione, metriche
  notebooks/         # audit, esperimenti e percorso Colab riproducibile
  tests/             # verifiche di allineamento, metriche, manifest e leakage
  outputs/           # checkpoint, risultati, figure e log
  app/               # dimostratore opzionale
  README.md
```

Preferire moduli riutilizzabili e configurabili rispetto a copie di notebook quasi identici. Separare training, inference ed evaluation. Conservare configurazione effettiva, seed, ambiente, versione delle dipendenze, hash del manifest, origine dei pesi, versione del codice, checkpoint e log dei tempi. L'inferenza su un nuovo frame deve essere indipendente da annotazioni e da accesso al dataset di test. Prevedere controlli sintetici su rasterizzazione, maschere vuote, pixel ignorati, formule delle metriche e casi limite della fusione (`alpha=0`, `alpha=1`, `alpha=0.5`). Le verifiche del notebook comune non sostituiscono le verifiche di correttezza del metodo.

Per una coppia il catalogo propone 120–160 ore complessive di lavoro. Distribuire responsabilità fra dati/valutazione e metodo/esperimenti con revisione incrociata. Il lavoro sarà suddiviso in incrementi autorizzati dagli studenti; la baseline obbligatoria ha priorità su tutto. Il checkpoint del giorno 2 deve prevedere dati leggibili, manifest, verifica delle annotazioni, primo output reale su pochi campioni e controllo delle risorse; i giorni successivi seguono il calendario ufficiale. Nessuna nuova architettura dopo il giorno 8. Se il budget si riduce, eliminare prima interfaccia e stress test, poi semplificare il gate, mantenendo completo il confronto obbligatorio.

## 6. Consegne finali da tenere a mente

Il professore richiede repository o ZIP con README, codice/notebook Colab, dipendenze e versioni, manifest, configurazioni, fonti/licenze, maschere derivate, pesi o link, metriche CSV/JSON, figure riproducibili e galleria di errori, inclusi casi `bio`/`robot` o negativi difficili corretti. Inoltre relazione di 6–8 pagine, demo di circa tre minuti e nota individuale di mezza pagina per studente. Deve essere possibile ripetere inferenza e calcolo delle metriche senza rifare il training. Questi sono i deliverable previsti a fine progetto, non un incarico da eseguire automaticamente.

Il manifest seguirà lo schema ufficiale `sample_id,path,group_id,split,source_url,license,label_path` (ultimo campo facoltativo), con metadati aggiuntivi utili come sito, telecamera e versione se disponibili. Il dataset rimane fuori dal versionamento; rispettare le esclusioni del `.gitignore`.


## 7. Stato delle decisioni e criteri per le prossime fasi

Sono stabiliti l'obiettivo della P12, il dataset, il protocollo geografico proposto dal professore, la segmentazione binaria e il confronto controllato RAW/Enhanced. Il nostro progetto intende aggiungere il modello a due viste, la fusione adattiva e la valutazione selettiva dell'incertezza. Il laboratorio di robustezza e l'interfaccia sono estensioni da completare se il budget lo consente.

Restano da confermare: versione e struttura della copia locale, metadati di acquisizione, formato e convenzioni delle annotazioni, numerosità effettiva del campione, disponibilità GPU e tempi; architettura finale, parametri di enhancement, feature e fitting della fusione, soglie, aggregazione delle metriche e severità delle perturbazioni. Non dedurre risultati o inventare dati per colmare informazioni mancanti. Ogni decisione metodologica dovrà essere motivata e collegata al protocollo di valutazione.

La specifica descrive il progetto nel suo complesso. Nessuna attività specifica è assegnata da questo documento: le prossime operazioni saranno indicate direttamente dagli studenti.
