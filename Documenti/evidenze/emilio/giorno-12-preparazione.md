# Giorno 12 di Emilio — preparazione della valutazione finale

Il valutatore e la galleria sono pronti. Il collaudo del 17 dicembre 2026 ha usato le predizioni già verificate dei 50 frame di Slano. Restano da valutare i 100 frame di Lokrum e da controllare i casi della galleria dopo la consegna di Daniel. Il protocollo resta quello congelato in `06e80f7`. Il budget resta a **5/6** addestramenti. [Checklist](../../piano-operativo.md#giorno-12) · [Protocollo](../../../configs/final_protocol.json).

## Controlli del collaudo

| Controllo | Esito su Slano |
| --- | --- |
| Predizioni | Verificati 50 ID per ciascuna delle cinque uscite, hash dei checkpoint, epoche, soglie, geometria e corrispondenza tra le probabilità riproiettate e le maschere. Media C esatta in `float32` prima della riproiezione. |
| Totali e denominatori | Coincidono con il Giorno 10 per le cinque uscite e il riferimento tutto-rifiuto. Sono state prodotte 300 righe complessive per immagine e metodo. |
| Disaggregazione | Coincidono tutte le dieci tabelle per dominio e dimensione del replay pulito del Giorno 11. |
| Affidabilità Q3 | Coincidono i 400 punti delle curve e i tre tagli operativi di Slano. |
| Galleria | Cinque casi determinati dalle metriche per immagine, con RGB, riferimento e pannelli A, B e C-MEAN. La regola include organismi e robot quando i relativi esempi sono disponibili. |
| Separazione degli split | L'export di Slano è stato respinto quando passato come input della valutazione di test. |

Il collaudo usa gli stessi pixel validi per tutti i metodi. La metrica primaria è l'IoU aggregata dei rifiuti. La variazione `B − A` si esprime in punti percentuali. Le fasce di dimensione derivano dai limiti già fissati su Bistrina. Per Q3, oltre alle curve descrittive, il valutatore riporta la copertura effettiva ottenuta applicando a ciascun punteggio il rispettivo taglio di Slano. [Rapporto del collaudo](giorno-12-collaudo-slano.json) · [Riferimento globale del Giorno 10](giorno-10-slano-ABC.csv) · [Curve del Giorno 9](giorno-09-risk-coverage.csv).

## Riproduzione su Slano

Dalla radice del repository, con il pacchetto di sviluppo e il replay del Giorno 11 già estratti nelle rispettive cartelle, usare una nuova destinazione dentro `outputs/`. [Preparazione del replay](giorno-11-slano-e-apertura-lokrum.md).

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_final_campaign.py `
  --split val `
  --data-root outputs/d11-clean/outputs/sviluppo-ricevuto `
  --predictions outputs/d11-clean/outputs/replay/workspace/predictions `
  --rgb-manifest outputs/d11-clean/outputs/replay/workspace/inputs/manifest.csv `
  --output outputs/giorno-12-collaudo-slano-ricalcolo
```

## Valutazione appena arriva Lokrum

1. Verificare l'archivio di Daniel con il relativo SHA-256 e la ricevuta, quindi estrarlo. Il valutatore si aspetta il formato di export collaudato sul Giorno 11. Nella stessa radice devono esserci `report.json` dell'inferenza Lokrum e le cinque cartelle `A_RAW`, `B_ENHANCED`, `C_RAW`, `C_ENHANCED` e `C_MEAN`, ciascuna con `index.csv`, mappe NPY e maschere PNG.
2. Usare il pacchetto di valutazione Lokrum del Giorno 11 e avviare il comando qui sotto con il percorso effettivo delle predizioni. Il valutatore verifica lo ZIP di riferimento e la corrispondenza tra manifest, 100 ID e predizioni. [Accesso registrato](giorno-11-accesso-lokrum.json) · [Impronte del pacchetto](giorno-11-maschere-lokrum.json).
3. Controllare le tabelle `globali.csv`, `domini.csv`, `dimensioni.csv` e `per-immagine.csv`, con particolare attenzione ai denominatori. Verificare `q3-sintesi.csv` e `q3-curve.csv` per l'affidabilità e rivedere visivamente `galleria.jpg` per confermare i successi e i fallimenti. Salvare i risultati finali dopo questi controlli e incrociarli con la latenza rilevata da Daniel.

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_final_campaign.py `
  --split test `
  --data-root outputs/p12-cpu-v1-final-v1-lokrum/pacchetto `
  --predictions outputs/predizioni-lokrum-ricevute `
  --output outputs/giorno-12-lokrum
```
