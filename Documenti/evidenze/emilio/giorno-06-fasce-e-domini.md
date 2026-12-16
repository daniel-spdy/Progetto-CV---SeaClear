# Giorno 6 di Emilio — dimensione, telecamere e gruppi

Le regole di valutazione sono pronte per A RAW e B Enhanced. Le soglie delle fasce provengono dalle annotazioni del training di Bistrina. Il collaudo usa la baseline A già verificata a Slano, soglia 0,45, con zero aggiornamenti. Il budget resta a 3 corse su 6 e Lokrum rimane riservato. [Verifica della baseline A](giorno-05-verifica-RAW.md) · [Protocollo sperimentale](../../protocollo-sperimentale.md).

## Fasce congelate sui dati di training

Per un'istanza di rifiuto si rasterizza l'unione dei suoi poligoni COCO alla risoluzione originale. Si divide l'area rasterizzata per i pixel dell'intero frame. L'area usa il poligono completo prima del filtro di validità, così la fascia assegnata resta stabile quando si escludono i conflitti dal calcolo del recall. I due terzili sono i ranghi 129 e 257, a partire da 1, delle 385 aree relative positive ordinate. I valori uguali a un taglio entrano nella fascia che termina a quel taglio. [Configurazione congelata e hash delle fonti](../../../configs/p12_size_bands.json).

| Fascia | Quota del frame | Istanze Bistrina |
|---|---|---:|
| Piccola | Fino a 0,92096% incluso | 129 |
| Media | Oltre 0,92096% e fino a 2,46923% incluso | 128 |
| Grande | Oltre 2,46923% | 128 |

Le percentuali in tabella sono arrotondate. Il codice usa le frazioni registrate nel JSON. A 1920 × 1080 i due tagli corrispondono rispettivamente a 19.097 e 51.202 pixel. Il criterio descrive l'estensione visibile in immagine.

Il punteggio di un'istanza è la quota dei suoi pixel **validi** predetti come rifiuto. Le istanze con area rasterizzata nulla e quelle prive di pixel validi sono contate a parte. Si riportano media e mediana delle quote per istanza, con lo stesso peso per ciascuna istanza. In presenza di più istanze sovrapposte, ciascuna contribuisce con il proprio supporto. Per IoU e Dice per fascia si usano solo i frame con tutte le istanze rasterizzate in quella sola fascia e almeno un'istanza con supporto valido. Su quel sottoinsieme il conteggio comprende tutti i pixel validi del frame, anche i negativi.

## Denominatori e risultati per dominio

Per ciascun gruppo negativo `bio` e `robot`, il denominatore è la somma dei pixel nella relativa maschera che hanno `valid=1`. Il numeratore è il numero di questi pixel predetti come rifiuto. Un pixel nell'intersezione valida `bio`–`robot` contribuisce a entrambi i tassi specifici e una sola volta ai conteggi binari globali. La colonna `bio_robot_overlap_valid` registra questa intersezione. Con denominatore zero il tasso è indefinito, rappresentato da una cella vuota nel CSV e da `null` nel JSON.

| Telecamera a Slano | Frame | Pixel validi | IoU A RAW | IoU tutto rifiuto | FP su bio | FP su robot |
|---|---:|---:|---:|---:|---:|---:|
| Bluerobotics HD | 36 | 6.368.413 | 91,456% | 91,209% | 512.023 / 559.857 | Indef. · 0 pixel |
| Paralenz Vaquita | 14 | 2.641.340 | 99,743% | 100,000% | Indef. · 0 pixel | Indef. · 0 pixel |
| Totale Slano | 50 | 9.009.753 | 93,898% | 93,786% | 512.023 / 559.857 | Indef. · 0 pixel |

Tutti i pixel validi dei frame Paralenz sono rifiuti. In quel sottoinsieme IoU e recall coincidono e tutti i falsi positivi biologici osservabili a Slano provengono da Bluerobotics HD. Il gruppo geografico conservativo è Slano, quindi la riga per gruppo coincide con il totale. Le due telecamere condividono il sito e le differenze di composizione delle scene entrano nel confronto. [CSV per telecamera e gruppo](giorno-06-slano-A-domini.csv).

## Risultati per dimensione

| Fascia | Istanze valide | Recall medio per istanza | Recall mediano | Frame con una sola fascia | IoU di questi frame |
|---|---:|---:|---:|---:|---:|
| Piccola | 113 | 99,696% | 100,000% | 7 | 64,377% |
| Media | 70 | 99,182% | 100,000% | 6 | 70,815% |
| Grande | 33 | 99,731% | 100,000% | 2 | 99,118% |

Il recall per istanza misura quanto rifiuto annotato viene recuperato. L'IoU dei frame con una sola fascia comprende anche i falsi positivi e usa sottoinsiemi da 2 a 7 frame. Gli altri 35 frame, con fasce miste, contribuiscono al recall per istanza e alle metriche globali. L'elevato recall va letto insieme al 91,46% di falsi positivi biologici misurati sul totale. [CSV per dimensione](giorno-06-slano-A-dimensioni.csv) · [Rapporto dei controlli](giorno-06-verifica-A.json).

## Riproduzione e collegamento con B

Il valutatore richiede il pacchetto di sviluppo congelato e un indice con tutte e sole le 50 predizioni di Slano. Verifica gli hash dei JPEG, delle maschere, delle annotazioni e della tassonomia usati. Rimuove il padding, riproietta le probabilità e applica la soglia operativa della corsa. Gli esiti di A sono stati verificati con un indice incompleto rifiutato, controlli manuali per tagli esatti, istanze ignorate e supporti nulli, e riconciliazione dei conteggi con il giorno 5. Le due fonti delle probabilità A, consegna di Daniel e nuova inferenza di Emilio, riproducono byte per byte i CSV e il rapporto.

```powershell
# Rigenera le fasce in una nuova destinazione e confrontale con configs/p12_size_bands.json
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto calibrate --output outputs/giorno-06-fasce-ricalcolo.json

# Ripeti la valutazione di A in una cartella nuova
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto evaluate --method A_RAW --threshold 0.45 --predictions-index outputs/A-raw-finale-ricevuta/index.csv --output outputs/giorno-06-slano-A-ricalcolo
```

Il comando per B richiede `--method B_ENHANCED`, l'indice esportato da Daniel e la soglia scelta per B secondo il protocollo comune. Il pacchetto dati e il JSON delle fasce sono condivisi fra A e B. La verifica congiunta attende la ricetta White Balance + CLAHE documentata da Daniel, con i controlli di clipping e geometria. [Script](../../../scripts/evaluate_day6_domains.py) · [Checklist del giorno 6](../../piano-operativo.md#giorno-6).
