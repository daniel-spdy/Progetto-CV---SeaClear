# Giorno 5 di Emilio — verifica di A RAW su Slano

Verifica tecnica congiunta completata il 16 dicembre 2026. Daniel ha concluso la corsa `A-raw-p12-cpu-v1-seed42` con 20 epoche e 2.000 aggiornamenti. Nella copia di Emilio sono stati verificati SHA-256, CRC e i 186 hash della consegna originale del commit `a241142`, oltre alla coincidenza dell'inizializzazione comune con la copia locale. La nuova inferenza CPU dal checkpoint migliore ha riprodotto byte per byte **50 NPY e 50 PNG**. Il valutatore condiviso ha ricalcolato tutti i risultati e un secondo conteggio, effettuato direttamente sulle maschere esportate, ha confermato i quattro conteggi per ognuna delle 50 immagini e i denominatori dei negativi. La verifica ha usato soltanto Bistrina e Slano e ha consumato zero corse. Il totale rimane **3/6**. [Consegna di Daniel](../daniel/giorno-05-A-finale.md) · [Ricevuta originale](../daniel/giorno-05-A-consegna.json) · [Rapporto di Emilio](giorno-05-verifica-RAW.json).

## Prima tabella e figura

Per scegliere il checkpoint, Daniel ha confrontato tutte le epoche a soglia 0,50. L'epoca 6 ha raggiunto IoU 0,938511. Sul checkpoint di quell'epoca la griglia fissata ha poi selezionato la soglia operativa 0,45. La tabella usa gli stessi **9.009.753 pixel validi annotati** per A RAW e per il riferimento costante che predice rifiuto ovunque. [CSV con i conteggi e le metriche](giorno-05-tabella-slano.csv).

| Misura | Tutto rifiuto | A RAW, soglia 0,45 |
|---|---:|---:|
| IoU rifiuti | 93,786% | 93,898% |
| Dice | 96,793% | 96,853% |
| Precision | 93,786% | 94,264% |
| Recall | 100,000% | 99,588% |
| TP / FP | 8.449.896 / 559.857 | 8.415.074 / 512.023 |
| FN / TN | 0 / 0 | 34.822 / 47.834 |
| Falsi positivi su `bio` | 559.857 / 559.857 · 100,00% | 512.023 / 559.857 · 91,46% |
| Falsi positivi su `robot` | Indefinito · 0 pixel validi | Indefinito · 0 pixel validi |

A RAW guadagna **0,112 punti percentuali di IoU** e recupera 47.834 veri negativi al costo di 34.822 rifiuti annotati persi. Il 99,587% dei pixel delle immagini intere è predetto come rifiuto. Quest'ultimo dato descrive l'estensione delle predizioni anche nelle aree ignorate dalla metrica. Il pannello illustra il caso `seaclear_04371`, già controllato al giorno 4, dove il riferimento annotato è sparso e la predizione copre quasi tutto il frame. Il risultato indica che IoU e falsi allarmi su `bio` vanno letti insieme nel confronto con B. Il frame deriva dal dataset SeaClear, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, con ridimensionamento e sovrapposizione delle maschere. [Figura](giorno-05-figura-slano.png) · [Scheda dati](../../scheda-dati.md) · [Fonte e licenza CC BY 4.0](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1).

![IoU e falsi positivi su Slano, con RGB, riferimento e predizione di un campione](giorno-05-figura-slano.png)

## Metriche controllate a mano

Con soglia inclusiva 0,50 la prima probabilità vale esattamente la soglia e viene classificata come rifiuto. Nel primo esempio le ultime due posizioni della seconda riga sono ignorate, anche quando il modello predice rifiuto.

```text
Probabilità   0,50  0,80  0,20  0,10     Target   1  0  1  0     Valido   1  1  1  1
              0,90  0,20  0,90  0,80              1  0  0  0              1  1  0  0
```

| Caso a soglia 0,50 | TP, FP, FN, TN | IoU | Dice | Precision | Recall |
|---|---|---:|---:|---:|---:|
| Matrice mista sopra | 2, 1, 1, 2 | 2/4 | 4/6 | 2/3 | 2/3 |
| Predizione vuota con un rifiuto valido | 0, 0, 1, 3 | 0 | 0 | Indef. | 0 |
| Target e predizione vuoti, due negativi validi | 0, 0, 0, 2 | Indef. | Indef. | Indef. | Indef. |
| Tutti i pixel ignorati | 0, 0, 0, 0 | Indef. | Indef. | Indef. | Indef. |
| Primi due esempi aggregati | 2, 1, 2, 5 | 2/5 | 4/7 | 2/3 | 2/4 |

IoU usa `TP/(TP+FP+FN)`, Dice usa `2TP/(2TP+FP+FN)`, precision usa `TP/(TP+FP)`, recall usa `TP/(TP+FN)`. Con denominatore zero il risultato è indefinito, rappresentato da `null` nel rapporto e da una cella vuota nel CSV. Sommare i conteggi dei primi due esempi dà IoU 0,40. La media delle loro IoU per immagine dà 0,25. Per P12 si usa l'aggregazione dai conteggi.

## Riproduzione

Usare il pacchetto di sviluppo originale già verificato in `outputs/sviluppo-ricevuto/` e l'inizializzazione comune del giorno 3. Confrontare lo SHA-256 dello ZIP di Daniel con il valore registrato nella ricevuta, estrarre in una cartella nuova e verificare `receipt.json`. Le destinazioni dei comandi seguenti devono essere nuove. L'inferenza usa l'ambiente CPU del progetto e il riepilogo grafico richiede `matplotlib==3.11.2` oltre alle dipendenze in `requirements-data.txt`. [Preparazione dei dati](giorno-04-sviluppo-e-consegna.md#passaggio-a-daniel) · [Codice dei controlli](../../../scripts/review_day5_raw.py).

```powershell
Get-FileHash outputs/consegna-emilio-A-raw-finale.zip -Algorithm SHA256
Expand-Archive -LiteralPath outputs/consegna-emilio-A-raw-finale.zip -DestinationPath outputs/A-raw-finale-ricevuta
$received = "outputs/A-raw-finale-ricevuta"
$receipt = Get-Content "$received/receipt.json" -Raw | ConvertFrom-Json
foreach ($file in $receipt.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath (Join-Path $received $file.Name) -Algorithm SHA256).Hash -ne $file.Value) {
        throw "SHA-256 diverso per $($file.Name)"
    }
}

.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto --predict-from "$received/checkpoint_best.pt" --output outputs/verifica-inferenza-A-finale
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/sviluppo-ricevuto --predictions-index "$received/index.csv" --output outputs/verifica-emilio-A-finale --size 256 --threshold 0.45
.\.venv-data\Scripts\python.exe -m pip install matplotlib==3.11.2
.\.venv-data\Scripts\python.exe scripts/review_day5_raw.py --data-root outputs/sviluppo-ricevuto --received $received --replay outputs/verifica-inferenza-A-finale --evaluation outputs/verifica-emilio-A-finale --output outputs/giorno-05-riepilogo
```

La prova di Emilio a due thread ha misurato 1,92 s per i forward sulle 50 immagini e 10,77 s per inferenza ed export, escluso preflight. I tempi riguardano la sua macchina e i rapporti locali conservano i dettagli. [Tempi della corsa di Daniel](../daniel/giorno-05-A-finale.md#verifiche-e-costi).
