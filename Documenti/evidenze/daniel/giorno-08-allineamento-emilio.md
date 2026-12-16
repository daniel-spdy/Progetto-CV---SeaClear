# Giorno 8: ricezione del lavoro aggiornato di Emilio

Controllato il commit `af5196802ddadae99ec1e3f041e39985bd148a82`.
Emilio ha chiuso le verifiche congiunte dei giorni 6 e 7: audit Enhanced
ripetuto, nuova inferenza di B identica, confronto A/B, analisi per immagine,
galleria degli errori e prova sintetica delle due viste. Ha inoltre consolidato
tabella, checkpoint, tempi, gruppi e disponibilità di corse per il giorno 8.
Il README è stato aggiornato solo con collegamenti ai documenti.

## Ricalcolo nella copia di Daniel

Verificati gli archivi originali A/B con impronte, CRC e hash interni.
Per il nuovo script di Emilio `review_day7_errors.py` sono stati estratti
soltanto rapporti, ricevute, indici, metriche e predizioni necessari alla
lettura; non si tratta di nuove consegne complete né di corse addestrate.
Le copie parziali e i risultati del controllo sono in
`outputs/verifiche/giorno-08-allineamento-emilio/` e restano esclusi da Git.

Il ricalcolo usa il pacchetto di sviluppo congelato e la nuova inferenza B
già verificata. Coincidono tutte le 50 righe degli errori per immagine,
le transizioni fra predizioni, la scelta dei quattro casi e la galleria JPEG
byte per byte. Ispezionata anche la galleria. L'hash del nuovo script differisce
solo per LF/CRLF; la normalizzazione dei fine riga conferma il codice identico.

Confermati 34.822 pixel di rifiuto recuperati solo da B e 47.834 negativi bio
diventati falsi positivi solo in B. I maggiori falsi allarmi aggiuntivi sono
concentrati in `seaclear_01430`. Il risultato globale resta quello già
misurato: B perde 0,112026 punti percentuali di IoU rispetto ad A.
Coincidono inoltre i quattro hash dei checkpoint, le tabelle A/B e i tempi.

Ricalcolati dall'inventario i conteggi di Bistrina: 597 locali, 200 training,
12 pilota e 385 altri. I tre prefissi candidati documentati compaiono già nel
training; gli altri frame non offrono una separazione di acquisizione attestata.
I conteggi coincidono con il rapporto di Emilio.
[Evidenza completa, comandi e impronte](giorno-08-allineamento-emilio.json).

Non occorrono modifiche a dati, ambiente, ricetta o checkpoint. Nessun nuovo
addestramento o inferenza durante questo riscontro: budget invariato a 4/6.
Nessuna apertura delle immagini o delle etichette di Lokrum.

## Cosa resta del giorno 8 di Daniel

La chiusura di B è già verificata. Restano da registrare la decisione condivisa
su C e sulle estensioni, e la conferma architetturale definitiva. La proposta
di Emilio è proseguire con A/B e tenere C in attesa; questo controllo ne attesta
le basi tecniche, senza trasformarla in una decisione approvata da Daniel.

L'assenza di gruppi riservati impedisce il fitting del **gate appreso** previsto
dal protocollo. Non impedisce di per sé C con la stessa rete e una fusione
deterministica. Quell'opzione richiede però la decisione sul margine di lavoro
per implementazione, addestramento, doppia inferenza, fusione e validazione
entro il giorno 10. Rimangono due corse; C ne consumerebbe una.

L'architettura attuale è U-Net con encoder MobileNetV3-small preaddestrato e
congelato. Non è stata introdotta alcuna nuova architettura e C non è avviata.
Le due voci decisionali e la verifica congiunta del giorno 8 restano aperte.
