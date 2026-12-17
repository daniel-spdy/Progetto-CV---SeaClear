# Giorno 12 di Emilio — valutazione finale su Lokrum

Il 17 dicembre 2026 ho valutato le cinque uscite CPU ufficiali di Daniel sui 100 frame di Lokrum, con soglie, fasce e politica di validità del commit congelato `06e80f7`. Il confronto primario A/B usa gli stessi **6.237.332 pixel validi**, di cui 3.630.238 rifiuto, 95.202 organismi e 2.511.892 robot. Il budget resta a **5/6** addestramenti. [Protocollo](../../../configs/final_protocol.json) · [Consegna di Daniel](../daniel/giorno-11-inferenza-lokrum.md) · [Rapporto del valutatore](giorno-12-lokrum/rapporto.json).

## Confronto primario e viste di C

B Enhanced ottiene un'IoU di **0,582018** contro **0,578280** di A RAW, pari a **+0,3738 punti percentuali**. B recupera i 39.464 pixel di rifiuto persi da A e aggiunge 27.924 falsi positivi. B assegna la classe rifiuto a tutti i pixel validi e coincide esattamente con il riferimento tutto-rifiuto. Il maggiore richiamo spiega il lieve aumento di IoU, con falsi positivi sul 100% di entrambi i gruppi negativi. [Metriche e conteggi globali](giorno-12-lokrum/globali.csv).

| Uscita | IoU | Dice | Precisione | Richiamo | FP bio | FP robot |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A RAW | 0,578280 | 0,732797 | 0,581978 | 0,989129 | 84,38% | 99,48% |
| B Enhanced | 0,582018 | 0,735792 | 0,582018 | 1,000000 | 100,00% | 100,00% |
| C RAW | 0,572589 | 0,728212 | 0,581151 | 0,974915 | 82,39% | 98,43% |
| C Enhanced | 0,579844 | 0,734052 | 0,581119 | 0,996231 | 99,77% | 100,00% |
| C media | 0,570726 | 0,726703 | 0,578501 | 0,976992 | 87,40% | 99,56% |
| Tutto-rifiuto | 0,582018 | 0,735792 | 0,582018 | 1,000000 | 100,00% | 100,00% |

Fra le uscite C, la vista RAW ha le quote più basse di falsi positivi su bio e robot, con il 97,49% di richiamo. La vista Enhanced ottiene l'IoU più alta di C. La media ottiene un'IoU inferiore a entrambe le sue viste sul campione. [Metriche e conteggi globali](giorno-12-lokrum/globali.csv).

## Telecamere e dimensione

| Telecamera | Frame | Pixel validi | Pixel bio | Pixel robot | IoU A | IoU B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bluerobotics HD | 57 | 3.803.580 | 42.695 | 2.511.892 | 0,321093 | 0,328373 |
| Paralenz Vaquita Gen 2 | 7 | 181.663 | 52.507 | 0 | 0,710965 | 0,710965 |
| SIP-E323CV | 36 | 2.252.089 | 0 | 0 | 0,998754 | 1,000000 |

Bluerobotics HD contiene tutto il supporto `robot`. Sulla SIP-E323CV il supporto valido contiene solo rifiuti. L'IoU per telecamera va quindi letta insieme alla composizione delle annotazioni. I tassi su gruppi senza pixel validi sono lasciati vuoti nei CSV. [Tabelle per telecamera e gruppo](giorno-12-lokrum/domini.csv).

Le fasce congelate su Bistrina contengono **220 istanze piccole, 29 medie e 15 grandi**. Il richiamo per istanza usa i pixel validi di ciascuna istanza. IoU e Dice per fascia usano invece i 68, 3 e 5 frame che contengono rifiuti di una sola fascia. L'IoU A/B sui frame con soli rifiuti piccoli è 0,261128/0,261166. I cinque frame della fascia grande hanno solo pixel positivi nel supporto valido e danno IoU 1,0 per A e B. [Conteggi e metriche per fascia](giorno-12-lokrum/dimensioni.csv).

## Affidabilità di C media

| Indicatore | AUROC | AURC | Copertura effettiva | Rischio sui pixel mantenuti |
| --- | ---: | ---: | ---: | ---: |
| Entropia | 0,4635 | 0,4173 | 72,47% | 44,36% |
| Disaccordo | 0,2718 | 0,5882 | 78,46% | 49,93% |
| Combinato | 0,4219 | 0,4380 | 75,23% | 46,49% |
| Casuale atteso | 0,5000 | 0,4277 | 80,00% | 42,77% |

I tre tagli trasferiti da Slano lasciano coperture diverse dall'80% e un rischio superiore al 42,77% sia del riferimento casuale sia dei 6.237.332 pixel senza astensione. L'entropia ottiene un'AURC lievemente inferiore al casuale lungo l'intera curva, mentre l'AUROC rimane sotto 0,5 e il taglio operativo non riduce il rischio. La sintesi riporta anche la copertura dei rifiuti e degli organismi e il tasso di falsi positivi sugli organismi mantenuti. [Sintesi Q3](giorno-12-lokrum/q3-sintesi.csv) · [Curve Q3](giorno-12-lokrum/q3-curve.csv).

## Sei casi verificati nella galleria

| Frame | Osservazione verificata |
| --- | --- |
| `seaclear_04682` | B recupera i 2.806 pixel di rifiuto persi da A. Su questo frame il supporto valido contiene solo rifiuti. |
| `seaclear_03460` | A e B recuperano gli stessi 6.284 pixel di rifiuto. B aggiunge 3.351 falsi positivi su robot e perde IoU. |
| `seaclear_03396` | Una parte del rifiuto è omessa da A e C media, rispettivamente 24.129 e 13.126 pixel validi. |
| `seaclear_04906` | A e B recuperano tutti i 426.368 pixel validi di rifiuto. C media ne perde 86. |
| `seaclear_03560` | Organismi scambiati per rifiuti. A, B e C media danno ciascuno 48.022 falsi positivi bio. |
| `seaclear_03321` | Il cavo del ROV viene classificato come rifiuto nei tre pannelli. B dà 118.366 falsi positivi su robot. |

[Galleria con RGB, riferimento e predizioni](giorno-12-lokrum/galleria.jpg) · [Conteggi per immagine](giorno-12-lokrum/per-immagine.csv).

Fotogrammi e annotazioni derivano da *SeaClear Marine Debris Detection & Segmentation Dataset* (Duras, Ilioudi, Wolf, Palunko e De Schutter, 2024). La galleria usa fotogrammi ridimensionati e maschere derivate. [Dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Licenza CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Riproduzione e verifica incrociata

La valutazione usa l'archivio ufficiale ricomposto dalle due parti di Git. Verificati SHA-256, CRC e 1.042 hash della ricevuta. Il valutatore ha controllato le 500 mappe NPY e le 500 maschere PNG. Il ricontrollo ha confrontato le 600 righe per immagine e le 30 righe per dominio con i conteggi diretti delle maschere, le 18 righe per fascia con il COCO filtrato e i tre punti operativi Q3 con il conteggio dei pixel sotto ciascuna soglia. Due esecuzioni hanno prodotto gli stessi otto file byte per byte. [Verifica e impronte](giorno-12-lokrum/verifica.json).

I tempi registrati per i 100 frame CPU sono **12,01 s per A**, **37,11 s per B** e **49,23 s per C**. Il totale di **100,46 s** include caricamento e verifica dei pesi. Le tre viste di C provengono dalla stessa esecuzione a due passaggi. I tempi comprendono preprocessing, inferenza ed export. Nel replay Colab gli 11 pixel con classe diversa cadono tutti fuori dal supporto valido. IoU, matrici di confusione e falsi positivi per gruppo coincidono con l'export ufficiale. [Tempi di Daniel](../daniel/giorno-12-lokrum-integrita-e-tempi.json) · [Controllo dei pixel Colab](giorno-12-lokrum/replay-colab.json).

Dalla radice del repository, ricomporre lo ZIP, verificarne il checksum e la ricevuta, quindi estrarlo in `outputs/predizioni-lokrum-ricevute`. Usare la cartella `pacchetto` e lo ZIP di valutazione conservati da Emilio nel Giorno 11. Il comando usa una destinazione nuova per il ricalcolo. [Controlli e ingressi](giorno-12-preparazione.md#valutazione-su-lokrum) · [Preparazione delle maschere](giorno-11-slano-e-apertura-lokrum.md).

```powershell
.\.venv-data\Scripts\python.exe scripts/colab_archive_parts.py restore outputs/consegna-emilio-lokrum.zip.parts.json
.\.venv-data\Scripts\python.exe scripts/evaluate_final_campaign.py `
  --split test `
  --data-root outputs/p12-cpu-v1-final-v1-lokrum/pacchetto `
  --predictions outputs/predizioni-lokrum-ricevute `
  --output outputs/giorno-12-lokrum-ricalcolo
```
