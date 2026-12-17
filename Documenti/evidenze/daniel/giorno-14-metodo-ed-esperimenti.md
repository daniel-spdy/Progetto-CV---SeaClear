# Giorno 14 di Daniel — metodo ed esperimenti per la relazione

Testo di Daniel Spedicato, 17 dicembre 2026. Questa sezione è pronta per
l'integrazione nella relazione di 6–8 pagine con dati, valutazione ed errori
curati da Emilio Pascadopoli. Le configurazioni storiche restano invariate;
il protocollo effettivo finale è [final_protocol.json](../../../configs/final_protocol.json),
congelato nel commit `06e80f7`. Il commit di partenza di questa stesura è
`657e298926f374609b0728c63423da874b4c7846`.

## Metodo

Studiamo la segmentazione semantica binaria dei rifiuti nelle immagini
subacquee SeaClear, confrontando RGB originale e correzione cromatica
classica. Adottiamo il profilo di recupero P12: 200 immagini di Bistrina
per il training, 50 di Slano per la selezione e 100 di Lokrum per il test
finale. I metodi condividono campioni, maschere, inizializzazione, geometria,
loss e budget di ottimizzazione. Valutiamo solo pixel annotati non ambigui;
organismi e robot costituiscono negativi osservabili. Fondo non annotato,
sovrapposizioni fra rifiuti e negativi e padding sono ignorati.

La rete è una U-Net del progetto con encoder MobileNetV3-Small preaddestrato
su ImageNet tramite `MobileNet_V3_Small_Weights.IMAGENET1K_V1` di torchvision.
Le connessioni fra encoder e decoder usano le uscite dei blocchi
0, 1, 3, 8 e 12. Il collo di bottiglia produce 128 canali; i quattro blocchi
del decoder producono 96, 64, 32 e 16 canali con due convoluzioni 3×3 e ReLU
per blocco. Le risalite usano interpolazione bilineare e concatenazione
con le caratteristiche dell'encoder. Una convoluzione 1×1 genera due
logit per pixel, riportati alla risoluzione di ingresso. La probabilità
di rifiuto è la seconda componente della softmax. Parametri e statistiche
BatchNorm dell'encoder rimangono congelati; viene ottimizzato il decoder.
[Implementazione](../../../src/seaclear/model.py).

L'ingresso conserva le proporzioni mediante ridimensionamento del lato
maggiore a 256 pixel e padding centrale fino a 256×256. L'RGB usa
interpolazione bilineare, le maschere discrete nearest neighbor.
La normalizzazione usa media RGB (0,485; 0,456; 0,406) e deviazione
(0,229; 0,224; 0,225). In valutazione si rimuove il padding dalle
probabilità, si riproietta alla geometria originale con interpolazione
bilineare e si applica la soglia inclusiva `p >= t`.

La loss somma Cross-Entropy media e soft Dice della classe rifiuto, con
peso Dice 1 e smoothing ε = 10⁻⁶. Indicando con V i pixel validi del batch,
con p la probabilità di rifiuto e con y il target binario:

`L = CE_V + 1 − (2 Σ_V p·y + ε) / (Σ_V p + Σ_V y + ε)`.

I pixel ignorati non contribuiscono né alla loss né ai gradienti. Un batch
interamente ignorato viene saltato senza aggiornare l'ottimizzatore.
Le maschere valide senza rifiuti rimangono nel calcolo.

## Correzione cromatica

A riceve le immagini RAW. B riceve le stesse immagini elaborate con
White Balance Gray World seguito da CLAHE sulla luminanza. La ricetta,
deterministica e congelata sullo sviluppo, precede ridimensionamento,
padding e normalizzazione. È identica in training e inferenza e non
accede alle annotazioni.

Il White Balance opera sull'RGB codificato: calcola la media dei tre canali
e divide la loro media complessiva per ogni media di canale, limitando
i guadagni fra 0,8 e 1,25 e usando ε = 10⁻⁶. Segue clipping a [0,255]
e arrotondamento `numpy.rint` a uint8. CLAHE usa la conversione OpenCV
RGB→LAB uint8, modifica il solo canale L con `clipLimit=2` e griglia 8×8,
quindi riconverte in RGB. OpenCV headless 4.13.0.92 usa due thread e
OpenCL disattivato. La geometria delle maschere rimane comune ai metodi.
[Ricetta](../../../configs/enhancement_wb_clahe.json).

## Disegno sperimentale e selezione

| Voce | Configurazione comune |
| --- | --- |
| Seed | 42 |
| Dispositivo scientifico | CPU locale, due thread, float32 |
| Batch e caricamento | 2 immagini, `num_workers=0` |
| Ottimizzatore | Adam, learning rate 0,001, weight decay 0 |
| Budget | 20 epoche, 100 aggiornamenti per epoca, 2.000 per rete |
| Augmentation, scheduler, early stopping | Assenti |
| Inizializzazione | Stesso stato iniziale completo verificato tramite SHA-256 |
| Miglior checkpoint | Massima IoU aggregata Slano a soglia 0,50; prima epoca a parità |
| Soglia operativa | Selezionata dopo il checkpoint su Slano, griglia 0,05–0,95 con passo 0,05 |

A e B differiscono nella rappresentazione cromatica. Il modello condiviso
C alterna RAW ed Enhanced sugli aggiornamenti riusciti, iniziando da RAW:
1.000 aggiornamenti per vista e 2.000 complessivi, con un solo stato dei
pesi. La selezione del checkpoint C usa l'IoU della media 50/50 a soglia
0,50. La media è calcolata in float32 sulle probabilità alla risoluzione
del modello prima della riproiezione, senza mediare i logit. Dopo aver
fissato il checkpoint, le tre soglie C sono selezionate separatamente con
la stessa griglia. A parità di IoU nella griglia si privilegia la soglia
più vicina a 0,50 e poi quella più bassa.

| Uscita finale | Epoca selezionata | Soglia |
| --- | ---: | ---: |
| A RAW | 6 | 0,45 |
| B Enhanced | 1 | 0,45 |
| C RAW | 7 | 0,50 |
| C Enhanced | 7 | 0,30 |
| C media | 7 | 0,45 |

Le epoche selezionate individuano i pesi usati in inferenza: tutte e tre le
corse hanno completato il medesimo budget di 20 epoche. I due piloti reali
precedenti, inclusa la prova interrotta, portano il totale a cinque
addestramenti su sei disponibili. Controlli sintetici, riprese della stessa
corsa e riproduzioni da pesi non aggiungono nuovi addestramenti.

## Affidabilità ed estensioni effettivamente valutate

Q3 usa gli errori binari della stessa maschera C media e lo stesso supporto
valido. Confronta entropia binaria normalizzata, differenza assoluta fra le
probabilità RAW ed Enhanced riproiettate, media dei due indicatori e
riferimento casuale analitico. Riporta AUROC di rilevazione degli errori,
average precision, AURC e curve rischio–copertura, con copertura dei rifiuti,
degli organismi e tasso di falsi positivi sugli organismi mantenuti.

I tagli per trattenere circa l'80% dei pixel di Slano sono 0,7675461173
per entropia, 0,1121108532 per disaccordo e 0,4490133822 per combinato.
Su Lokrum sono trasferiti senza ricalibrazione, riportando la copertura
effettivamente ottenuta. Gate, fusione adattiva, stress test e interfaccia
sono esclusi dal perimetro congelato. La media C è una fusione fissa.

## Congelamento, inferenza e riproducibilità

Dopo la selezione su Slano sono stati bloccati checkpoint, soglie,
correzione, regole di validità, fasce di dimensione e indicatori Q3.
L'accesso a Lokrum segue il commit di congelamento e la riproduzione
completa su Slano. La prima inferenza CPU locale sui 100 RGB è il
riferimento scientifico: produce 500 probabilità float32 alla risoluzione
del modello e 500 PNG alla geometria originale. Il calcolo delle metriche
usa i file salvati e non richiede nuovi addestramenti.

I checkpoint migliori servono all'inferenza, gli ultimi checkpoint
conservano anche Adam, epoca, ordine dei dati e stati casuali per la ripresa
a fine epoca. Un'interruzione all'interno di un'epoca riparte dall'ultima
epoca completata. Configurazioni effettive, manifest e relativi hash,
versioni, log, tempi e ricevute accompagnano le consegne. Gli avvii Colab
contengono codice e pesi e salvano sessioni su Drive con verifica delle
impronte e archivi ricomponibili dalle parti condivise tramite Git.

Il replay CPU Colab verifica la portabilità della stessa campagna. Le
versioni locali sono PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu, NumPy 2.5.4
e Pillow 13.0.0; quelle Colab registrate sono 2.14.1+cpu, 0.29.1+cpu,
2.4.6 e 13.0.0, rispettivamente. Il confronto numerico usa tolleranza
assoluta 10⁻⁴ già fissata prima del replay. La valutazione di Emilio
conferma che gli 11 pixel con classe cambiata sono ignorati e non alterano
le metriche ufficiali. Il replay non costituisce una seconda selezione
sul test.

## Risultati da collegare e limiti di questa sezione

I [CSV e l'analisi del giorno 13](giorno-13-interpretazione-finale.md)
contengono il confronto quantitativo completo. In sintesi, il vantaggio
di B su Lokrum è 0,3738 punti percentuali di IoU e coincide con la
predizione tutto-rifiuto sul supporto valido; C media peggiora rispetto
alle due viste singole e tutti i tagli Q3 congelati aumentano il rischio
mantenuto. I costi CPU osservati di A, B e C a due viste sono 12,013,
37,106 e 49,233 secondi per 100 immagini, includendo lettura,
preprocessing, forward ed export.

L'interpretazione deve includere il
[testo di Emilio su errori e limiti](../emilio/giorno-13-errori-e-limiti.md):
supporto parziale delle annotazioni, composizione diversa fra siti e
telecamere, seed singolo e correlazione possibile fra frame. I risultati
non dimostrano generalizzazione a ogni sito, calibrazione probabilistica
o un miglioramento dovuto separatamente a White Balance e CLAHE.

Questa sezione non sostituisce dati e valutazione di Emilio né la
relazione completa. L'attribuzione del dataset, la licenza CC BY 4.0 e
le fonti dei pesi sono raccolte nella [scheda dati](../../scheda-dati.md)
e nella [documentazione dell'inizializzazione](giorno-03-metodo-e-consegna.md).
