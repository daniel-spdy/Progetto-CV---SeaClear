# Giorno 7 di Emilio — errori A/B su Slano

Ho verificato SHA-256, CRC e i 284 hash della consegna finale di B nel commit `2659f6e`. Ho ripetuto l'inferenza di B dal migliore con zero aggiornamenti. I 50 NPY e i 50 PNG coincidono byte per byte con l'originale. Le tabelle B per telecamera, gruppo e dimensione ricalcolate nella copia di Emilio coincidono con quelle di Daniel. [Ricevuta B](../daniel/giorno-07-B-consegna.json) · [Risultati di Daniel](../daniel/giorno-07-B-finale.md) · [Verifica a coppie](giorno-07-verifica-AB.json).

## Comparabilità

I due indici coprono esattamente i 50 ID Slano del manifest congelato, con una predizione per ID. Le due valutazioni usano gli stessi file target, validità, bio, robot e conflitti, verificati con la ricevuta dello sviluppo. Geometria, padding, supporti per immagine e conteggi della consegna coincidono con il ricalcolo dopo la riproiezione. La verifica della parità sui log ritrova la stessa inizializzazione, configurazione comune, ordine dei dati per tutte le 20 epoche e 2.000 aggiornamenti per metodo. Il migliore è l'epoca 6 per A e 1 per B. Entrambe le soglie operative sono 0,45, selezionate con la stessa regola. [Controllo di parità](../daniel/giorno-07-confronto-AB.json) · [Chiusura del giorno 6](giorno-06-verifica-congiunta.md).

## Dove cambiano gli errori

| Pixel validi di Slano | Supporto | Predetti rifiuto da entrambe | Solo da A | Solo da B | Da nessuna |
|---|---:|---:|---:|---:|---:|
| Rifiuti | 8.449.896 | 8.415.074 | 0 | 34.822 | 0 |
| Biologici | 559.857 | 512.023 | 0 | 47.834 | 0 |
| Robot | 0 | 0 | 0 | 0 | 0 |

Con B il tasso di falsi positivi biologici passa dal **91,46% al 100%**. I **47.834** falsi positivi aggiuntivi sono concentrati in 6 frame, tutti Bluerobotics HD. Il solo `seaclear_01430` ne contiene 28.247. B recupera anche **34.822** pixel di rifiuto persi da A in 10 frame. Il bilancio porta l'IoU da 93,898% a 93,786%, **−0,112 punti percentuali**, sullo stesso supporto. Con queste soglie B predice rifiuto su tutti i pixel validi di Slano. Sono risultati descrittivi della validation con un seed. Il tasso robot è indefinito per supporto nullo. [CSV per immagine e transizioni](giorno-07-errori-per-immagine.csv).

## Galleria di sviluppo

Le righe sono scelte in ordine con criteri riproducibili, escludendo gli ID già scelti e risolvendo le parità per ID. Le viste di errore mostrano i soli pixel validi e usano la stessa geometria per A e B. I numeri sono ricavati a piena risoluzione.

| Fotogramma | Criterio e lettura |
|---|---|
| `seaclear_01430` | Massimo numero di falsi positivi biologici comuni, 86.299. Altri 28.247 negativi bio diventano falsi positivi solo in B. |
| `seaclear_04371` | Primo caso rimasto per falsi positivi biologici solo in B, 7.041. A e B recuperano tutti i rifiuti validi del frame. |
| `seaclear_00235` | Primo caso rimasto con supporto bio per rifiuti recuperati solo in B, 3.063. Entrambi mantengono gli stessi falsi allarmi bio. |
| `seaclear_03969` | Primo caso Paralenz per rifiuti recuperati solo in B, 5.639. Il frame ha soli rifiuti validi, quindi il pannello illustra il limite del supporto. |

I pannelli sono derivati da SeaClear Marine Debris Detection & Segmentation Dataset, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, con correzione RGB, ridimensionamento e sovrapposizione delle maschere. [Fonte del dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Licenza CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

![Casi di Slano con RGB originale, RGB corretto, riferimento e mappe degli errori di A e B](giorno-07-galleria-slano.jpg)

## Riproduzione e stato

Con pacchetto di sviluppo, consegne A/B verificate ed estratte, inizializzazione comune e ambiente CPU con `requirements-enhancement.txt`, usare nuove destinazioni dentro `outputs/`.

```powershell
.\.venv\Scripts\python.exe scripts/check_ab_comparability.py --a-run outputs/A-raw-finale-ricevuta --b-run outputs/B-enhanced-finale-ricevuta --output outputs/giorno-07-parita-ricalcolo
.\.venv\Scripts\python.exe scripts/run_baseline.py --method B_ENHANCED --data-root outputs/sviluppo-ricevuto --predict-from outputs/B-enhanced-finale-ricevuta/checkpoint_best.pt --output outputs/verifica-emilio-B-inferenza
.\.venv-data\Scripts\python.exe scripts/evaluate_day6_domains.py --data-root outputs/sviluppo-ricevuto evaluate --method B_ENHANCED --threshold 0.45 --predictions-index outputs/B-enhanced-finale-ricevuta/index.csv --output outputs/verifica-emilio-B-domini
.\.venv\Scripts\python.exe scripts/review_day7_errors.py --data-root outputs/sviluppo-ricevuto --a-run outputs/A-raw-finale-ricevuta --b-run outputs/B-enhanced-finale-ricevuta --b-replay outputs/verifica-emilio-B-inferenza --output outputs/giorno-07-errori-ricalcolo
```

Le tre attività di Emilio del giorno 7 sono complete. È stata riprodotta anche la prova delle due viste su fixture sintetica. La verifica congiunta è chiusa e la decisione su C passa al giorno 8. Budget cumulativo 4/6 e Lokrum riservato. [Chiusura congiunta](giorno-07-verifica-congiunta.md) · [Script della galleria](../../../scripts/review_day7_errors.py) · [Prova sintetica di Daniel](../daniel/giorno-07-due-viste-sintetico.json).
