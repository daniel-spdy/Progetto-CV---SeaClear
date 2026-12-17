# Slano completo su CPU Colab — esito verificato

Sessione `slano50-20261217T100318Z-e4aaf497`, completata il 17 dicembre 2026
alle 10:10:36 UTC. CPU effettiva, nessuna GPU utilizzata. PyTorch
`2.14.1+cpu`, torchvision `0.29.1+cpu`, NumPy `2.4.6`, Pillow `13.0.0`,
OpenCV headless `4.13.0.92`. Non sono le stesse versioni del riferimento
locale, quindi il confronto usa la tolleranza numerica approvata `1e-4`.

Tempi di questa esecuzione: A 8,151852 s, B 33,814627 s, C 36,417858 s.
Sono misure del runtime realmente utilizzato, separate da quelle locali.
Zero aggiornamenti e nessun nuovo addestramento. Totale 5/6.

## Verifica indipendente dell'archivio

Ricevuti ZIP originale e SHA in `outputs/colab/`. Verificati SHA-256, CRC,
tutti gli 849 file, tre migliori checkpoint, protocollo e commit congelato
`06e80f7`. Il file aggiuntivo rispetto agli 848 della prova locale è la
ricevuta del pacchetto di avvio, presente dopo l'upload Colab.

Ricalcolati tutti i 250 confronti di probabilità e maschere, geometrie,
soglie e media C esatta. Massima differenza assoluta
`1.0967254638671875e-05`, sotto la tolleranza. Tutti gli 11 cambi di classe
sono nella banda numerica ammessa intorno alla rispettiva soglia.

- C-RAW: quattro pixel diversi, tutti esclusi dal supporto valido.
- C-MEAN: sette pixel diversi, sei esclusi e uno valido.
- A, B e C-Enhanced: nessun pixel cambia classe.

Il solo pixel valido è in C-MEAN, immagine `seaclear_00335`: un falso
positivo bio diventa un vero negativo. I conteggi Colab di C-MEAN hanno
FP 464.632 e TN 95.225, rispetto ai 464.633 e 95.224 locali. TP e FN
sono invariati. IoU Colab `0.9399122421288036`, locale `0.9399121366928079`.
I conteggi delle altre quattro uscite restano identici.

Il riferimento scientifico locale non viene sovrascritto. Questo esito
documenta la portabilità del replay completo su un ambiente CPU diverso.
La valutazione per camera/dimensione ufficiale resta quella locale già
ricalcolata e verificata; non si dichiara che tutte le metriche Colab siano
identiche dopo il cambiamento di un pixel valido.

[Rapporto completo e coordinate](giorno-11-colab-verifica.json).
Il verificatore non esegue codice presente nell'archivio:

```powershell
.\.venv\Scripts\python.exe scripts/verify_colab_slano.py --archive outputs/colab/slano50-20261217T100318Z-e4aaf497.zip --output outputs/verifica-colab-slano-nuova.json
```

## Condivisione integrale con Emilio

Lo ZIP originale pesa 138.225.114 byte. Viene conservato localmente nella
cartella Colab, insieme al suo SHA; Git condivide due parti da 80.000.000
e 58.225.114 byte, senza ricomprimere o modificare l'archivio:

- `slano50-20261217T100318Z-e4aaf497.zip.part001`
- `slano50-20261217T100318Z-e4aaf497.zip.part002`
- `slano50-20261217T100318Z-e4aaf497.zip.parts.json`
- `slano50-20261217T100318Z-e4aaf497.zip.sha256`

Tutti sono in `outputs/colab/`. Dopo il pull, Emilio ricompone il file con
la libreria standard Python, senza installare pacchetti:

```powershell
python scripts/colab_archive_parts.py restore outputs/colab/slano50-20261217T100318Z-e4aaf497.zip.parts.json
```

La ricomposizione verifica ogni parte, la dimensione totale e l'impronta
originale `8530ee66187d9e7edebe3fa2cd9602c435727960fc5dc5129dbef0c6083ae176`.
Provati il ripristino completo con lo stesso SHA e il rifiuto di una parte
alterata, senza lasciare un file parziale. [Verifica](giorno-11-colab-parti-verifica.json).
Il file ZIP grande è escluso da Git; tutte le sue parti e ricevute sono incluse.

## Stato operativo

Avvio e ripresa completi locali verificati; primo avvio completo Colab
verificato. Non è richiesta un'altra esecuzione per correggere il vecchio
messaggio finale sul congelamento: le scelte sono già state approvate.
Quel testo era ereditato dal notebook del giorno 10 ed è corretto nel
notebook sorgente, senza alterare calcolo, pesi o soglie. Gli archivi già
eseguiti conservano il testo originale come evidenza dell'esecuzione.

Ora resta la verifica incrociata di Emilio sul replay completo e la
registrazione dell'accesso al test prima di qualsiasi uso di Lokrum.
Lokrum non è stato aperto da questa prova.
