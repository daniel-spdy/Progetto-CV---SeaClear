# Giorno 9 di Emilio — verifica di C e affidabilità su Slano

Ho verificato SHA-256, CRC e i 580 hash della consegna di Daniel. La nuova inferenza CPU ha riprodotto byte per byte **150 NPY e 150 PNG**. Gli indici delle tre viste contengono gli stessi 50 ID Slano. Ho verificato la geometria, ricostruito le maschere con le soglie registrate e controllato la media float32 50/50 a 256 × 256, prima di togliere il padding e riproiettare. Le metriche globali e per immagine e le tabelle per telecamera, gruppo e dimensione coincidono con la consegna. [Ricevuta originale](../daniel/giorno-09-C-consegna.json) · [Controllo della consegna](giorno-09-verifica-consegna-C.json) · [Rapporto delle viste](giorno-09-rapporto-affidabilita.json).

La cronologia conferma lo stesso ordine dei frame di A, 20 epoche e 2.000 passi Adam, alternando 1.000 RAW e 1.000 Enhanced. Ho verificato il migliore all'epoca 7, scelto da C-MEAN a soglia 0,50, e le tre soglie operative sullo stesso checkpoint. La nuova inferenza e i ricalcoli hanno consumato zero corse. Il totale rimane **5/6**. [Regole fissate prima del training](../daniel/giorno-08-decisione-C.md) · [Corsa e ripresa](../daniel/giorno-09-C-finale.md).

## Confronto delle viste

| Metodo | Epoca | Soglia | IoU rifiuti | Recall rifiuti | FP su bio |
|---|---:|---:|---:|---:|---:|
| A RAW | 6 | 0,45 | 93,898% | 99,588% | 91,46% |
| B Enhanced | 1 | 0,45 | 93,786% | 100,000% | 100,00% |
| C-RAW | 7 | 0,50 | 94,094% | 98,903% | 77,14% |
| C-Enhanced | 7 | 0,30 | 93,885% | 99,932% | 97,21% |
| C-MEAN | 7 | 0,45 | 93,991% | 99,159% | 82,99% |

Tutti i metodi usano 9.009.753 pixel validi, fra cui 559.857 bio. Su Slano C-RAW supera A di **0,196 punti di IoU** e C-MEAN di **0,102 punti**. C-MEAN supera A di 0,093 punti. Questi confronti descrivono la validation con un seed e con checkpoint A/B scelti sulla rispettiva vista e checkpoint C scelto sulla media. Il supporto robot è zero e il relativo tasso è indefinito. [Conteggi A/B/C](../daniel/giorno-09-confronto-ABC.csv).

## Affidabilità a parità di predizione

Il riferimento per tutti gli indicatori è la stessa maschera **C-MEAN a soglia 0,45**. Un errore è un FP o un FN su un pixel valido. Il supporto comune comprende 535.655 errori, di cui 464.633 su bio, con rischio senza astensione del 5,945%. La media già verificata è riproiettata alla risoluzione originale per l'entropia binaria normalizzata. Il disaccordo è `|P_RAW - P_Enhanced|`, calcolato pixel per pixel dopo la riproiezione di entrambe le probabilità. Il combinato usa `0,5 × entropia + 0,5 × disaccordo`, peso fissato prima del calcolo. Il riferimento casuale usa l'attesa analitica.

Il rischio è la quota di errori sui pixel mantenuti, partendo dai punteggi più bassi. L'AURC è la media del rischio su tutti i ranghi di copertura, con ordine casuale atteso tra punteggi uguali. AUROC e average precision misurano il rilevamento degli errori. Il punto operativo usa come obiettivo comune circa l'80% di copertura. La soglia su Slano include tutti i pari merito al taglio e segnala per revisione i punteggi superiori. Il CSV della curva mostra i punti da 1% a 100% di copertura. [Sintesi e soglie](giorno-09-affidabilita-sintesi.csv) · [Curva in CSV](giorno-09-risk-coverage.csv).

| Indicatore | AUROC | Average precision | AURC | Rischio a copertura ≈80% | Errori segnalati |
|---|---:|---:|---:|---:|---:|
| Entropia | 0,8694 | 0,3294 | 1,645% | 1,619% | 78,22% |
| Disaccordo | 0,7337 | 0,1515 | 2,839% | 3,912% | 47,35% |
| Combinato 50/50 | 0,8460 | 0,2335 | 1,832% | 1,751% | 76,44% |
| Casuale atteso | 0,5000 | 0,0595 | 5,945% | 5,945% | 20,00% |

| Indicatore a copertura ≈80% | Rifiuti mantenuti | Bio mantenuti | FP fra i bio mantenuti |
|---|---:|---:|---:|
| Entropia | 83,92% | 20,84% | 100,00% |
| Disaccordo | 81,84% | 52,21% | 76,97% |
| Combinato 50/50 | 83,81% | 22,54% | 100,00% |
| Casuale atteso | 80,00% | 80,00% | 82,99% |

Su Slano l'entropia ottiene AUROC e average precision più alte e AURC più bassa. A copertura circa 80%, lascia 116.667 dei 559.857 pixel bio e li classifica tutti come rifiuto. Il miglior rischio aggregato va quindi letto insieme alla copertura dei gruppi e ai falsi allarmi residui. Il combinato 50/50 ottiene risultati inferiori all'entropia in questa analisi descrittiva. L'eventuale uso delle soglie candidate su Lokrum va deciso prima del test. I punteggi ordinano le regioni da rivedere e la maschera binaria completa resta disponibile.

![Curve rischio-copertura di C-MEAN su Slano per i tre indicatori e il riferimento casuale](giorno-09-risk-coverage.png)

## Riproduzione e chiusura del giorno 9

Estrarre lo ZIP originale dopo il controllo SHA-256 e verificare `receipt.json`. Usare lo sviluppo originale estratto, l'inizializzazione comune e le dipendenze CPU, OpenCV e dati già verificate. Per la figura è stato usato `matplotlib==3.11.2`. Usare destinazioni nuove dentro `outputs/`.

```powershell
.\.venv\Scripts\python.exe scripts/run_baseline.py --method C_SHARED --data-root outputs/sviluppo-ricevuto --predict-from outputs/C-finale-ricevuta/checkpoint_best.pt --output outputs/verifica-emilio-C-inferenza
.\.venv-data\Scripts\python.exe scripts/evaluate_shared_views.py --run outputs/C-finale-ricevuta --data-root outputs/sviluppo-ricevuto --output outputs/verifica-emilio-C-metriche
.\.venv-data\Scripts\python.exe scripts/review_day9_reliability.py --data-root outputs/sviluppo-ricevuto --received outputs/C-finale-ricevuta --replay outputs/verifica-emilio-C-inferenza --evaluation outputs/verifica-emilio-C-metriche --output outputs/verifica-emilio-C-affidabilita
```

Il giorno 9 è chiuso con allineamento e riproduzione delle tre viste. Il congelamento finale e la prova da una copia pulita restano ai giorni 10 e 11. Lokrum resta riservato. [Script del ricalcolo](../../../scripts/review_day9_reliability.py) · [Formule del valutatore](../../../src/seaclear/reliability.py) · [Checklist](../../piano-operativo.md#giorno-9).
