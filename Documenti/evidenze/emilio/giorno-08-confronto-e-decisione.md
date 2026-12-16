# Giorno 8 — confronto A/B su Slano e proposta sul metodo C

Il bilancio tecnico A/B è completo sui 50 frame Slano, con un seed per metodo. La verifica della consegna di Daniel conferma che B ha terminato 20 epoche e 2.000 aggiornamenti. Nella copia di Emilio sono stati riletti entrambi i checkpoint CPU di B e quelli di A, con gli hash delle ricevute. Per l'inferenza si usano i migliori, A all'epoca 6 e B all'epoca 1, entrambi con soglia 0,45. Gli ultimi checkpoint conservano l'epoca 20. [Verifica e hash dei checkpoint](giorno-08-confronto-risorse.json) · [Chiusura congiunta del giorno 7](giorno-07-verifica-congiunta.md).

## Confronto tecnico sullo sviluppo

| Misura sui 9.009.753 pixel validi | A RAW | B Enhanced |
|---|---:|---:|
| IoU rifiuti | 93,898% | 93,786% |
| Dice | 96,853% | 96,793% |
| Precision | 94,264% | 93,786% |
| Recall | 99,588% | 100,000% |
| Falsi positivi bio | 512.023 / 559.857 | 559.857 / 559.857 |
| Falsi positivi robot | Indefinito · 0 pixel osservabili | Indefinito · 0 pixel osservabili |

Il riferimento «tutto rifiuto» raggiunge 93,786% di IoU. B coincide con quel riferimento sui pixel validi. Guadagna recall e perde 0,112 punti percentuali di IoU, con 8,54 punti in più di falsi positivi biologici. Il confronto finale mantiene entrambi i metodi e li sottopone a Lokrum dopo il congelamento previsto al giorno 10. [Tabella riprodotta](giorno-08-confronto-AB.csv) · [Analisi degli errori](giorno-07-errori-AB.md).

| Telecamera a Slano | Frame | Pixel validi | IoU A | IoU B | Pixel bio validi |
|---|---:|---:|---:|---:|---:|
| Bluerobotics HD | 36 | 6.368.413 | 91,456% | 91,209% | 559.857 |
| Paralenz Vaquita | 14 | 2.641.340 | 99,743% | 100,000% | 0 |

Slano è l'unico gruppo geografico della validation. I 14 frame Paralenz contengono solo rifiuti fra i pixel validi, quindi il valore perfetto di B descrive il recupero dei positivi su quel supporto. Per dimensione, le 216 istanze valide usano le stesse fasce fissate a Bistrina. Il recall medio per istanza di B è 100% in tutte le fasce. Le IoU sui frame omogenei scendono per piccole e medie e salgono per grandi, su sottoinsiemi da 2 a 7 frame. [Tabelle di A](giorno-06-fasce-e-domini.md#risultati-per-dimensione) · [Telecamere e gruppo di B](../daniel/giorno-07-B-domini.csv) · [Dimensioni di B](../daniel/giorno-07-B-dimensioni.csv).

| Fascia | Istanze valide | Recall medio A | Recall medio B | Frame con una sola fascia | IoU A / B su quei frame |
|---|---:|---:|---:|---:|---:|
| Piccola | 113 | 99,696% | 100,000% | 7 | 64,377% / 62,889% |
| Media | 70 | 99,182% | 100,000% | 6 | 70,815% / 68,450% |
| Grande | 33 | 99,731% | 100,000% | 2 | 99,118% / 100,000% |

## Gruppi disponibili, costi e corse

Incrociando inventario, manifest e ID pilota, i 597 JPEG locali di Bistrina si dividono nei 200 frame di training, 12 del pilota e 385 altri locali. Tutti i 200 frame di training hanno `group_id=Bistrina`. Tra i frame con indizio documentato, ognuno dei tre prefissi candidati SIP compare già nel training. I prefissi sono indizi di provenienza e la separazione fra immersioni non è attestata. [Inventario](giorno-01-associazione-immagini.csv) · [Manifest di sviluppo](../../../manifests/p12-cpu-v1-sviluppo.csv) · [Audit dei gruppi](giorno-08-confronto-risorse.json).

| Indizio di acquisizione a Bistrina | Locali | Train | Pilota | Altri locali |
|---|---:|---:|---:|---:|
| Senza identificativo documentato | 498 | 167 | 8 | 323 |
| SIP del 16/09/2021, 16:15:03 | 44 | 15 | 3 | 26 |
| SIP del 16/09/2021, 17:00:17 | 17 | 7 | 0 | 10 |
| SIP del 17/09/2021, 11:24:42 | 38 | 11 | 1 | 26 |

Per un gate appreso il protocollo richiede predizioni su gruppi di Bistrina separati dall'addestramento dei segmentatori. Oggi i gruppi riservati verificabili sono zero. Il budget rimane **4/6**, quindi sono disponibili due corse. Una C comparabile ne userebbe una. [Protocollo delle estensioni](../../protocollo-sperimentale.md#esperimenti-e-limite-di-calcolo).

| Misura sulla CPU di Daniel | A RAW | B Enhanced |
|---|---:|---:|
| Somma delle 20 epoche con validation e salvataggi | 17 min 52 s | 21 min 08 s |
| Invocazioni complete con selezione della soglia ed export | 19 min 20 s | 22 min 13 s |
| Export finale di Slano | 9,56 s | 11,79 s |

I tempi sono riferimenti osservati sulla stessa CPU in sessioni diverse. L'incremento B sulle invocazioni complete è circa 2 min 53 s. Lo sviluppo della corsa C, la doppia inferenza, la fusione e il controllo di validazione richiedono un margine di lavoro separato. La prova sintetica certifica il passaggio delle due viste nel codice di prova. Nei materiali condivisi manca una finestra di lavoro concordata per completare tutti i passaggi entro il giorno 10. [Tempi misurati da Daniel](../daniel/giorno-07-tempi-AB.csv) · [Criterio di avvio nel piano](../../piano-operativo.md#decisioni-se-il-tempo-stringe).

## Proposta per la decisione con Daniel

**Portare avanti la P12 con A RAW e B Enhanced e tenere C in attesa.** Il confronto obbligatorio ha già pesi, predizioni, tabella e galleria riproducibili. Il gate appreso rimane fuori dal piano attuale per assenza di un gruppo indipendente riservato. La fusione deterministica e l'analisi di affidabilità previste per C seguono la decisione su C. Stress test e interfaccia restano fuori da questo incremento. Le due corse disponibili rimangono in riserva.

La proposta mantiene l'architettura già verificata, U-Net con encoder MobileNetV3-Small preaddestrato e congelato, e rispetta la regola del corso che esclude nuove architetture dopo il giorno 8. Per l'eventuale C, la sola opzione aperta è riusare questa architettura e prevedere esplicitamente il tempo per implementazione, doppia inferenza, fusione deterministica e verifica su Slano entro il giorno 10. Il confronto tecnico e la disponibilità dei checkpoint sono attestati. La decisione condivisa sulle estensioni e la conferma architetturale del giorno 8 restano da registrare con Daniel. [Configurazione già verificata](../../../configs/baseline_ab_cpu.json) · [Checklist](../../piano-operativo.md#giorno-8).

## Riproduzione della tabella comune

Dalla radice del repository, con le consegne originali già estratte e verificate, rigenerare `metriche-globali.csv` e `tempi.csv` in una cartella nuova. Le tabelle per telecamera e dimensione seguono i [comandi di ricalcolo sulle predizioni salvate](giorno-07-errori-AB.md#riproduzione-e-stato).

```powershell
.\.venv\Scripts\python.exe scripts/check_ab_comparability.py --a-run outputs/A-raw-finale-ricevuta --b-run outputs/B-enhanced-finale-ricevuta --output outputs/verifica-tabella-giorno-08
```
