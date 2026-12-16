# Giorno 6 di Daniel: ricetta Enhanced verificata

## Incremento e file

Implementati `src/seaclear/enhancement.py`,
`configs/enhancement_wb_clahe.json`, `scripts/check_enhancement.py` e
`scripts/package_enhancement.py`. La dipendenza aggiuntiva è fissata in
`requirements-enhancement.txt`; il suo scopo è spiegato nel file.
Il modulo dati di Emilio, i formati di scambio e i sorgenti della corsa A
restano invariati. Base del lavoro: commit `1399d79`; i nuovi sorgenti e i
relativi hash sono salvati nel rapporto automatico e nella consegna.

## Ricetta congelata prima di B

Una sola ricetta deterministica, adottata dopo controlli tecnici e visivi
su Bistrina e Slano, senza scegliere parametri tramite IoU:

1. Leggere RGB uint8 alla risoluzione originale, senza usare annotazioni.
2. White Balance Gray World sui valori RGB codificati: per ogni canale,
   guadagno uguale alla media delle tre medie di canale divisa per la propria
   media; denominatore almeno `1e-6`, guadagno limitato a `[0,8; 1,25]`.
   Un frame tutto nero usa guadagni unitari. Non si linearizza sRGB.
3. Moltiplicare in float64, limitare a `[0; 255]` e arrotondare con `np.rint`
   prima di convertire a uint8.
4. Conversione OpenCV RGB → Lab uint8; CLAHE sul solo canale L,
   `clipLimit=2.0`, griglia di **8×8 celle**, poi ritorno a RGB.
5. Lo stesso resize bilineare, letterbox centrato a 256 px e normalizzazione
   ImageNet di A. Il padding non partecipa al WB o a CLAHE.

L'implementazione usa `opencv-python-headless==4.13.0.92`, due thread CPU e
OpenCL disattivato. In Lab i canali a/b sono mantenuti identici prima della
conversione finale; il ritorno a RGB può saturare o arrotondare i colori.
Riferimenti API: [CLAHE OpenCV](https://docs.opencv.org/4.13.0/d6/db6/classcv_1_1CLAHE.html)
e [distribuzione Python](https://pypi.org/project/opencv-python-headless/).

La stessa funzione dovrà essere usata in training e inferenza di B.
`EnhancedDataset` avvolge il lettore condiviso e cambia soltanto `image`.
Per mantenere il lettore RAW invariato, rilegge l'RGB originale: questo costo
aggiuntivo va incluso nella misura completa di B. Non si aggiornano qui
`configs/baseline_ab_cpu.json` o `scripts/run_baseline.py`, ancora dedicato ad A.

## Verifiche e risultati

L'[evidenza completa](giorno-06-enhancement.json) contiene rapporto automatico,
configurazione, hash delle fonti, ambiente e revisione visiva. Verificati tutti
i 200 frame Bistrina e 50 Slano: target, validità, bio, robot, ID, geometria e
padding coincidono con RAW; l'immagine corretta mantiene forma e tipo.
Nessun originale sovrascritto. Controllati anche WB manuale
`[60,120,180] → [75,120,144]`, un caso di clipping su 1/100 pixel,
nero, bianco, grigio, canali nulli, singolo pixel e dimensioni non divisibili
per la griglia. La funzione è deterministica e rifiuta input ambigui.

Sul primo batch Enhanced Bistrina, dall'inizializzazione comune:
logits `[2,2,256,256]`, loss totale 1,43700838, CE 0,72683859,
Dice loss 0,71016985. Pesi e buffer rimangono identici; nessun backward o passo
Adam. Verificate immutate anche tutte le fonti e la configurazione della corsa A.
`pip check` superato; l'installazione di OpenCV non ha cambiato NumPy o PyTorch.

Revisione di cinque tavole, ciascuna con tre esempi buio/mediano/chiaro scelti
per media RGB in ogni coppia sito/telecamera: 15 frame. Ispezionati anche
entrambi i frame oltre le soglie di attenzione dell'audit:

- `seaclear_05157`: clipping WB sul 3,747% dei pixel; canali a 0/255
  aumentati di 1,576 punti percentuali. Riflessi in superficie diventano rosati.
- `seaclear_03964`: clipping WB sul 2,295% dei pixel, con cambiamento del
  colore delle zone chiare del sacco. La quota finale di canali a 0/255
  diminuisce leggermente rispetto a RAW.

La soglia di attenzione è 1% dei pixel tagliati dal WB oppure aumento di
oltre un punto percentuale dei canali RGB agli estremi. Serve a selezionare
casi da ispezionare, non è un vincolo di assenza di clipping. Le due quantità
hanno denominatori diversi. Le tavole mostrano contrasto locale più evidente,
ma anche rumore e dominanti residue: non dimostrano un miglioramento della
segmentazione. I casi critici sono conservati, senza ricercare altre ricette
o modificare le regole del confronto.

Costo medio misurato della sola correzione RGB originale: **0,127339 s/frame**
sulla CPU locale, esclusi lettura e modello. L'audit delle 250 immagini dura
104,738482 s dopo il preflight e include verifiche duplicate, senza le tavole
e il batch finale: non è una stima del tempo completo di B. Il costo iniziale
di OpenCV viene assorbito dai controlli sintetici precedenti alla misura.

## Riproduzione e consegna a Emilio

Nell'ambiente CPU del progetto, con pacchetto di sviluppo verificato,
`requirements-data.txt` già installato e inizializzazione comune disponibile:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-enhancement.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/check_enhancement.py --output outputs/giorno-06-enhancement-ricalcolo
```

Scegliere una destinazione nuova. Il rapporto termina intenzionalmente con
`AUTOMATED_CHECKS_PASSED_VISUAL_REVIEW_PENDING`: la revisione visiva è distinta
ed è attestata nell'evidenza personale, senza modificare il rapporto originale.
La dipendenza OpenCV va installata separatamente dai requisiti PyTorch CPU.
Questa verifica riguarda Windows CPU; non certifica l'ambiente Enhanced Colab.

Consegna `outputs/consegna-emilio-day6-enhancement.zip` e SHA-256 adiacente,
con [ricevuta](giorno-06-enhancement-consegna.json). Include codice, ricetta,
statistiche dei 250 frame, sei tavole, rapporto, revisione e attribuzione.
Estrarre in una cartella nuova e verificare tutti gli hash di `receipt.json`.
I dati originali e l'inizializzazione sono già nelle consegne condivise;
non occorre ripetere alcun addestramento. Nella cartella `audit/` è conservato
anche `rigenera-segnalazioni.py`, che rigenera la tavola dei due casi critici
se usato nel percorso originale dell'audit e con il repository disponibile.

Sono completate validazione della correzione e ispezione di clipping/geometria.
La ricetta è congelata; **B non è ancora avviata**. Il prossimo incremento
collegherà la ricetta a training, checkpoint, ripresa e inferenza di B,
verificando parità di dati, inizializzazione e budget con A.
Budget rete invariato a 3/6. Lokrum non aperto. Ricezione e revisione nella
copia di Emilio restano da attestare.
