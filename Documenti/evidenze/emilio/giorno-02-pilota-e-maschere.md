# Giorno 2 di Emilio, pacchetto pilota e maschere

Attività del 14 dicembre 2026 con assistenza di Codex. Sono pronti 20 esempi di sviluppo con immagini originali, annotazioni e maschere verificate. Il pacchetto è disponibile nella copia locale per il passaggio a Daniel. La prima predizione del modello e la relativa metrica rimangono in attesa della sua parte.

## Campione e controllo visivo

| Sito e split | Telecamera | Immagini |
|---|---|---:|
| Bistrina, train | Bluerobotics HD | 4 |
| Bistrina, train | Paralenz Vaquita Gen 2 | 4 |
| Bistrina, train | SIP-E323CV | 4 |
| Slano, val | Bluerobotics HD | 4 |
| Slano, val | Paralenz Vaquita | 4 |
| **Totale** | | **20, di cui 12 train e 8 val** |

La selezione conserva i nove esempi del giorno 1 e aggiunge 11 immagini dai file locali, con seed 42 e quattro immagini per coppia sito/telecamera. Gli ID sono fissati in [pilot_day2.json](../../../configs/pilot_day2.json). La selezione serve alla verifica tecnica iniziale e copre casi con cavi, organismi, oggetti incrostati e target debris vuoto. Scene vicine rimangono nello stesso split. Il campione definitivo e la verifica dei gruppi restano previsti al giorno 3.

Sono stati ispezionati con Codex tutti i 20 pannelli, affiancando RGB, gruppi rasterizzati e pixel validi. Il [registro delle ispezioni](giorno-02-controllo-visivo.csv) riporta una nota per ogni immagine. Le nove ispezioni precedenti sono comprese nel totale di 20.

- [Tavola 1](giorno-02-tavola-01.jpg) con Slano, Bluerobotics.
- [Tavola 2](giorno-02-tavola-02.jpg) con Bistrina, Paralenz.
- [Tavola 3](giorno-02-tavola-03.jpg) con Slano, Paralenz.
- [Tavola 4](giorno-02-tavola-04.jpg) con Bistrina, Bluerobotics.
- [Tavola 5](giorno-02-tavola-05.jpg) con Bistrina, SIP e cavi ROV.

Le tavole sono derivate dal SeaClear Marine Debris Detection & Segmentation Dataset, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, 2024, CC BY 4.0. Modifiche effettuate: ridimensionamento, sovrapposizione delle maschere e impaginazione. [Fonte del dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1).

## Regole adottate per il pilota

La rasterizzazione usa `pycocotools==2.0.11`, con `frPyObjects`, unione RLE e decodifica nella geometria originale. La procedura segue quella usata dall'API COCO per i poligoni. Si conservano i poligoni originali nel JSON del pacchetto e le tre maschere di gruppo. Il campo `area` del COCO non determina la rasterizzazione. [Riferimento dell'API COCO](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/coco.py).

La policy preliminare scelta è `annotated_only_exclude_cross_group_overlap_v1`.

1. `target` è l'unione dei poligoni delle 29 categorie ricondotte a debris dal mapping verificato il giorno 1.
2. `bio` e `robot` conservano separatamente i negativi osservabili.
3. `conflict` vale 1 dove un poligono debris si sovrappone a un poligono bio o robot.
4. `valid` vale 1 nell'unione dei poligoni annotati, esclusi i conflitti. Le zone senza annotazioni valgono 0 in `valid`. Il target nei pixel ignorati conserva il valore rasterizzato, mentre loss e metriche li escludono tramite `valid`.
5. Le sovrapposizioni fra istanze dello stesso gruppo sono unite. Le eventuali sovrapposizioni bio/robot rimangono negative per il target binario. Per analisi separate delle due categorie si riportano i rispettivi denominatori.
6. Tutte le maschere sono PNG a un canale con valori 0 e 1. Il resize conserva le proporzioni con padding centrato, RGB bilineare e maschere nearest-neighbor. Il padding ha validità zero.

Questa scelta consente di iniziare la prova rispettando il vincolo di ignorare regioni non annotate. La documentazione consultata descrive annotazioni per oggetti e formato COCO, senza fornire nella copia locale una ROI che certifichi ogni pixel del fondale come fondo verificato. Il protocollo definitivo della segmentazione sul fondo completo richiede ancora una decisione motivata in fase di consolidamento dati.

**Le prime metriche del pilota descriveranno soltanto i pixel annotati non ambigui.** Nel campione la validità copre 1.823.561 pixel su 41.472.000, circa il 4,4%. Su Slano 687.746 dei 736.437 pixel validi sono debris, circa il 93,4%. Le prestazioni vanno quindi interpretate con questo supporto ristretto. I pixel senza etichetta possono contenere oggetti visibili, come nel campione `seaclear_03913`.

Sono presenti quattro immagini di training senza debris annotato, incluse due con cavi ROV. Cinque immagini contengono conflitti fra gruppi, per un totale di 4.941 pixel ignorati. Il piccolo campione Slano offre supporto biologico e rifiuti, mentre la misura dei falsi positivi sui robot può restare indefinita per assenza di supporto. Il valutatore riporta denominatore e `null` quando una misura è indefinita.

## Pacchetto pronto per Daniel

Il file locale è `outputs/giorno-02-pilota/pacchetto-pilota.zip`, di **5.199.789 byte**. SHA-256 `bbdbe1643299ec07412d19be1480fbf034ea6c821d8d089b2902d22291336ca8`.

Lo ZIP contiene `manifest.csv` e `data/` alla radice, con 20 immagini JPEG copiate byte per byte, cinque PNG per immagine, JSON con le sole annotazioni selezionate, configurazione, tassonomia, attribuzione e ricevuta degli hash. Tutti i percorsi sono relativi alla radice del pacchetto. Il JSON conserva i nomi originali per provenienza. Per leggere le immagini rinominate usare `path` del manifest e collegare le annotazioni tramite `source_image_id`.

La [copia di consultazione del manifest](giorno-02-manifest.csv) conserva gli stessi byte del manifest nel pacchetto. Per l'esecuzione usare `manifest.csv` estratto dallo ZIP, perché i suoi percorsi fanno riferimento alla cartella `data/` adiacente. Dal commit `23a6e40` lo ZIP originale è condiviso tramite Git come eccezione; le altre copie delle immagini e gli output rigenerabili rimangono esclusi. Le istruzioni sono in [consegna per Daniel](giorno-02-consegna-daniel.md). La ricezione dello ZIP originale nella copia di Daniel è ora attestata nella sua [evidenza del pilota](../daniel/giorno-02-pilota-originale.json).

## Verifiche svolte

- Verificati i 125 hash della ricevuta e la leggibilità dei JPEG e dei PNG selezionati.
- Verificati split, ID univoci e separazione per sito. L'annotazione esportata contiene esclusivamente gli ID del campione.
- Verificati maschere vuote, conflitti, validità, forme e tipi degli array del lettore, padding e presenza di pixel validi dopo resize a 256 pixel in tutti i 20 casi.
- Un caso sintetico con due quadrati da 16 pixel conferma 9 pixel di conflitto esclusi e 14 pixel validi rimanenti.
- La rigenerazione in una cartella separata ha prodotto uno ZIP identico byte per byte. CRC dello ZIP verificato e zero aperture di immagini di Lokrum durante la rigenerazione.
- Il valutatore è stato provato con conteggi calcolabili a mano, denominatori nulli, probabilità non valide e otto mappe artificiali costanti nel suo percorso CLI completo. Le mappe artificiali verificano il programma. La prima valutazione del modello rimane aperta.

Rapporti disponibili in [preparazione](giorno-02-preparazione.json), [verifica del pacchetto](giorno-02-verifica-pacchetto.json), [verifica tecnica](giorno-02-verifica-tecnica.json), [ricevuta file](giorno-02-ricevuta-file.json) e [hash del codice](giorno-02-codice-sha256.json). Ambiente dati locale isolato in `.venv-data`, Python 3.14.8 con dipendenze fissate in [requirements-data.txt](../../../requirements-data.txt). `pip check` superato. Nessun aggiornamento dei pesi effettuato e zero corse di training consumate qui.

Il codice e i metadati sono stati condivisi nel commit `6ff5a9a`; il rapporto
macchina conserva il commit di base precedente all'incremento. Lo ZIP originale
è stato aggiunto nel commit `23a6e40`. Le istruzioni di riproduzione sono nella
[guida comune](../guida-avvio.md#giorno-2-di-emilio-pacchetto-pilota).

## Parte ancora aperta del giorno 2

Daniel ha ricevuto e verificato il pacchetto originale, eseguito il pilota su
Bistrina ed esportato gli otto campioni Slano, registrando aggiornamenti e
risorse CPU. È completato anche il profilo T4 senza aggiornamenti. Evidenze e
istruzioni nella [consegna di Daniel](../daniel/giorno-02-consegna-emilio.md).
Il valutatore di Emilio è stato eseguito da Daniel; rimangono la ricezione del
risultato nella copia di Emilio, il suo ricalcolo e la revisione congiunta delle
otto figure. La checklist finale del giorno 2 resta aperta fino a questi controlli.
