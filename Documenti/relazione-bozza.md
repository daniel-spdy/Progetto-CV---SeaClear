# SeaClear P12 — Segmentazione dei rifiuti marini in un sito tenuto fuori

**Emilio Pascadopoli e Daniel Spedicato**  
Computer Vision · Bozza della relazione

## Sintesi

Misuriamo l'effetto di una correzione cromatica classica sulla segmentazione binaria dei rifiuti marini. Addestriamo su Bistrina, selezioniamo pesi e soglie su Slano e valutiamo 100 frame di Lokrum con le stesse annotazioni per tutti i metodi. La correzione aumenta l'IoU dal 57,83% al 58,20%, ma l'uscita coincide con la predizione tutto-rifiuto sul supporto valido e include tutti i negativi annotati. La media di due viste dello stesso modello scende sotto l'IoU di entrambe le viste singole. I tre tagli di incertezza fissati su Slano aumentano il rischio sui pixel mantenuti di Lokrum. Il confronto mostra perché IoU, falsi positivi e composizione del supporto vanno letti insieme.

## 1. Domanda sperimentale

Su un sito geografico tenuto fuori, modificare il colore migliora la segmentazione dei rifiuti e la loro distinzione da organismi e parti del ROV? Il confronto primario è tra un modello addestrato su RGB originali, **A RAW**, e lo stesso modello addestrato su RGB corretti, **B Enhanced**. Come confronti secondari, usiamo un modello a pesi condivisi **C**, valutiamo le due viste e la loro media, e misuriamo quanto entropia e disaccordo individuano gli errori.

## 2. Dati e annotazioni

Usiamo il rilascio v1 di *SeaClear Marine Debris Detection & Segmentation Dataset*, licenza CC BY 4.0. Il profilo CPU della P12 usa 350 frame, selezionati con seed 42 e quote proporzionali ai JPEG locali disponibili per telecamera. Escludiamo i 20 ID del pilota dallo sviluppo definitivo. L'unità di raggruppamento conservativa è il sito. [Dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Scheda dati](scheda-dati.md).

| Sito | Frame | Uso |
| --- | ---: | --- |
| Bistrina | 200 | Addestramento e definizione delle fasce di dimensione |
| Slano | 50 | Selezione di checkpoint, soglie di segmentazione e tagli di incertezza |
| Lokrum | 100 | Test finale con scelte congelate |

La tassonomia mappa 29 categorie a `debris`, 7 a `bio` e 4 a `robot`. Il target binario è l'unione rasterizzata dei poligoni `debris`. I poligoni `bio` e `robot` delimitano i negativi osservabili. Le zone prive di annotazione e le intersezioni fra rifiuto e negativi sono ignorate. Abbiamo verificato 40 overlay di sviluppo, includendo organismi e cavi del ROV, e controllato i candidati a duplicazione tra split. Su Lokrum sono validi **6.237.332 pixel su 207.360.000 (3,01%)**, di cui 3.630.238 rifiuto, 95.202 organismi e 2.511.892 robot. [Tassonomia e controlli](scheda-dati.md) · [Conteggi finali](evidenze/emilio/giorno-12-lokrum/globali.csv).

## 3. Metodo ed esperimenti

La rete è una piccola U-Net con encoder MobileNetV3-Small preaddestrato su ImageNet. Congeliamo pesi e statistiche BatchNorm dell'encoder e addestriamo il decoder. Ridimensioniamo il lato lungo a 256 pixel mantenendo le proporzioni e aggiungiamo padding centrale. Usiamo interpolazione bilineare per le immagini e nearest neighbor per le maschere. Gli input seguono la normalizzazione ImageNet. La loss somma Cross-Entropy e soft Dice della classe rifiuto sui soli pixel validi.

A riceve i JPEG originali. B applica prima White Balance Gray World con guadagni limitati a `[0,80; 1,25]`, poi CLAHE sul canale di luminanza di Lab con `clipLimit=2` e griglia 8×8. La correzione è identica in addestramento e inferenza. Tutte le reti partono dallo stesso stato iniziale completo e usano Adam con learning rate 0,001, batch 2, seed 42 e 2.000 aggiornamenti in 20 epoche. C alterna le immagini RAW ed Enhanced, 1.000 aggiornamenti per vista. In inferenza le due viste di C usano gli stessi pesi e la media 50/50 è calcolata in `float32` sulle probabilità a 256 pixel.

Selezioniamo il checkpoint con IoU maggiore su Slano a soglia 0,50, usando C media per scegliere il singolo checkpoint di C. Poi selezioniamo le soglie operative di ciascuna uscita sulla griglia 0,05–0,95 con passo 0,05. Le prime epoche sono preferite a parità di IoU nella selezione del checkpoint. Per la soglia si preferisce quella più vicina a 0,50 e poi quella più bassa. A e B usano rispettivamente le epoche 6 e 1, entrambe con soglia 0,45. C usa l'epoca 7 e soglie 0,50, 0,30 e 0,45 per RAW, Enhanced e media. L'accesso a Lokrum segue il congelamento `06e80f7` e la verifica completa su Slano. [Metodo e configurazioni](evidenze/daniel/giorno-14-metodo-ed-esperimenti.md) · [Protocollo finale](../configs/final_protocol.json).

## 4. Valutazione

Rimuoviamo il padding dalle probabilità, le riproiettiamo alla risoluzione originale con interpolazione bilineare e applichiamo `p >= soglia`. Calcoliamo `IoU = TP / (TP + FP + FN)` sommando i conteggi sui pixel validi dei 100 frame prima di calcolare il rapporto. Riportiamo `B − A` in punti percentuali, oltre a Dice, precisione e richiamo. Per organismi e robot, il tasso di falsi positivi è il rapporto tra pixel predetti come rifiuto e pixel validi del gruppo. Lasciamo vuote le metriche con denominatore zero. Il riferimento tutto-rifiuto etichetta come rifiuto ogni pixel valido e ha IoU uguale alla quota di rifiuto nel supporto.

Le fasce piccola, media e grande usano i terzili dell'area rasterizzata relativa al frame, appresi su Bistrina (circa 0,921% e 2,469%). Il richiamo medio per istanza usa i pixel validi di ciascun rifiuto. IoU e Dice per fascia usano i frame con rifiuti di una sola fascia, includendo i negativi validi di quei frame. [Tabelle per telecamera e gruppo](evidenze/emilio/giorno-12-lokrum/domini.csv) · [Tabelle per dimensione](evidenze/emilio/giorno-12-lokrum/dimensioni.csv).

## 5. Risultati

| Uscita | IoU Slano | IoU Lokrum | Dice Lokrum | Precisione | Richiamo | FP bio | FP robot |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A RAW | 0,9390 | 0,5783 | 0,7328 | 0,5820 | 0,9891 | 84,38% | 99,48% |
| B Enhanced | 0,9379 | 0,5820 | 0,7358 | 0,5820 | 1,0000 | 100,00% | 100,00% |
| C RAW | 0,9409 | 0,5726 | 0,7282 | 0,5812 | 0,9749 | 82,39% | 98,43% |
| C Enhanced | 0,9389 | 0,5798 | 0,7341 | 0,5811 | 0,9962 | 99,77% | 100,00% |
| C media | 0,9399 | 0,5707 | 0,7267 | 0,5785 | 0,9770 | 87,40% | 99,56% |
| Tutto-rifiuto | 0,9379 | 0,5820 | 0,7358 | 0,5820 | 1,0000 | 100,00% | 100,00% |

Su Lokrum il guadagno di B su A è **+0,3738 punti percentuali**. B recupera i 39.464 pixel di rifiuto omessi da A e introduce 27.924 falsi positivi aggiuntivi, di cui 14.871 su organismi e 13.053 su robot. B coincide con tutto-rifiuto sul supporto valido. Scambiando tutti i negativi per rifiuti raggiunge richiamo completo, ma perde la capacità di discriminare i gruppi annotati. C RAW ha i tassi di falso positivo più bassi, con il costo di più falsi negativi. C media ha un'IoU inferiore a entrambe le viste singole sul test. [Slano](evidenze/emilio/giorno-10-slano-ABC.csv) · [Lokrum](evidenze/emilio/giorno-12-lokrum/globali.csv).

Nella pipeline CPU locale la lavorazione dei 100 frame richiede **12,01 s per A, 37,11 s per B e 49,23 s per C** con due thread e batch 2. L'esecuzione di C produce tre uscite con due forward. I tempi comprendono lettura, preprocessing, forward ed export. Il totale di 100,46 s include anche caricamento e verifica dei pesi. La misura riguarda la pipeline in batch su questa CPU. [Tempi e configurazione CPU](evidenze/daniel/giorno-12-lokrum-integrita-e-tempi.json).

## 6. Errori per telecamera e dimensione

| Telecamera | Frame | Pixel validi | Pixel bio | Pixel robot | IoU A | IoU B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bluerobotics HD | 57 | 3.803.580 | 42.695 | 2.511.892 | 0,3211 | 0,3284 |
| Paralenz Vaquita Gen 2 | 7 | 181.663 | 52.507 | 0 | 0,7110 | 0,7110 |
| SIP-E323CV | 36 | 2.252.089 | 0 | 0 | 0,9988 | 1,0000 |

Bluerobotics HD contiene tutto il supporto `robot` del test. Sulla SIP-E323CV il supporto valido contiene solo rifiuti, quindi l'IoU alta riflette il richiamo di quei pixel. Nel frame `seaclear_03560`, A, B e C media classificano come rifiuto tutti i 48.022 pixel validi con annotazione di pesci. Nel frame `seaclear_03321` la stessa confusione interessa aree annotate come cavo e gamba del ROV. Nel frame misto `seaclear_03460` A e B rilevano entrambi 6.284 pixel di rifiuto, ma B include 3.351 pixel in più del robot.

Sulle 220 istanze piccole, il richiamo medio è 99,83% per A e 100% per B. Nei 68 frame con rifiuti di una sola fascia piccola l'IoU è invece circa 0,261 per entrambi, con oltre 1,85 milioni di falsi positivi per metodo. Le 29 istanze medie e le 15 grandi forniscono rispettivamente 3 e 5 frame di sola fascia. Nei soli frame con oggetti grandi tutti i pixel validi sono positivi, condizione che favorisce un'IoU elevata. [Tabelle e casi dettagliati](evidenze/emilio/giorno-13-errori-e-limiti.md).

![Galleria dei sei casi Lokrum con RGB, annotazioni e risultati di A, B e C media](evidenze/emilio/giorno-12-lokrum/galleria.jpg)

*Figura 1. Sei casi di Lokrum scelti con regole deterministiche. La legenda distingue rifiuto, negativi validi, falsi positivi, falsi negativi e regioni ignorate. Fotogrammi ridimensionati e maschere derivate dal dataset SeaClear, CC BY 4.0.*

## 7. Trasferimento dell'incertezza

Valutiamo tre indicatori sugli errori della stessa maschera C media a soglia 0,45. Usiamo entropia binaria, disaccordo assoluto fra le due probabilità riproiettate e media di entropia e disaccordo. Confrontiamo i risultati con una selezione casuale attesa, descritta analiticamente. Per ogni indicatore manteniamo i pixel sotto o al taglio fissato su Slano per una copertura di circa 80%. Il rischio è la quota di errori sui pixel mantenuti.

| Indicatore | AUROC Slano | AUROC Lokrum | AURC Lokrum | Copertura Lokrum | Rischio mantenuto |
| --- | ---: | ---: | ---: | ---: | ---: |
| Entropia | 0,8694 | 0,4635 | 0,4173 | 72,47% | 44,36% |
| Disaccordo | 0,7337 | 0,2718 | 0,5882 | 78,46% | 49,93% |
| Combinato | 0,8460 | 0,4219 | 0,4380 | 75,23% | 46,49% |
| Casuale atteso | 0,5000 | 0,5000 | 0,4277 | 80,00% | 42,77% |

Il rischio senza astensione è 42,77%. Tutti e tre i tagli trasferiti aumentano il rischio dei pixel mantenuti. L'entropia ha AURC lievemente migliore del casuale sull'intera curva, pur avendo AUROC sotto 0,5 e un punto operativo peggiore. Il disaccordo ordina male gli errori, risultato compatibile con le due viste che spesso sbagliano negli stessi punti. Questa analisi riguarda il rilevamento degli errori. La calibrazione delle probabilità e i robot trattenuti da Q3 richiederebbero misure dedicate. [Sintesi Q3](evidenze/emilio/giorno-12-lokrum/q3-sintesi.csv) · [Curve rischio–copertura](evidenze/emilio/giorno-12-lokrum/q3-curve.csv).

## 8. Limiti e conclusioni

I risultati riguardano il 3,01% dei pixel originali con annotazioni valide. Su 100 frame, 45 hanno solo rifiuto nel supporto, 6 solo negativi e 49 entrambi. A Slano il 93,79% dei pixel validi è positivo e manca supporto del robot. A Lokrum la quota positiva è 58,20% e i robot annotati sono concentrati nella Bluerobotics HD. Il calo dell'IoU tra siti incorpora questa variazione del denominatore e differenze di scene e telecamere. Il confronto per sensore resta descrittivo. I perimetri dei poligoni e le regioni ignorate limitano le osservazioni sull'intero frame.

Lokrum è un solo sito tenuto fuori. I gruppi più fini del sito non sono confermati e più frame possono provenire dalla stessa acquisizione. Il campione e il seed singolo limitano la stima della variabilità geografica e di addestramento. L'area rasterizzata dipende dall'inquadratura e dalla distanza. Il confronto include la ricetta completa White Balance e CLAHE e lascia aperto il contributo separato delle due operazioni. [Discussione dei limiti](evidenze/emilio/giorno-13-errori-e-limiti.md).

Sul test il piccolo aumento dell'IoU di B coincide con la soluzione tutto-rifiuto, mentre A e C RAW mantengono una capacità limitata di respingere i negativi annotati. La media C e i tagli di incertezza fissati su Slano non danno benefici operativi sul campione. La conclusione dipende dalla lettura congiunta di rifiuti recuperati, falsi allarmi e supporto annotato.

## Riproducibilità e riferimenti

Il repository conserva manifest, configurazioni, codice e versioni delle dipendenze. Il notebook della campagna carica i tre checkpoint migliori e riproduce le cinque uscite dai soli RGB. Il valutatore ricalcola le metriche dalle predizioni e dai riferimenti verificati. La riproduzione CPU locale di Emilio verifica cinque uscite su 100 frame, la persistenza dei risultati e il ricalcolo delle tabelle. Nel replay CPU Colab di Daniel gli 11 pixel con classe cambiata sono tutti ignorati, lasciando inalterate le metriche di segmentazione. Entrambe le prove usano i pesi congelati. [Guida e artefatti](evidenze/guida-avvio.md#campagna-finale-lokrum-predizioni-e-riproduzione) · [Verifica incrociata](evidenze/emilio/giorno-14-prova-notebook.md) · [Controllo Colab](evidenze/emilio/giorno-12-lokrum/replay-colab.json).

- Đuraš, A., Ilioudi, A., Wolf, B., Palunko, I. e De Schutter, B. (2024). *SeaClear Marine Debris Detection & Segmentation Dataset*. [Rilascio v1](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Articolo](https://doi.org/10.1038/s41597-024-03759-2) · [Licenza](https://creativecommons.org/licenses/by/4.0/).
- Traccia P12 e requisiti di riproducibilità del corso di Computer Vision. [Catalogo progetti](Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#p12-segmentare-rifiuti-marini-senza-confonderli-con-organismi-e-robot).
