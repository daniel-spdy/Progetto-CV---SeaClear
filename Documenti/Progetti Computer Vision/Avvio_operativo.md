# Computer Vision — Avvio operativo dei progetti

1. Scegliete la scheda e il sottoinsieme dei dati. Leggete i vincoli di licenza e annotate la pagina ufficiale della fonte. Per le acquisizioni vostre documentate protocollo, strumenti, unità e riferimenti.
2. Aprite `Avvio_progetto_Colab.ipynb` in Colab con **File → Carica notebook**, oppure in Jupyter locale. Il notebook controlla l'ambiente e i dati; adattatori, classi, modello e valutazione sono parte del vostro progetto.
3. Eseguite C01. Il dispositivo iniziale è CPU; potete selezionare CUDA se il runtime la offre. Non reinstallate `torch` o `torchvision` per questo avvio. Le sole funzioni obbligatorie usano la libreria standard Python.
4. Configurate C02: manifesto, dati, annotazioni e calibrazione devono trovarsi nello stesso runtime. Google Drive è facoltativo. In Colab il disco `/content` è temporaneo.
5. Copiate `manifest_esempio.csv` come `manifest.csv` e sostituite tutte le righe: i percorsi di esempio non sono dati reali. Indicate `sample_id`, `path`, `group_id`, `split`, `source_url`, `license`; `label_path` è facoltativo. Usate percorsi relativi alla cartella del progetto e split `train`, `val`, `test`. Mantenete tutta una scena, immersione, attivazione o sequenza in un unico split. Per P19 closed-set le identità devono comparire in galleria e query, mentre `group_id` identifica l'incontro o la sessione e tiene separati i quasi duplicati; usate `train` per la galleria di riferimento, `val` per le query di sviluppo e `test` per le query finali, documentando questa convenzione. Per una vostra acquisizione è ammesso `source_url=acquisizione_locale`, con descrizione nel README.
6. Per caricare uno ZIP dal computer attivate C03. Lo ZIP deve contenere `manifest.csv` e `data/` alla radice, senza una cartella esterna aggiuntiva. Non inserite password, chiavi o link di download con token. L'estrazione non sovrascrive file: per una nuova importazione completa scegliete una cartella nuova in C02.
7. Eseguite C04–C05 e risolvete gli errori. Senza dati compare `DA_CONFIGURARE`, senza bloccare il salvataggio. Il controllo cerca file mancanti e gruppi condivisi fra split. SHA256 facoltativo individua solo byte identici, non frame simili o immagini ricodificate. La correttezza delle etichette, delle licenze e dei gruppi richiede una verifica vostra.
8. Con C06 salvate i rapporti JSON e `output_avvio.zip`. Attivate `DOWNLOAD_OUTPUTS` per scaricarlo in Colab. Dopo ogni riavvio ripartite da C01 e ricaricate i materiali assenti; i rapporti non sostituiscono il salvataggio di notebook, pesi e risultati del vostro sviluppo.

La cattura da camera USB va eseguita localmente; in Colab caricate le registrazioni e i file di calibrazione. Registrate dispositivo e tempi realmente misurati, senza attribuire alla GPU risultati ottenuti su CPU.

## Dataset integrati nel catalogo

Il [catalogo unico](Catalogo_progetti_Computer_Vision.md) contiene tutti i venticinque temi e le varianti; scegliete un solo percorso minimo. Per CoralscapesV2 caricate nel runtime anche [mappa_coralscapes_v2.json](mappa_coralscapes_v2.json) e [applica_mappa_coralscapes.py](applica_mappa_coralscapes.py), oltre alle immagini/maschere ottenute dal rilascio. Il JSON distingue i sei gruppi P04/P15, il target corallino P09 e la ROI di valutazione; non si applica a Coralscapes V1.

Per rimappare una maschera semantica: `python applica_mappa_coralscapes.py maschera.png gruppi.png --task semantic6`. Per P09 usare `--task coral_binary`; l'output esclude la ROI non valida secondo la GT, quindi serve a training/valutazione, non a predire una ROI su immagini nuove. Per derivare box delle istanze P10: `python applica_mappa_coralscapes.py istanze.png box.json --task fish_boxes`. L'utilità richiede NumPy e Pillow, accetta maschere a un canale o file NPY e non scarica dati né addestra modelli. Gli ID sconosciuti nelle maschere semantiche producono un errore, per evitare rimappature silenziose.

Per una maschera semantica derivata dalla colonna `instance_ids`, aggiungete `--source instances` ai task `semantic6` o `coral_binary`: gli ID di superficie restano invariati e le istanze vengono ricondotte alla loro classe tramite il divisore 2000. Usate file originali dalla configurazione `instances`/Parquet, conservando gli ID. Le anteprime del viewer web possono essere JPEG con perdita: non sono maschere di riferimento e l'utilità le rifiuta anche se il nome file termina in `.png`.

Per P22 il manifest conserva immagini/oggetti sorgente e split; un testo e il suo crop corrispondente appartengono allo stesso split di valutazione. La galleria di retrieval è interna a quello split e non entra nel training: non usare la convenzione galleria=`train` prevista per P19. Per P23 tenete insieme tutte le domande sulla stessa immagine. Per P24 la validation pubblica usata come test didattico resta esclusa dalla scelta dei parametri; per P25 dividete i video/voli prima dei frame.

## Ambiente per i metodi

Il notebook comune usa la libreria standard e non installa i modelli. Per il metodo scelto riusate l'ambiente del notebook del corso pertinente e salvate le versioni della vostra corsa. Su Colab mantenete la coppia `torch`/`torchvision` già compatibile del runtime; per un ambiente locale installatela seguendo il selettore della piattaforma nella documentazione ufficiale PyTorch.

| Percorso | Librerie e strumenti da predisporre |
|---|---|
| Immagini e matching | NumPy, Pillow, Matplotlib, OpenCV, SciPy |
| Baseline classiche | scikit-learn e, per texture o SSIM, scikit-image |
| CNN e segmentazione | PyTorch e torchvision; riusare loader e training loop delle lezioni 10–18 |
| GeoTIFF di P18 | rasterio, oltre a NumPy e scikit-learn |
| Formati COCO | pycocotools o lettura JSON e rasterizzazione dei poligoni |
| SfM e nuvole | COLMAP, Open3D e PyYAML; verificare separatamente la disponibilità CUDA per MVS |
| Feature congelate | Checkpoint ufficiale scelto, revisione e termini dei pesi; evitare l'addestramento del backbone |

Per installare solo le utilità mancanti nel runtime Colab, usare una cella dedicata con `%pip install nome_pacchetto`, prima degli import, e riavviare il runtime soltanto se richiesto. La selezione di dipendenze e versioni deve restare limitata al tema. Nei primi due giorni controllare lettura dei dati, un'inferenza o la baseline classica su pochi campioni; il fatto che il notebook comune termini non certifica l'ambiente dei modelli.
