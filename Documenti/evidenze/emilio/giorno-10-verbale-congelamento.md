# Giorno 10 — verbale di congelamento proposto da Emilio

**Stato della revisione.** Il confronto sui 50 frame di Slano è chiuso. Emilio ha verificato metriche, soglie, fasce e artefatti nella propria copia. Il presente verbale integra la bozza di Daniel e resta in attesa di approvazione congiunta e del commit finale. La verifica completa da una copia pulita è il passaggio successivo del giorno 11. Per Lokrum è stato verificato soltanto l'hash del manifest. [Bozza di Daniel](../daniel/giorno-10-bozza-congelamento.md) · [Dati e impronte del verbale](giorno-10-congelamento-proposto.json).

## Confronti chiusi su Slano

| Metodo | Epoca | Soglia | IoU rifiuti | Dice | FP bio |
|---|---:|---:|---:|---:|---:|
| Tutto rifiuto | — | — | 93,786% | 96,793% | 100,00% |
| A RAW | 6 | 0,45 | 93,898% | 96,853% | 91,46% |
| B Enhanced | 1 | 0,45 | 93,786% | 96,793% | 100,00% |
| C-RAW | 7 | 0,50 | 94,094% | 96,957% | 77,14% |
| C-Enhanced | 7 | 0,30 | 93,885% | 96,846% | 97,21% |
| C-MEAN | 7 | 0,45 | 93,991% | 96,903% | 82,99% |

Il supporto comune è di 9.009.753 pixel validi, fra cui 8.449.896 rifiuti e 559.857 bio. Il tasso robot è indefinito su Slano per supporto nullo. Ho ricalcolato le tabelle sui cinque export, verificato le griglie di soglia e rigenerato le fasce dalle 385 istanze di Bistrina. C-RAW supera A di 0,196 punti di IoU. La media supera A di 0,093 punti e resta 0,102 punti sotto C-RAW. Il confronto riguarda una validation e un seed. [Tabella con conteggi e denominatori](giorno-10-slano-ABC.csv) · [Analisi dell'incertezza](giorno-09-C-e-affidabilita.md).

## Metodi e regole da approvare

La proposta è riportare A RAW e B Enhanced come confronto primario P12 e le tre viste di C come confronto secondario. Tutte le uscite saranno valutate sugli stessi frame riservati in un'unica campagna. Il riferimento costante «tutto rifiuto» si calcola sul supporto valido della campagna. Il profilo di riferimento per l'inferenza scientifica è CPU locale.

| Checkpoint migliore | Epoca | SHA-256 |
|---|---:|---|
| A RAW | 6 | `030fde1d65e6c88e997f7b53ea6867df6139d16b87c28cc1a567b829c7ed3aa2` |
| B Enhanced | 1 | `110bc01a87b75ef54007127cac436a8f88ddb829c2d50d1687dd1a3896afaf54` |
| C condiviso | 7 | `ac7a97b612d31233bd6f641a3fb6a00f40defe4a432f7b4c8d0d7a2dad785fc5` |

Rimangono U-Net, MobileNetV3-Small congelato, seed 42, lato 256 e configurazione CPU verificata. Il migliore di A e quello di B derivano dalla rispettiva IoU a soglia 0,50 su Slano. C usa un solo migliore scelto dalla IoU di C-MEAN a 0,50. A parità di IoU del checkpoint prevale l'epoca più precoce. A parità di IoU nella griglia delle soglie operative si sceglie la soglia più vicina a 0,50, poi la più bassa. La media di C usa le probabilità float32 a 256 px prima della riproiezione. [Configurazione A/B](../../../configs/baseline_ab_cpu.json) · [Ricetta Enhanced](../../../configs/enhancement_wb_clahe.json) · [Specifiche C](../../../configs/shared_views_cpu.json).

### Dati e metriche

- Campione `p12-cpu-v1` con 200 train Bistrina, 50 validation Slano e 100 test Lokrum. I manifest canonici e la ricevuta dello sviluppo sono vincolati nel JSON. Il gruppo indipendente operativo è il sito. Le misure per telecamera descrivono i domini osservati.
- Conservare la policy `annotated_only_exclude_cross_group_overlap_v1`. I poligoni debris sono uniti nella geometria originale. Bio e robot restano negativi osservabili. Fondo senza annotazione, conflitti tra debris e negativi e padding sono ignorati. Si rimuove il padding, si riproiettano le probabilità con interpolazione bilineare e si applica la soglia inclusiva `p >= soglia`.
- Riportare IoU aggregata dei rifiuti come metrica primaria, Dice, precision, recall e TP, FP, FN, TN. Per ciascun negativo difficile riportare FP e supporto `gruppo ∩ valid`. Con denominatore zero la misura è indefinita. Il delta primario è IoU B meno IoU A in punti percentuali, sullo stesso supporto.
- Disaggregare per telecamera e per dimensione. Le soglie d'area relativa sono 0,009209587191358025 e 0,0246923225308642, con limite superiore incluso. Per fascia riportare media e mediana del recall per istanza, numerosità e IoU/Dice dei frame con una sola fascia e almeno un'istanza valida. Le fasce derivano solo da Bistrina.

### Estensioni

La proposta mantiene la media deterministica di C. Il gate appreso resta escluso per assenza di un gruppo indipendente riservato. Fusione adattiva, stress test e interfaccia restano fuori dal confronto proposto.

Per Q3 si propone un confronto secondario a maschera **C-MEAN 0,45** fissa, con entropia binaria, disaccordo assoluto tra le due probabilità riproiettate, combinato 50/50 e riferimento casuale atteso. L'errore è FP o FN sui pixel validi. Riportare risk–coverage, AURC, AUROC, average precision, copertura di rifiuti e negativi e tasso FP bio residuo. I tagli di revisione candidati, ricavati una volta su Slano al target 80%, sono:

| Indicatore | Massimo punteggio mantenuto su Slano |
|---|---:|
| Entropia | 0,7675461173057556 |
| Disaccordo | 0,11211085319519043 |
| Combinato | 0,4490133821964264 |

La regola mantiene i punteggi fino al taglio incluso. Su Lokrum si riporterebbe la copertura effettiva ottenuta con questi valori e si manterrebbe disponibile la maschera binaria completa. Il riferimento casuale usa l'attesa analitica. Su Slano, all'80% di copertura, l'entropia mantiene il 20,84% dei bio, tutti classificati come rifiuto. Questo limite rimane parte dell'interpretazione. [Analisi e soglie di sviluppo](giorno-09-C-e-affidabilita.md).

## Verifica incrociata e passaggio al giorno 11

Le due sessioni Colab Tesla T4 su quattro RGB Slano hanno restituito tra loro gli stessi 20 NPY e 20 PNG. Rispetto alla CPU, la massima differenza delle probabilità è 1,0252 × 10⁻⁵, sotto la tolleranza 10⁻⁴, con un pixel diverso nella maschera. La prova copre avvio e ripresa del notebook. Per il confronto scientifico restano da verificare da copia pulita tutti i 50 frame Slano, prima di aprire Lokrum. [Prima sessione Colab](../daniel/giorno-10-inferenza-colab-verifica.json) · [Ripresa Colab](../daniel/giorno-10-inferenza-colab-ripresa-verifica.json).

La revisione congiunta deve confermare i cinque metodi, il perimetro Q3, il profilo e il commit finale. Il rapporto registra `4d1a937` come base Git della verifica e conserva le impronte delle aggiunte di Emilio presenti nella copia di lavoro. Manifest e archivi sono identificati dai byte originali. Per sorgenti e configurazioni la verifica rende equivalenti i fine riga Windows e Unix.

Dopo la prova pulita si registra l'accesso al test e si esegue un'unica campagna con le scelte approvate. In caso di interruzione si completa la stessa campagna conservando configurazioni e output. Il budget resta a **5/6**, con zero nuovi addestramenti. [Protocollo di congelamento](../../protocollo-sperimentale.md#metriche-congelamento-e-test) · [Checklist](../../piano-operativo.md#giorno-10).

## Ricalcolo effettuato su Slano

Usare gli archivi già verificati ed estratti e nuove destinazioni dentro `outputs/`.

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto calibrate --output outputs/verifica-giorno-10-fasce.json
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto evaluate --method A_RAW --threshold 0.45 --predictions-index outputs/A-raw-finale-ricevuta/index.csv --output outputs/verifica-giorno-10-A
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto evaluate --method B_ENHANCED --threshold 0.45 --predictions-index outputs/B-enhanced-finale-ricevuta/index.csv --output outputs/verifica-giorno-10-B
.\.venv-data\Scripts\python.exe scripts/evaluate_shared_views.py --run outputs/C-finale-ricevuta --data-root outputs/sviluppo-ricevuto --output outputs/verifica-giorno-10-C
```
