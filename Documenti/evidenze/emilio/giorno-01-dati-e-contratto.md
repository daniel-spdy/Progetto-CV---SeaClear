# Giorno 1 di Emilio e verifica tecnica congiunta

Attività del 14 dicembre 2026 svolte nella copia di Emilio con assistenza di Codex. Il giorno 1 comprende inventario, collegamento dei file alle annotazioni, consultazione delle fonti e avvio del controllo visivo. La verifica congiunta confronta questi risultati con codice ed evidenze condivisi da Daniel.

## Inventario e disponibilità

| Sito | Telecamera | JPEG estratti | JPEG elencati nel RAR |
|---|---|---:|---:|
| Bistrina | Bluerobotics HD | 244 | 1.390 |
| Bistrina | Paralenz Vaquita Gen 2 | 254 | 2.069 |
| Bistrina | SIP-E323CV | 99 | 193 |
| Slano | Bluerobotics HD | 85 | 168 |
| Slano | Paralenz Vaquita | 36 | 71 |
| Lokrum | Bluerobotics HD | 270 | 556 |
| Lokrum | Paralenz Vaquita Gen 2 | 35 | 77 |
| Lokrum | SIP-E323CV | 169 | 339 |
| Jakljan | Bluerobotics HD | 125 | 241 |
| Jakljan | Paralenz Vaquita | 34 | 65 |
| Marseille | SIP-E323CV | 250 | 3.441 |
| **Totale** | | **1.601** | **8.610** |

Il RAR di 1.711.829.309 byte è stato soltanto elencato con `tar -tf`. I suoi 8.610 nomi JPEG distinti coincidono con i nomi dei record immagine del JSON. Le cartelle estratte contengono una parte dei file presenti nell'archivio. Il contenuto compresso dei JPEG resta da verificare quando servirà estrarli. Questa osservazione risolve la discrepanza dei conteggi rilevata nella pianificazione.

Tutti i 1.601 JPEG locali hanno una corrispondenza univoca con `images[].file_name` di `dataset.json`. Sono verificati anche sito e telecamera rispetto ai metadati degli autori. Il JSON contiene 8.610 record immagine, 31.555 annotazioni e 40 categorie. I 7.009 record senza file già estratto sono elencati nell'output rigenerabile `record-senza-file-locale.csv`.

Il controllo di intestazione, modalità RGB, geometria e struttura JPEG è riuscito su tutte le **718 immagini di Bistrina e Slano**. I loro record dichiarano 1920 × 1080 pixel. Le **3.722 annotazioni di queste immagini** hanno segmentazioni a lista con poligoni di lunghezza pari, almeno tre vertici, coordinate finite ed entro i limiti dell'immagine. Questo controllo lascia da esaminare accuratezza semantica, auto-intersezioni, sovrapposizioni e convenzione delle aree prive di etichetta.

Per Lokrum sono stati controllati soltanto nomi, ID, percorso e dominio di provenienza. L'esecuzione di verifica ha contato zero aperture delle immagini di Lokrum. La visualizzazione e il controllo dei poligoni sono limitati allo sviluppo.

Evidenze strutturate disponibili nel [rapporto](giorno-01-inventario.json), nell'[associazione dei 1.601 file](giorno-01-associazione-immagini.csv) e nella [verifica di ripetibilità](giorno-01-verifica.json).

## Tassonomia e gruppi di acquisizione

Il codice ufficiale `visualization/piechart.py`, fissato al commit `0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9`, contiene un mapping esplicito per tutti i 40 nomi locali. Abbiamo ricondotto `plant` e `animal` a `bio`, mantenuto `robot` e ricondotto gli altri gruppi di materiale e `other_debris` a `debris`. Risultano **29 categorie debris, 7 bio e 4 robot**. Il JSON locale usa come `supercategory` il nome stesso della categoria. Il mapping per ID e la provenienza sono nella [tassonomia verificata](giorno-01-tassonomia.json). [Codice degli autori](https://github.com/adjuras/seaclear-dataset/blob/0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9/visualization/piechart.py).

Due casi meritano attenzione. `unknown_instance` e `branch_wood` sono assegnati dagli autori a `other_debris`. `rov_cable` è `robot`, mentre `cable_metal` è un rifiuto metallico. La conversione rispetta queste assegnazioni. L'articolo descrive i tre gruppi semantici e il formato poligonale esportato in COCO. [Articolo degli autori, sezione Data Records](https://doi.org/10.1038/s41597-024-03759-2).

Il file ufficiale `domain_labels_site_sensor_fix.json` associa i nomi immagine a sito e sensore. Il confronto con tutte le cartelle locali è coerente. I nomi delle telecamere sono ricondotti agli alias `BlueROV2`, `Paralenz` e `SST` presenti in questa fonte. [Metadati dei domini](https://github.com/adjuras/seaclear-dataset/blob/0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9/visualization/data/domain_labels_site_sensor_fix.json).

Il COCO locale fornisce per immagine solo `height`, `width`, `id` e `file_name`. Per i file numerici l'immersione rimane sconosciuta. Per le 99 immagini SIP di Bistrina si distinguono tre prefissi video candidati, con 44, 38 e 17 file locali. La loro indipendenza va verificata. Per ora il gruppo conservativo operativo è il sito. Il campo `group_id_candidate` dell'inventario registra gli indizi, utili alla verifica del giorno 3. La disponibilità di gruppi realmente indipendenti interni a Bistrina resta una condizione da risolvere per l'eventuale gate appreso.

Il repository ufficiale cita il rilascio v1 con licenza CC BY 4.0. La copia locale è identificata dall'hash del JSON nel rapporto. La corrispondenza con un checksum pubblico del rilascio resta da attestare. Il portale 4TU non era accessibile tramite lo strumento di consultazione, mentre codice e articolo erano consultabili. [Riferimento al dataset nel repository ufficiale](https://github.com/adjuras/seaclear-dataset/tree/0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9).

## Controllo visivo iniziato

Sono stati aperti e ispezionati con Codex **nove esempi di sviluppo**, selezionati deterministicamente per coprire le cinque coppie sito/telecamera e casi con `bio`, `robot`, assenza di debris annotato e `unknown_instance`. I pannelli affiancano RGB originale e poligoni scalati sulla stessa geometria. Le anteprime hanno una larghezza di 800 pixel per vista. I contorni richiedono un controllo più ravvicinato per i campioni che entreranno nel pilota.

- [Tavola 1](giorno-01-tavola-01.jpg) con i tre sensori di Bistrina.
- [Tavola 2](giorno-01-tavola-02.jpg) con Slano e il cavo ROV.
- [Tavola 3](giorno-01-tavola-03.jpg) con altri esempi biologici, rifiuti e contatti fra poligoni.
- [Registro delle nove ispezioni](giorno-01-controllo-visivo.csv) con ID, classi e osservazioni individuali.

Il cavo ROV sottile del campione `seaclear_05047` segue il tracciato annotato in `robot`. Nel campione `seaclear_02430` compaiono corda e organismi con sovrapposizioni. `seaclear_04090` e `seaclear_04096` hanno solo annotazioni biologiche. La loro eventuale maschera debris sarà vuota rispetto alle annotazioni disponibili. Il controllo completo di circa 20 immagini è previsto per il giorno 2 e quello di 40 per la baseline. L'ispezione assistita viene registrata come tale nel CSV.

Le tavole sono derivate dal SeaClear Marine Debris Detection & Segmentation Dataset, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, 2024, CC BY 4.0. Le modifiche consistono in ridimensionamento, sovrapposizione dei poligoni e impaginazione. [Fonte e attribuzione](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1).

## Contratto iniziale e verifica con le evidenze di Daniel

| Oggetto | Convenzione operativa iniziale |
|---|---|
| Identità | `sample_id=seaclear_<ID COCO a cinque cifre>`, per esempio `seaclear_05047`. `source_image_id` conserva l'intero COCO. La versione della copia è legata all'hash del JSON. |
| Percorsi | Separatore `/`, relativi alla radice dichiarata del pacchetto. Nel pilota si confezioneranno `manifest.csv` e `data/` alla radice, mantenendo gli ID. `path` dell'inventario attuale è relativo alla radice del dataset originale. |
| Gruppi e split | Siti Bistrina/train, Slano/val e Lokrum/test. `group_id` inizialmente conservativo per sito, con indizi video distinti da verificare. |
| Target | PNG a un canale, valori 0 e 1, con 1 per debris. I poligoni saranno uniti in geometria originale. Le sovrapposizioni ambigue richiedono una regola prima della generazione del pilota. |
| Validità | PNG a un canale 0/1. Il tensore è booleano. Il padding e le regioni ignorate valgono 0. La convenzione sul fondo reale senza annotazioni è aperta e va chiusa/documentata prima del primo aggiornamento su dati reali. |
| Geometria | Compatibile con la prova di Daniel. Rapporto d'aspetto preservato, lato massimo portato a `size`, dimensioni arrotondate come nel lettore sintetico e padding centrato. RGB bilineare, maschere nearest-neighbor. Conservare `original_hw`, `resized_hw`, `padding_ltrb`. |
| Tensori | `image` float32 `[B,3,H,W]`, `target` long `[B,H,W]`, `valid` bool `[B,H,W]`. Il candidato di Daniel emette due logits `[B,2,H,W]`. Softmax, canale 1 per la probabilità debris. |
| Parametri pilota | Dimensione e normalizzazione restano configurabili. La prova sintetica usa 256 pixel e media/deviazione ImageNet. La scelta dei pesi preaddestrati e del profilo definitivo resta al giorno 3. |

Il confronto tecnico con `synthetic.py`, `model.py` e con i rapporti di Daniel conferma compatibilità di campi, forme, dtypes e gestione del padding. Il lettore reale sarà sviluppato nel prossimo incremento. Il lettore sintetico accetta esplicitamente le fixture `synthetic-v1`.

Il rapporto Colab di Daniel attesta la prova su Tesla T4, con zero aggiornamenti dei pesi, e riporta il salvataggio su Drive. I rapporti sono accessibili nella copia Git di Emilio e sono stati letti durante questa verifica. **L'accesso di Emilio alla cartella Drive e la rilettura dopo riavvio rimangono da attestare**. Nessuna nuova prova CUDA è stata eseguita qui. [Evidenza originale di Daniel](../daniel/giorno-01-colab-daniel-t4.json).

Nella copia attuale di Emilio Python è 3.14.8 con Pillow 13.0.0 e NumPy 2.5.4. PyTorch e la `.venv` di Daniel sono assenti localmente. Inventario e anteprime sono stati eseguiti su CPU con Python e Pillow. Questo ambiente permette le attività dati del giorno 1. La prova del modello sulla macchina di Emilio richiederà un ambiente compatibile o il runtime Colab.

La verifica tecnica della giornata è completata con contratto iniziale, inventario e nota sulle risorse. Le decisioni semantiche aperte e l'accesso a Drive sono esplicitati per il passaggio a Daniel. La revisione qui documentata usa i suoi artefatti condivisi e le verifiche di questa copia.

## Riproduzione e limiti della verifica

I comandi sono nella [guida condivisa](../guida-avvio.md#giorno-1-di-emilio-inventario-e-anteprime). Lo script impiega Python e Pillow e salva gli artefatti rigenerabili in `outputs/giorno-01-dati/`. Le tre piccole fonti vengono scaricate dal commit fissato e i relativi hash sono salvati nel rapporto. L'opzione per il RAR usa `tar` con supporto RAR.

Una seconda esecuzione con fonti già in cache ha riprodotto identicamente inventario, tassonomia e dodici immagini di anteprima o tavole, per 14 artefatti complessivi confrontati con SHA-256. Sono verificati anche coincidenza dei nomi RAR/COCO e rifiuto di alcuni poligoni malformati. La verifica di apertura delle immagini conta 718 controlli strutturali e nove decodifiche per le anteprime, senza aperture di Lokrum. Il rapporto macchina conserva hash dello script e commit di base. La data e il contesto di esecuzione variano fra ripetizioni.

Le attività svolte non consumano corse di training. Il giorno 2 completa i 20 esempi, risolve la convenzione di validità e prepara manifest e maschere pilota per Daniel.
