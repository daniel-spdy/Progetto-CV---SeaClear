# Giorno 3 di Emilio

Il 16 dicembre 2026 è stata congelata la selezione `p12-cpu-v1` per il profilo di recupero a 256 px con encoder congelato. I manifest identificano le immagini e le future maschere. La scelta del profilo definitivo A/B dipende ancora dalle misure di Daniel e dalla verifica congiunta. [Configurazione della selezione](../../../configs/day3_cpu_sample.json).

## Disponibilità e campionamento

| Split | Sito | JPEG estratti disponibili | Selezionati per camera | Totale |
|---|---|---:|---|---:|
| Train | Bistrina | 597 | Bluerobotics HD 82, Paralenz Vaquita Gen 2 85, SIP-E323CV 33 | 200 |
| Validation | Slano | 121 | Bluerobotics HD 36, Paralenz Vaquita 14 | 50 |
| Test | Lokrum | 474 | Bluerobotics HD 57, Paralenz Vaquita Gen 2 7, SIP-E323CV 36 | 100 |

Il campione di sviluppo esclude i 12 ID di Bistrina e gli 8 ID di Slano usati nel pilota. Restano 585 e 113 candidati nei rispettivi siti. La selezione distribuisce le quote in proporzione alla disponibilità per camera e risolve gli arrotondamenti con il metodo dei resti maggiori. All'interno di ciascuna quota si ordina per SHA-256 di seed 42, split e ID. Questa procedura usa disponibilità e metadati amministrativi. Tra i 350 JPEG selezionati non sono emersi duplicati byte per byte. Per Lokrum la verifica si è limitata a ID, percorso, provenienza e hash dei byte compressi. Il controllo dei quasi duplicati resta tra le attività prima delle corse A/B.

I manifest sono separati per sviluppo e test. I percorsi sono relativi alla radice del repository. Il campo `label_path` punta al COCO locale per preparare i dati a partire dagli ID selezionati. Il pacchetto di sviluppo conterrà un JSON filtrato ai soli ID Bistrina/Slano, senza il COCO completo. I percorsi `mask_path`, `valid_path`, `bio_path`, `robot_path` e `conflict_path` indicano le destinazioni previste delle maschere. Il giorno 4 materializzerà quelle di sviluppo. Le maschere del test verranno generate solo nella fase finale. Quando il pacchetto di sviluppo sarà assemblato, i percorsi del suo manifest saranno relativi alla nuova radice e la corrispondenza con gli ID congelati sarà verificata.

- [Manifest Bistrina e Slano](../../../manifests/p12-cpu-v1-sviluppo.csv)
- [Manifest riservato di Lokrum](../../../manifests/p12-cpu-v1-test.csv)
- [Checksum dei manifest](../../../manifests/p12-cpu-v1.sha256)
- [Rapporto della selezione e delle verifiche](giorno-03-verifica-selezione.json)

## Gruppi di acquisizione

Il COCO espone ID, nome e dimensioni delle immagini. I metadati ufficiali verificati al giorno 1 aggiungono sito e telecamera. Nei dati locali di Bistrina, 99 JPEG SIP-E323CV hanno tre prefissi candidati (44, 38 e 17 file). Per i 498 JPEG numerici di Bistrina e i 121 di Slano manca un identificativo di immersione verificato. Il manifest mantiene `group_id` uguale al sito. I prefissi video sono riportati come indizi in `acquisition_hint` per lo sviluppo. [Evidenza dei metadati e della tassonomia](giorno-01-dati-e-contratto.md#tassonomia-e-gruppi-di-acquisizione).

Per questa versione tutti i campioni Bistrina sono assegnati al segmento di training comune. I gruppi disponibili non permettono di riservare con fiducia un insieme indipendente per apprendere il gate. Un eventuale confronto Q2 può partire da media e fusione deterministica su sviluppo, se il tempo e il budget lo consentiranno.

## Regole di rasterizzazione per questo profilo

Si mantiene `annotated_only_exclude_cross_group_overlap_v1` per A e B nel recupero CPU. La scelta usa il mapping verificato di tutte le 40 categorie e applica le stesse maschere alla loss e alle metriche. Il risultato misura la distinzione tra rifiuti e negativi annotati. Il fondo senza poligoni resta fuori dal supporto valutato. [Mapping degli autori](https://github.com/adjuras/seaclear-dataset/blob/0e15f22ebc651a59322d8de0a0c27a2c3f9a12f9/visualization/piechart.py) · [Descrizione delle annotazioni](https://doi.org/10.1038/s41597-024-03759-2).

| Caso | Regola |
|---|---|
| Più poligoni per istanza o più istanze nello stesso gruppo | Unione in geometria originale con `pycocotools` 2.0.11. Conservare poligoni e ID originali per le analisi per dimensione. |
| `unknown_instance` e `branch_wood` | `debris` secondo il gruppo `other_debris` degli autori. `cable_metal` è rifiuto. `rov_cable` è un negativo `robot`. |
| Sovrapposizione di rifiuto con `bio` o `robot` | Registrarla nella maschera `conflict` e porre `valid=0`. La maschera `target` conserva la geometria del poligono di rifiuto. |
| Sovrapposizione `bio` con `robot` | Negativo valido per il compito binario. Per analisi separate, fornire il denominatore di ciascun gruppo. |
| Fondo senza poligoni o padding | `valid=0`. Le maschere discrete restano 0/1 e si ridimensionano con nearest neighbor, centrate insieme all'RGB. |
| Maschera rifiuti vuota | Conservare il frame se ci sono negativi validi. Se un batch è interamente ignorato, saltare l'aggiornamento. |
| Contorni al bordo, poligoni invalidi o formato inatteso | Le coordinate sul bordo sono gestite dal rasterizzatore COCO. Le coordinate fuori immagine, le annotazioni crowd e i formati inattesi fanno fallire il controllo e richiedono revisione. |

## Verifica su sviluppo

Ho decodificato i JPEG e rasterizzato in memoria tutte le 1.368 annotazioni dei 250 frame selezionati. Tutti i frame mantengono pixel validi dopo il resize a 256 px. La prova verifica il supporto della policy. La generazione delle maschere su disco e il controllo dei 40 overlay restano attività del giorno 4.

| Misura a risoluzione originale | Bistrina, train | Slano, validation |
|---|---:|---:|
| Pixel validi | 40.711.018 | 9.009.753 |
| Copertura dei pixel originali | 9,82% | 8,69% |
| Pixel validi `debris` | 32.795.635 | 8.449.896 |
| Pixel validi `bio` | 7.811.968 | 559.857 |
| Pixel validi `robot` | 103.415 | 0 |
| Immagini senza pixel `debris` validi | 38 | 0 |
| Pixel di conflitto esclusi | 195.507 | 10.508 |

I 239 record ufficiali di Slano sono stati associati tramite i metadati site/sensor. Tutti hanno annotazioni di rifiuti e nessuno ha annotazioni `robot`. Il tasso di falsi positivi sui robot è quindi indefinito in questa validation. Sui pixel validi del manifest, un riferimento costante «tutto rifiuto» raggiunge 93,79% di IoU. Questo valore va affiancato alle metriche A/B di Slano per interpretare lo sbilanciamento. Il supporto di Lokrum verrà calcolato nella fase finale.

## Riproduzione e passaggio a Daniel

```powershell
.\.venv-data\Scripts\python.exe -X utf8 scripts/select_day3_sample.py --output outputs/giorno-03-manifest-riproduzione
```

Il comando si esegue dalla radice con l'inventario versionato e la copia locale dei dati. Una seconda generazione ha riprodotto byte per byte i due CSV, i checksum e il riepilogo. La [verifica macchina](giorno-03-verifica-selezione.json) conserva conteggi, quota per camera e supporto della rasterizzazione. La selezione, i manifest e la costruzione delle maschere stabilita qui sono pronti per la verifica congiunta. Daniel deve ancora chiudere misure, ripresa e configurazione del modello prima di confermare il profilo A/B. Budget del progetto invariato a due corse su sei.
