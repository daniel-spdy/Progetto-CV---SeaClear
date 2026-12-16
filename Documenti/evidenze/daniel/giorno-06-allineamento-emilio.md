# Ricezione del lavoro dei giorni 5 e 6 di Emilio

Controllato il commit `1399d79672d103ab2b6c15874ac46e574e7d8b15`.
Emilio ha completato la verifica indipendente di A RAW, la scheda dati,
gli esempi manuali delle metriche e la prima tabella/figura su Slano.
Ha inoltre congelato su Bistrina le fasce di dimensione e preparato
`scripts/evaluate_day6_domains.py` per A RAW e B Enhanced.
Il README contiene solo nuovi collegamenti ai documenti.

## Verifica nella copia di Daniel

Rigenerate le fasce dal pacchetto di sviluppo originale: coincidono con
`configs/p12_size_bands.json`. Ricalcolate le tabelle di A RAW con le
probabilità finali già disponibili, senza nuova inferenza o addestramento.
Le righe per telecamera, gruppo e dimensione coincidono con quelle di Emilio;
coincidono anche tutti i 50 hash delle probabilità e i restanti dati del rapporto.
Riprodotti gli esempi manuali di IoU, Dice, precision, recall e pixel ignorati.

L'hash grezzo dello script differisce perché il checkout locale usa CRLF e
il rapporto di Emilio registra LF: normalizzando solo i fine riga il codice
coincide. Gli hash grezzi restano distinti e sono conservati nell'
[evidenza JSON](giorno-06-allineamento-emilio.json), insieme a comandi,
versione Python, fasce, risultati e verifiche. I file intermedi sono in
`outputs/verifiche/giorno-06-allineamento-emilio/` e restano esclusi da Git.

Non occorre modificare manifest, maschere, inizializzazione, checkpoint o
ambiente di training. `matplotlib==3.11.2`, indicato nella nota di Emilio,
serve solo a rigenerare la sua figura; il valutatore per domini e dimensioni
è stato eseguito nella `.venv` di Daniel con le dipendenze già presenti.

## Passaggio al lavoro di Daniel

Il giorno 5 è chiuso anche nella copia di Emilio. Le attività di Emilio del
giorno 6 sono pronte e non richiedono un recupero da parte di Daniel.
Il prossimo incremento consiste nel validare White Balance con guadagni
limitati e CLAHE sulla luminanza, misurando clipping e preservazione della
geometria sui dati di sviluppo. Le fasce e il contratto delle predizioni
restano comuni ad A e B; B userà la propria soglia selezionata con la regola
già fissata. Non sono ancora verificate né spuntate le attività Enhanced.

Budget invariato a 3/6 e Lokrum non aperto. Nessuna nuova corsa o modifica
alla ricetta di training di A/B durante questo allineamento.
