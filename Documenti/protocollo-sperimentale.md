# Protocollo sperimentale SeaClear P12

Queste sono regole operative proposte. Lo stato delle decisioni, i valori misurati e le eccezioni andranno registrati durante il lavoro. Per responsabilità e scadenze, vedere il [piano operativo](piano-operativo.md).

## Campione, split e maschere

| Split | Sito | Piano a 512 px, massimo | Recupero CPU a 256 px |
|---|---|---:|---:|
| Train | Bistrina | 2.000 | 200 |
| Validation | Slano | 200 | 50 |
| Test | Lokrum | 500 | 100 |
| **Totale** | | **2.700** | **350** |

Bistrina alimenta il training, Slano la selezione di checkpoint, soglie e configurazioni, e Lokrum la sola valutazione finale. Marseille e Jakljan restano fuori dal percorso minimo. I numeri della tabella sono il perimetro di lavoro. **Registrate i conteggi effettivi**. Nell'ispezione preliminare le cartelle estratte esponevano 597 JPEG per Bistrina, 121 per Slano e 474 per Lokrum, mentre il JSON riportava 8.610 record complessivi ed era presente il RAR originale. Verificate lo stato attuale del disco e la corrispondenza dei file prima di fissare il campione. Se occorre recuperare file dal RAR, verificate prima spazio disponibile e contenuto dell'archivio. I tetti da indicare nella proposta sommano a 2.700.

L'audit del 14 dicembre 2026 conferma quei conteggi estratti. L'elenco del RAR
contiene 8.610 JPEG con nomi coincidenti con i record COCO, inclusi 3.652 Bistrina,
239 Slano e 972 Lokrum. La copia estratta è parziale. Le immagini del test
rimangono escluse dall'ispezione visiva. Mapping e metadati dei domini sono stati
verificati nel codice ufficiale. Dettagli ed evidenze nel
[rapporto del giorno 1](evidenze/emilio/giorno-01-dati-e-contratto.md).

1. Identificate versione, fonte, licenza e geometria dichiarata. L'inventario iniziale ha rilevato cartelle sito/telecamera e file `dataset.json` in formato COCO. Il campo `file_name` conteneva il solo nome: verificate l'unicità dell'associazione con il percorso locale e registrate ambiguità, file mancanti o non leggibili.
2. Ricostruite scene, video o immersioni dai metadati disponibili e documentate la provenienza di `group_id`. Il sito separa sempre gli split. Se le acquisizioni interne non sono recuperabili, l'eventuale raggruppamento conservativo per sito va dichiarato come tale. In quel caso evitate di trattare telecamere o frame come acquisizioni indipendenti e rinunciate al fitting appreso per gruppi se Bistrina non offre una separazione credibile.
3. Tenete nello stesso split le varianti dello stesso frame e i quasi duplicati. Verificate identità con ID e hash SHA-256 e dedicate un controllo ulteriore a frame vicini o ricodificati. Se emerge un conflitto fra siti, escludete i campioni in conflitto con una regola documentata, preservando il ruolo geografico di ciascun sito. Prima del test usate Lokrum soltanto per integrità, provenienza, gruppi e controllo di contaminazioni. Eventuali controlli di similarità devono servire a questo scopo e restare separati dall'esplorazione visiva e delle etichette.
4. Campionate con un seed registrato e scrivete la lista degli ID una volta. Rappresentate telecamere e gruppi secondo disponibilità e regole fissate in anticipo. Nel test usate solo metadati amministrativi per selezionare il campione. A, B e gli eventuali metodi C condividono campioni e maschere. Ogni cambio di profilo richiede un manifest nuovo e un confronto A/B completo nello stesso profilo.
5. Verificate il mapping di tutte le categorie con la documentazione degli autori. Il campo `supercategory` della copia ispezionata ripeteva i nomi delle categorie. Esplicitate come trattare categorie ambigue e conservate il mapping per ID con la fonte. Rasterizzate i poligoni di `debris` nella geometria originale e uniteli. Conservate maschere `bio` e `robot` e, quando disponibili, le istanze per l'analisi della dimensione.
6. Documentate come separare fondo valido, regioni non annotate, eventuali regioni ignorate, padding e sovrapposizioni. Applicate la stessa maschera di validità a loss e metriche. Se il rilascio non permette di distinguere tutto il fondo osservato da aree senza annotazione, esplicitate la convenzione e il limite delle metriche. Tenete distinti i pixel negativi osservabili di `bio` e `robot` e risolvete o ignorate i conflitti con il target secondo la regola fissata.
7. Ispezionate circa 20 esempi di sviluppo entro il giorno 2 e portate il controllo a 40 entro la baseline. Scegliete il pannello del checkpoint fra i casi già verificati. Includete cavi, organismi e casi con maschera dei rifiuti vuota. Registrate ID, esito e correzioni di ciascun controllo.

Nel pilota del giorno 2 la policy adottata è
`annotated_only_exclude_cross_group_overlap_v1`. Include soltanto pixel annotati
non ambigui ed esclude il fondo senza etichetta e i conflitti debris/negativi.
Le metriche preliminari vanno riferite a quel supporto. La convenzione per il
profilo di recupero CPU conserva la stessa regola per A e B. Il campione
`p12-cpu-v1` ha 200 immagini di Bistrina, 50 di Slano e 100 di Lokrum e usa
manifest distinti con SHA-256. Nel campione Slano la policy copre l'8,69% dei
pixel originali, dei quali il 93,79% è rifiuto. Il supporto robot di Slano
è nullo. La conferma del profilo definitivo A/B resta alla verifica congiunta
del giorno 3. [Campione e regole](evidenze/emilio/giorno-03-campione-e-maschere.md).

## CPU locale e Google Colab

1. **CPU locale per sviluppo.** Usatela per inventario, maschere, metriche, prove di caricamento e passaggio nel modello. Eseguite anche qualche aggiornamento e una validation ridotta nel profilo a 256 px, così il recupero è provato anche quando Colab è disponibile.
2. **Prova Colab entro il giorno 2.** Se il runtime assegna una GPU, verificate che PyTorch la usi davvero. Registrate GPU e memoria, versioni, tempo di caricamento, secondi per batch e tempo di validation e salvataggio, dopo alcuni batch iniziali. Partite dall'ambiente del notebook comune e registrate le dipendenze aggiunte. La disponibilità degli acceleratori e la durata delle sessioni variano. [FAQ ufficiale di Google Colab](https://research.google.com/colaboratory/faq.html#resource-limits).
3. **Decisione entro il giorno 3.** Per ciascun profilo provato annotate dimensione del batch, tempo misurato per batch e per validation, numero previsto di epoche e tempo per checkpoint. Stimate il tempo complessivo per A e B, con margine per trasferimento o ripresa, e confrontatelo con le ore macchina effettivamente disponibili. Il profilo a 512 px è praticabile se permette di chiudere A entro il giorno 5 e B entro il giorno 8. Potete fissare un campione più piccolo dei massimi, uguale per entrambi i metodi. Se il profilo resta troppo oneroso, usate il recupero P12 a 256 px con encoder congelato e campione 200/50/100. Registrate i conteggi effettivi e la stima di tempo aggiornata.
4. **File persistenti.** Con Colab trasferite e leggete il pacchetto di sviluppo nella VM, con copia in un'area persistente accessibile a entrambi. Salvate fuori da `/content` configurazione, manifest o riferimento verificabile, metriche e checkpoint del miglior modello e dell'ultima epoca completata. Verificate almeno una ripresa con un nuovo processo o runtime. Caricate il pacchetto di test nella fase finale.
5. **Sessioni interrotte.** Riprendete la stessa corsa da checkpoint con stessa configurazione e seed, registrando eventuali differenze di runtime. Se il cambio di profilo rende A e B non confrontabili, calcolate il costo per completare entrambi nel profilo di recupero e fermate le estensioni. Conservate i risultati del profilo precedente separatamente. Se anche il recupero misurato supera le risorse disponibili, portate al docente tempi, conteggi e perimetro ridotto proposto prima della valutazione finale.

## Esperimenti e limite di calcolo

| Domanda | Confronto | Condizione per interpretarlo |
|---|---|---|
| **Q1, P12 obbligatoria** | **A RAW** contro **B Enhanced**. Stessa U-Net leggera con encoder preaddestrato, stessa Cross-Entropy + Dice. Primo candidato per B: White Balance con guadagni limitati seguito da CLAHE sulla luminanza. | Stessi dati sorgente, maschere, architettura, inizializzazione per seed, risoluzione, preprocessing geometrico, regole di ottimizzazione e budget. L'augmentation va resa equivalente. Applicare Enhanced anche in inferenza e congelare la correzione su sviluppo. |
| **Q2, fusione** | **C** è la stessa rete addestrata alternando RAW ed Enhanced a parità di aggiornamenti. Valutare C-RAW, C-Enhanced, media 50/50 e fusione locale. Confrontare anche C-RAW con A e C-Enhanced con B per distinguere l'effetto del training misto. | Il gate combina le due probabilità della stessa rete. Se appreso, usare predizioni su gruppi di Bistrina riservati al fitting, comuni al disegno A/B/C ed esclusi dal training dei segmentatori. Selezionare le configurazioni su Slano. |
| **Q3, affidabilità** | Ordinare gli errori con sola entropia/confidenza, solo disaccordo, indicatore combinato e riferimento casuale. | Usare la stessa maschera predetta, gli stessi pixel e la stessa definizione di errore per tutti gli ordinamenti. Potete usare la media di C come predizione di riferimento se la fusione adattiva non è pronta. Registrare copertura dei pixel di rifiuto e comportamento sui negativi osservabili. |
| **Q4, robustezza facoltativa** | Poche degradazioni e severità: luce, dominante, sfocatura o velo sintetico. | Fissare prima del test perturbazione, seed e severità. Partire dallo stesso RAW degradato per tutti i metodi, rigenerare Enhanced e mantenere maschere e abbinamento con l'originale. |

Il corso prevede **al massimo sei addestramenti della rete**, comprese varianti e ripetizioni, e nessuna nuova architettura dopo il giorno 8. Riservate prima le corse A e B. Registrate tutte le prove. Ai fini della pianificazione, conteggiate prudentemente anche un pilota addestrato su dati reali e gli eventuali riavvii da zero dopo aggiornamenti reali. Una ripresa dalla stessa corsa salva lo stesso identificativo e i soli controlli sintetici restano nel log tecnico. Esempio a budget pieno: pilota (1), A e B (2), C (1) e secondo seed per la coppia A/B (2). In caso di recupero o corse fallite consumate prima le riserve e riducete le estensioni. Per una stima del miglioramento su più seed, confrontate gli stessi seed nelle due condizioni. Un eventuale fitting leggero sulle predizioni va tracciato con gruppi, configurazione e costo.

Applicate a tutti i metodi la stessa regola di selezione del checkpoint e della soglia su Slano, per esempio massimizzando IoU su una griglia di soglie comune. Registrate le soglie risultanti. Per le varianti di fusione usate le stesse mappe di probabilità di C e la stessa procedura di selezione.

## Metriche, congelamento e test

- **Metrica primaria.** IoU della classe `debris` su Lokrum, proposta come valore aggregato da TP, FP e FN sui pixel validi di tutte le immagini. Riportate anche Dice, precision e recall dei rifiuti, numerosità e scarto A/B. Esplicitate pixel ignorati, maschere vuote e denominatori nulli. Usate una convenzione per i valori non definiti e mostrate i denominatori.
- **Negativi difficili.** Per `bio` e `robot`, calcolate pixel negativi validi di quel gruppo predetti come `debris` divisi per i pixel validi del gruppo. Riportate denominatori e frequenze. Mostrate nella galleria falsi positivi e falsi negativi. Se un errore richiesto non compare, includete negativi difficili classificati correttamente e dichiaratelo.
- **Telecamere e dimensione.** Per ciascuna telecamera riportate le metriche e il supporto. Per la dimensione definite fasce sull'area relativa di istanze rasterizzate in sviluppo, prima del resize e del test. Una misura per fascia può essere la frazione di pixel rifiuto recuperati per istanza, con numero di istanze e mediana o media. Se il supporto lo consente, aggiungete IoU e Dice sulle immagini con una sola fascia presente e dichiarate il sottoinsieme coperto. Riportate la variabilità per scena o sequenza quando i gruppi sono documentati. Per eventuali intervalli usate gruppi indipendenti come unità di ricampionamento.
- **Affidabilità.** Esportate curve risk–coverage e, se sostenibile, AUROC per rilevazione degli errori. La soglia di revisione è scelta su Slano. La maschera binaria completa resta disponibile e viene valutata con le metriche P12. La mappa d'incertezza indica quali regioni varrebbe la pena rivedere. Un disaccordo basso può accompagnare due predizioni sbagliate.
- **Congelamento.** Prima di aprire Lokrum annotate commit, hash del manifest, configurazioni, checkpoint, regole di selezione, soglie, metriche, fasce, gestione dei pixel validi e perturbazioni eventualmente incluse. Fate un passaggio pulito su Slano. Eseguite una sola campagna finale di inferenza e valutazione su Lokrum con tutte le scelte già fissate. Se una parte si interrompe, completate la stessa campagna con la configurazione congelata e documentate l'accaduto. Riutilizzate i file di predizione per riprodurre le tabelle e le figure.

Le conclusioni riguarderanno il campione di Lokrum e il protocollo adottato. Un risultato negativo è interpretabile se il confronto resta controllato e la relazione spiega successi, errori e limiti. L'area in pixel misura l'estensione visibile nell'immagine.
