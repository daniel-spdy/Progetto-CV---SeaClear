# Giorno 13 di Emilio — errori e limiti del test Lokrum

L'analisi usa i 100 frame di Lokrum valutati con il protocollo congelato in `06e80f7`. Ho verificato le impronte degli otto artefatti del Giorno 12, ricontato il supporto per telecamera dai CSV per immagine e confrontato i casi con la galleria e le categorie COCO. L'analisi integra il confronto su correzione, costi e incertezza di Daniel. Il budget resta a **5/6** addestramenti. [Valutazione del Giorno 12](giorno-12-risultati-lokrum.md) · [Verifica degli artefatti](giorno-12-lokrum/verifica.json) · [Interpretazione di Daniel](../daniel/giorno-13-interpretazione-finale.md).

## Organismi e robot

L'IoU di B Enhanced supera quella di A RAW di **0,3738 punti percentuali**. B recupera tutti i 39.464 pixel di rifiuto persi da A e introduce 27.924 falsi positivi in più. Di questi, **14.871 sono su organismi e 13.053 su robot**. B coincide con il riferimento tutto-rifiuto sul supporto valido, quindi il vantaggio di IoU descrive un aumento del richiamo senza capacità di respingere i negativi annotati. C RAW commette meno falsi positivi di A in entrambi i gruppi, ma lascia 91.063 pixel di rifiuto non rilevati a fronte dei 39.464 di A. [Metriche globali e denominatori](giorno-12-lokrum/globali.csv).

| Caso | Che cosa si vede | Che cosa confermano i conteggi |
| --- | --- | --- |
| `seaclear_03560` | Il riferimento annota pesci come `animal_fish`. | A, B e C media classificano come rifiuto tutti i 48.022 pixel validi di organismo del frame. Questo caso da solo contiene il 50,44% del supporto bio del test, distribuito complessivamente su 10 frame. |
| `seaclear_03321` | Il riferimento comprende un cavo `rov_cable` e una gamba `rov_vehicle_leg`. | B classifica come rifiuto tutti i 118.366 pixel validi di robot delle due regioni. A e C media commettono rispettivamente 117.822 e 118.266 falsi positivi. |
| `seaclear_03460` | Nello stesso frame compaiono rifiuti e una parte del ROV. | A e B recuperano gli stessi 6.284 pixel di rifiuto. B aggiunge 3.351 falsi positivi su robot e l'IoU scende da 0,237043 a 0,210442. |
| `seaclear_04682` | Il contenitore metallico è l'unico oggetto nel supporto valido. | B recupera i 2.806 pixel persi da A. Il punteggio 1,0 di B su questo frame misura il recupero del rifiuto, perché qui il denominatore contiene solo positivi. |

La galleria mostra esempi selezionati con regole deterministiche per illustrare tipi di errore. La loro frequenza nel campione si legge dalle tabelle. [Galleria](giorno-12-lokrum/galleria.jpg) · [Conteggi per immagine](giorno-12-lokrum/per-immagine.csv) · [Preparazione del COCO filtrato](giorno-11-slano-e-apertura-lokrum.md).

## Piccoli rifiuti

Le fasce derivano dai terzili di Bistrina. Usano l'area della maschera rasterizzata divisa per l'area del frame, con limiti di circa 0,921% e 2,469%. Le **220 istanze piccole** di Lokrum hanno richiamo medio sui pixel validi pari a 99,83% per A e 100% per B. Nei **68 frame con rifiuti di sola fascia piccola**, l'IoU aggregata è circa 0,261 per entrambi. A ha 657.681 pixel veri positivi, 3.223 falsi negativi e 1.857.716 falsi positivi. L'errore nel sottoinsieme è quindi dominato dai negativi annotati che vengono inclusi nella maschera. [Definizione delle fasce](../../../configs/final_protocol.json) · [Tabella per dimensione](giorno-12-lokrum/dimensioni.csv).

Il richiamo medio per istanza considera solo i pixel positivi validi di ogni istanza. IoU e Dice per fascia includono anche i falsi positivi e si limitano ai frame con rifiuti di una sola fascia. Nel campione ci sono 29 istanze medie e 15 grandi, ma rispettivamente solo 3 e 5 frame utili per questa IoU. Nei cinque frame della fascia grande tutti i pixel validi sono positivi, e A e B ottengono entrambi IoU 1,0. Le differenze di supporto impediscono di attribuire il divario tra fasce alla sola dimensione. L'area è una misura in pixel e dipende anche da inquadratura e distanza. [Tabelle per fascia e denominatori](giorno-12-lokrum/dimensioni.csv).

## Differenze fra telecamere

| Telecamera | Frame | Frame con bio valido | Frame con robot valido | Quota rifiuto fra i pixel validi | IoU A | IoU B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bluerobotics HD | 57 | 6 | 50 | 32,84% | 0,321093 | 0,328373 |
| Paralenz Vaquita Gen 2 | 7 | 4 | 0 | 71,10% | 0,710965 | 0,710965 |
| SIP-E323CV | 36 | 0 | 0 | 100,00% | 0,998754 | 1,000000 |

Bluerobotics HD contiene tutti i **2.511.892 pixel validi di robot**, pari al **96,35%** dei negativi validi complessivi. È il dominio che mette maggiormente alla prova la distinzione dal ROV. Sulla Paralenz Vaquita Gen 2, A e B classificano come rifiuto tutti i 52.507 pixel validi di organismo. Sulla SIP-E323CV sono valutabili soltanto pixel annotati come rifiuto, perciò l'IoU prossima a 1 descrive il richiamo di questi pixel. Le tre misure riflettono insieme telecamera, contenuto delle scene e annotazioni disponibili. [Metriche per dominio](giorno-12-lokrum/domini.csv).

Per ricostruire i denominatori della tabella si usano le righe `A_RAW` del CSV per immagine, una per frame. Il supporto di un gruppo è presente quando `bio_support` o `robot_support` è maggiore di zero. La quota rifiuto per telecamera è la somma di `tp + fn` divisa per la somma di `valid_pixels`. [Supporto per frame](giorno-12-lokrum/per-immagine.csv).

## Limiti delle annotazioni e del test geografico

- **Supporto parziale.** Sono valutabili **6.237.332 su 207.360.000 pixel originali (3,01%)**. I poligoni di rifiuto, organismo e robot delimitano le regioni valutate. Il fondo privo di annotazione e le sovrapposizioni fra rifiuto e negativi restano fuori dai conteggi. Questa scelta evita di trattare il fondo non descritto come negativo certo. Le metriche misurano l'accordo con i poligoni sulle sole regioni valide. Contorni approssimati e oggetti fuori dai poligoni restano limiti per interpretare il risultato sull'intero frame. [Scheda dati](../../scheda-dati.md) · [Metriche di Lokrum](giorno-12-lokrum/globali.csv).
- **Denominatori e composizione.** Su Lokrum 45 frame contengono solo positivi nel supporto valido, 6 solo negativi e 49 entrambi. A Slano il 93,79% dei pixel validi è rifiuto e il supporto robot è zero. A Lokrum la quota rifiuto scende al 58,20% e compaiono i robot annotati. L'IoU del riferimento tutto-rifiuto segue direttamente la quota di positivi. Il calo tra validation e test riflette quindi anche il cambiamento della composizione del supporto. [Slano](giorno-10-slano-ABC.csv) · [Conteggi di Lokrum](giorno-12-lokrum/per-immagine.csv).
- **Portata geografica e unità indipendenti.** Lo split addestra su Bistrina, sceglie checkpoint e soglie su Slano e usa Lokrum come unico sito finale tenuto fuori. Il campione CPU ha una sola selezione a seed 42. Gruppi di acquisizione più fini del sito non sono confermati, quindi i 100 frame possono comprendere osservazioni correlate. I pixel della stessa scena sono a loro volta dipendenti. Il risultato è descrittivo di questa campagna e non stima la variabilità fra siti, acquisizioni o repliche di addestramento. [Scheda dati](../../scheda-dati.md) · [Manifest del test](../../../manifests/p12-cpu-v1-test.csv).

## Sintesi per la revisione con Daniel

Sul sito tenuto fuori, il lieve aumento di IoU di B coincide con il riferimento tutto-rifiuto e si accompagna al 100% di falsi positivi sui due gruppi annotati. I risultati per telecamera e dimensione vanno presentati accanto al loro supporto. La media C ha IoU inferiore a entrambe le viste singole e i tre tagli Q3 congelati aumentano il rischio sui pixel mantenuti. L'AURC dell'entropia resta lievemente migliore dell'attesa casuale sull'intera curva. Figure, tabelle e conclusioni sono coerenti con il ricontrollo di Daniel. Il testo dei limiti è pronto per la conferma congiunta. [Galleria e metriche](giorno-12-risultati-lokrum.md) · [Revisione e risultati di Daniel](../daniel/giorno-13-interpretazione-finale.md).
