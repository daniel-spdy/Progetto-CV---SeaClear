# Dati multivista marini per P06 e P08

Usare una piccola selezione di **FLSea Stereo**, scena `canyon1`, versione 5. Sono fotografie subacquee reali successive, con coppie destra/sinistra, calibrazione e profondità di riferimento ottenute con fotogrammetria. Le camere guardano in avanti: per un mosaico 2D selezionare superfici localmente quasi piane e controllare la parallasse.

Fonti: [deposito ufficiale FLSea Stereo](https://www.kaggle.com/datasets/viseaonlab/flsea-stereo), [articolo](https://doi.org/10.1002/rob.70291). I dati sono distribuiti con [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): citare gli autori e conservare attribuzione e condizioni della licenza. Lo script non legge credenziali e non richiede l’archivio completo di circa 90.7 GB.

## Avvio locale

Servono Python 3.9 o successivo e una connessione Internet. Il download usa soltanto la libreria standard; non serve una GPU. Aprire un terminale nella cartella che contiene `scarica_flsea_subset.py`.

Controllare il piano senza scaricare o creare file:

```sh
python3 scarica_flsea_subset.py --output dati/flsea --count 30 --with-depth --dry-run
```

Per **P06**, scaricare 30 coppie stereo, le 30 mappe di profondità sinistre e la calibrazione:

```sh
python3 scarica_flsea_subset.py --output dati/flsea --count 30 --with-depth
```

Volume indicativo: circa **240 MB**. Per la sola ricostruzione dalle fotografie, le depth sono facoltative: omettere `--with-depth` riduce il download a circa 167 MB. Le depth servono alla valutazione e non devono diventare punti 3D forniti in ingresso alla ricostruzione SfM.

Per **P08**, scaricare 60 viste sinistre e la calibrazione:

```sh
python3 scarica_flsea_subset.py --output dati/flsea_p08 --count 60 --left-only
```

Volume indicativo: circa **167 MB**. Iniziare il mosaico con 5–10 immagini; usare le restanti per controllare robustezza e fallimenti. L’opzione `--with-depth` può aggiungere riferimenti di profondità anche in modalità `--left-only`, ma non è necessaria alla baseline di matching.

`--count` indica il numero di istanti, fra 1 e 60; il valore predefinito è 30. Gli indici sono sempre `000006, 000012, …`, con passo fisso 6. La calibrazione è sempre inclusa. Il comando con 30 coppie termina all’indice `000180`; con 60 termina a `000360`. `--timeout 60` aumenta a 60 secondi il timeout delle operazioni di rete. Sono previsti due tentativi ulteriori dopo un errore transitorio. Il timeout non rappresenta un limite complessivo per l’intero download.

## Struttura e ripresa

La cartella di destinazione conserva i percorsi del deposito:

```text
dati/flsea/
  manifest.json
  calibration/calibration/dive1_2025_recalc.yaml
  canyon1/canyon1/imgs/LFT/LFT_01_000006.tif
  canyon1/canyon1/imgs/RGT/RGT_01_000006.tif
  canyon1/canyon1/depth/LFT/LFT_01_000006_abs_depth.tif
  ...
```

`manifest.json` registra origine, versione, licenza, file richiesti, stato, byte e SHA-256. Gli hash sono calcolati localmente per verificare la ripresa; non sono checksum pubblicati dagli autori. Ripetere lo stesso comando per riprendere: i file presenti vengono saltati soltanto se dimensione e hash corrispondono al manifest. I trasferimenti incompleti usano un file temporaneo `.part`; soltanto un trasferimento completato sostituisce il file finale. Conservare una copia del manifest insieme ai risultati.

Se il servizio risponde con una quota, una richiesta di login o una pagina HTML, il programma si ferma. Consultare la pagina ufficiale e riprovare quando l’accesso è disponibile; lo script non aggira login o limiti del servizio. I file già completati restano utilizzabili. Un messaggio “Completato” e `complete: true` nel manifest confermano che tutti i file richiesti da quel comando sono presenti.

## Avvio in Colab

Caricare lo script **nello stesso runtime** del notebook con cui si elaboreranno i dati:

```python
from google.colab import files
files.upload()  # selezionare scarica_flsea_subset.py
```

Per P06:

```python
!python /content/scarica_flsea_subset.py --output /content/flsea --count 30 --with-depth
```

Per P08:

```python
!python /content/scarica_flsea_subset.py --output /content/flsea_p08 --count 60 --left-only
```

Per il download e la baseline OpenCV scegliere CPU. La disponibilità di GPU non è garantita. La cartella `/content` viene persa quando il runtime termina: prima di disconnettersi, salvare manifest, risultati e, se necessario, dati su uno spazio persistente. È possibile montare il proprio Drive e copiarvi la cartella:

```python
from google.colab import drive
from pathlib import Path
import shutil

drive.mount('/content/drive')
destinazione = Path('/content/drive/MyDrive/ComputerVision/FLSea_P06')
shutil.copytree('/content/flsea', destinazione, dirs_exist_ok=True)
```

Adattare `flsea` a `flsea_p08` per il mosaico. In un nuovo runtime ripetere il caricamento dello script e copiare i dati persistenti in `/content`, oppure indicare direttamente la cartella persistente in `--output` per riprendere. Aprire un nuovo runtime non trasferisce automaticamente i dati dal precedente. Per SfM fornire anche una modalità locale con COLMAP: la sua disponibilità in Colab va controllata prima di iniziare la ricostruzione.

## Controlli prima dell’elaborazione

- **Unità:** il YAML dichiara la traslazione stereo destra → sinistra in millimetri. Convertirla in metri; la norma della baseline è circa `0.334 m`.
- **Immagini:** usare i parametri intrinseci e di distorsione della camera corrispondente; aggiornare gli intrinseci se si ridimensiona l’immagine.
- **Depth:** leggere i TIFF senza convertirli a 8 bit; verificare unità, convenzione della profondità e pixel non validi prima di calcolare errori. La loro produzione fotogrammetrica comporta buchi e incertezze; non sono una misura laser indipendente.
- **SfM:** le fotografie monoculari da sole danno scala arbitraria. La scala metrica richiede la baseline stereo o un riferimento esterno; non stimarla separatamente su ogni immagine di test usando la sua depth di riferimento.
- **Mosaico:** un’omografia non descrive tutto un fondale con rilievi. Valutare punti manuali indipendenti, errori e viste scartate; non ricavare da questo mosaico copertura geografica o densità biologica.

Il risultato minimo di P06 è una ricostruzione sparsa e la sua verifica; la densificazione è un’estensione. Per P08 bastano mosaici locali e un confronto misurato del matching. Non sono necessarie acquisizioni in mare, nuove telecamere o addestramenti di grandi modelli.
