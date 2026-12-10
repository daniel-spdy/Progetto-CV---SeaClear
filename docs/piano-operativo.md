# Piano operativo SeaClear P12

Piano per Emilio e Daniel, per 15 giornate lavorative a partire dal via del docente. Stima di **140 ore complessive di lavoro**, 65 pianificate e 5 di riserva a persona, nel perimetro di 120–160 ore proposto dal corso. I tempi delle macchine si stimano separatamente dopo la prima prova.

Riferimenti: [specifica SeaClear](../SeaClear.md), [traccia P12](../Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#p12-segmentare-rifiuti-marini-senza-confonderli-con-organismi-e-robot), [protocollo comune](../Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#protocollo-comune-e-consegna), [proposta iniziale](../Proposta%20Iniziale%20del%20Progetto.pdf).

## Quando il progetto è completo

| Perimetro | Risultato da ottenere | Quando impegnarsi |
|---|---|---|
| **Consegna P12** | Confronto RAW/Enhanced su Lokrum, metriche richieste, analisi per telecamera e dimensione, galleria degli errori. Notebook, pesi, maschere, metriche, relazione e demo pronti per la riproduzione. | Da subito. Se il profilo a 512 px è troppo oneroso, il recupero CPU mantiene lo stesso confronto su un campione ridotto. |
| **Estensione SeaClear** | Modello condiviso a due viste, confronto della fusione con la media 50/50 e studio del valore aggiunto del disaccordo per individuare errori. | Decidere al giorno 8, con A/B verificati su Slano e tempo per completare sia la corsa C sia i confronti entro il giorno 10. |
| **Extra** | Stress test sintetici o interfaccia dimostrativa, ciascuno indipendente dall'altro. | Solo con margine. Congelare gli stress test prima di aprire Lokrum. L'interfaccia si può aggiungere dopo il congelamento usando gli output già prodotti. |

## Divisione del lavoro

| Persona | Responsabilità principale | Contributo alla consegna |
|---|---|---|
| **Emilio** | Dati e valutazione. Inventario, tassonomia, gruppi, manifest, maschere, metriche, analisi per telecamera e dimensione, galleria degli errori. Se si attiva Q3, valuta l'affidabilità usando le predizioni esportate. | Scheda dati, sezione dati e valutazione della relazione, tabelle e figure. Ripete l'inferenza partendo dal notebook e dai pesi preparati da Daniel. |
| **Daniel** | Metodo ed esperimenti. Baseline RAW, correzione White Balance + CLAHE, variante Enhanced, ambiente CPU/Colab, checkpoint e inferenza. Se si attiva Q2, sviluppa il modello condiviso e la fusione. | Notebook Colab, configurazioni, pesi o link, sezione metodo e costo, supporto alla demo. Ripete su un piccolo campione la generazione delle maschere e il calcolo delle metriche preparati da Emilio. |
| **Entrambi** | Decidono profilo di calcolo e budget, definiscono le regole sui pixel validi, congelano il protocollo, rivedono i risultati e discutono l'intero esperimento. | README di avvio, relazione comune, demo e una nota individuale a testa. |

Emilio può costruire inventario, maschere e metriche su CPU usando anche probabilità sintetiche con risultati noti. Daniel può preparare lettura dei batch, loss, inferenza, salvataggio e ripresa usando immagini e maschere sintetiche con il medesimo formato. Le prove sintetiche verificano il codice. Il primo risultato P12 richiede immagini reali annotate. Le dipendenze si concentrano nelle consegne qui sotto.

| Quando | Da chi a chi | Consegna e verifica di chi la riceve |
|---|---|---|
| Giorno 1 | Entrambi | Concordare chiave `sample_id`, formati, geometria e convenzione dei pixel validi come da [contratti tecnici](struttura-e-riproducibilita.md#contratti-tra-dati-modello-e-valutazione). Le decisioni sulle annotazioni ancora aperte restano segnalate. |
| Giorno 2 | Emilio → Daniel | Manifest pilota con pochi campioni di Bistrina e Slano, visualizzazione annotata e maschere verificate. Daniel legge un batch reale e verifica l'allineamento dopo il ridimensionamento. |
| Giorno 2 | Daniel → Emilio | Prima maschera predetta e mappa di probabilità sui campioni pilota di validation, con ID, geometria e soglia usata. Emilio ricalcola una metrica preliminare e prepara il pannello per il checkpoint. |
| Giorno 3 | Emilio → Daniel | Manifest definitivo del profilo scelto, con impronta SHA-256 e conteggi effettivi. Daniel controlla percorsi e leggibilità dello sviluppo. Lokrum resta fuori dal pacchetto di sviluppo. |
| Giorni 5 e 8 | Daniel → Emilio | Predizioni di Slano, configurazioni e checkpoint, prima per A e poi per B. Emilio le valuta con lo stesso codice e verifica che gli ID coincidano. |
| Giorni 10 e 11 | Entrambi | Congelare i metodi e fare una prova di ripartenza su Slano. Solo dopo aprire l'accesso a Lokrum per la valutazione finale. |
| Giorni 13 e 14 | Entrambi | Incrociare risultati, figure e artefatti. Chi ripete un calcolo usa i comandi e i file che saranno consegnati. |

Per un passaggio di mano condividete il commit Git, il percorso degli artefatti e il comando o la cella per verificarli. Scambiate una breve nota con risultato atteso e problemi aperti. Se cambia un formato dopo il giorno 1, aggiornate insieme il contratto e provate lo scambio su un campione prima di rigenerare tutto.

## Ordine di lavoro per giornata

| Giorno | Emilio | Daniel | Evidenza da conservare |
|---|---|---|---|
| **1** | 1. Contare i file per sito e telecamera. 2. Collegare nome immagine, ID COCO e percorso. 3. Consultare documentazione e codice degli autori per tassonomia e gruppi. 4. Iniziare il controllo di circa 20 esempi di sviluppo. | 1. Preparare l'ambiente locale. 2. Provare lettura, passaggio nel modello e loss su un batch sintetico. 3. Aprire Colab e registrare il dispositivo effettivamente assegnato. | Contratto iniziale, inventario, prima nota su disponibilità dei dati e risorse. |
| **2** | 1. Consegnare presto il manifest pilota con pochi campioni verificati. 2. Completare il controllo dei 20 esempi mentre Daniel esegue il pilota. 3. Preparare l'overlay e calcolare una prima metrica sull'output di Daniel. | 1. Leggere il manifest pilota. 2. Eseguire pochi aggiornamenti su Bistrina. 3. Restituire in giornata predizioni su pochi campioni di Slano. 4. Misurare tempi e memoria su CPU e, se disponibile, GPU Colab. | Pannello con frame annotato, maschera di riferimento e prima predizione, valore preliminare, manifest pilota e scelta preliminare sul recupero. |
| **3** | 1. Verificare disponibilità e gruppi. 2. Documentare casi ambigui e regole di rasterizzazione. 3. Congelare campione e split. Se Q2 è praticabile, assegnare i gruppi interni per il fitting prima delle corse ufficiali. | 1. Provare salvataggio e ripresa. 2. Misurare il profilo più promettente. 3. Fissare U-Net, pesi iniziali, loss e budget. 4. Preparare la configurazione condivisa per A e B. | Manifest con hash, mapping verificato, profilo scelto e configurazione. Il campione pilota resta identificabile separatamente. |
| **4** | 1. Generare le maschere di sviluppo. 2. Controllare dimensioni, valori ammessi e allineamento. 3. Verificare duplicati e quasi duplicati. 4. Completare il controllo P12 di 40 overlay di sviluppo complessivi, con cavi e organismi. | 1. Verificare normalizzazione, resize e padding. 2. Avviare A RAW. 3. Salvare log e checkpoint a ogni epoca completata. | Maschere controllate, registro dei 40 overlay e prima corsa A tracciata. |
| **5** | 1. Preparare la scheda dati di una pagina. 2. Validare le metriche con esempi calcolati a mano. 3. Produrre prima tabella e figura su Slano. | 1. Completare A. 2. Scegliere il checkpoint secondo la regola di validation. 3. Esportare predizioni e tempi. 4. Ripetere l'inferenza dal checkpoint. | Baseline A riproducibile, scheda dati, prima figura e tabella. |
| **6** | 1. Definire fasce di dimensione e denominatori per `bio` e `robot`. 2. Impostare le tabelle per telecamera e per gruppo. | 1. Validare White Balance e CLAHE sui dati di sviluppo. 2. Ispezionare clipping e geometria. 3. Fissare parametri e avviare B Enhanced. | Ricetta di correzione documentata e codice di valutazione pronto per B. |
| **7** | 1. Incrociare gli ID delle predizioni A e B disponibili. 2. Controllare che maschere e pixel validi coincidano. 3. Preparare analisi dei falsi positivi e galleria di sviluppo. | 1. Proseguire B. 2. Esportare le predizioni di Slano. 3. Verificare confronto a parità di budget. 4. Se B procede nei tempi, provare su un batch l'alternanza delle viste e lo scambio delle due probabilità per C. | Controllo di comparabilità, prime differenze su validation ed eventuale prova tecnica di C. |
| **8** | 1. Chiudere il confronto A/B su Slano con Daniel. 2. Verificare disponibilità dei gruppi interni, tempo e corse rimaste. | 1. Chiudere B e salvare il checkpoint. 2. Decidere con Emilio se avviare C usando la stessa architettura. 3. Chiudere la scelta architetturale. | Tabella A/B. Decisione scritta su C e sulle estensioni. Da questo punto vale lo stop a nuove architetture. |
| **9** | Se C è attivo, preparare media 50/50, confronto delle viste e valutazione dell'incertezza su Slano con dati sintetici o predizioni disponibili. Altrimenti approfondire falsi positivi e differenze A/B. | Se C è attivo, completare il training a viste alternate ed esportare entrambe le probabilità. Altrimenti consolidare riproduzione A/B e tempi. | Predizioni allineate delle due viste oppure A/B consolidato. |
| **10** | 1. Chiudere i confronti su Slano. 2. Verificare metriche, soglie operative e fasce di dimensione. 3. Scrivere il verbale di congelamento con Daniel. | 1. Se attivo, chiudere il gate locale e il confronto con media e singole viste. 2. Bloccare checkpoint, configurazioni e soglie. 3. Preparare il percorso di inferenza pulito. | Verbale di congelamento, elenco dei metodi finali e config con hash. |
| **11** | 1. Ripetere la valutazione su Slano da una copia pulita. 2. Dopo il controllo incrociato, generare le maschere di Lokrum con le regole già congelate. | 1. Ripetere l'inferenza su Slano dal notebook e dai pesi. 2. Dopo il controllo incrociato, produrre le predizioni finali di Lokrum con le configurazioni congelate. | Prova di ripartenza, maschere di test e accesso sperimentale a Lokrum registrato. |
| **12** | 1. Eseguire valutazione complessiva e disaggregata. 2. Selezionare successi e fallimenti rappresentativi. | 1. Verificare integrità e geometria dei risultati. 2. Misurare tempi sui metodi fissati. 3. Eseguire gli stress test solo se inclusi nel protocollo congelato. | Metriche finali, denominatori, latenza e figure di errore. |
| **13** | 1. Spiegare errori su organismi e robot, piccoli oggetti e differenze fra telecamere. 2. Scrivere i limiti delle annotazioni e del test geografico. | 1. Spiegare effetti della correzione e del costo. 2. Se attive, interpretare fusione e incertezza anche nei casi sfavorevoli. | Tabelle, galleria, conclusioni e limiti concordati. |
| **14** | 1. Scrivere dati, valutazione ed errori. 2. Provare il notebook di Daniel con le istruzioni da consegnare. | 1. Scrivere metodo ed esperimenti. 2. Ripetere un calcolo delle metriche di Emilio. 3. Verificare accesso ai pesi e salvataggio persistente. | Bozza di relazione, checklist di riproducibilità firmata da entrambi. |
| **15** | Chiudere relazione, figure e nota individuale. Provare la spiegazione di metodo, split e metrica. | Chiudere notebook, README e nota individuale. Provare con Emilio la demo completa. | Repository o ZIP verificato, relazione di 6–8 pagine, demo di circa tre minuti e nota di mezza pagina a persona. |

| Periodo | Ore Emilio | Ore Daniel |
|---|---:|---:|
| Giorni 1–2 | 10 | 10 |
| Giorni 3–5 | 15 | 15 |
| Giorni 6–10 | 21 | 23 |
| Giorni 11–13 | 11 | 9 |
| Giorni 14–15 | 8 | 8 |
| Riserva per imprevisti | 5 | 5 |
| **Totale stimato** | **70** | **70** |

Usate la riserva per recuperare ritardi su dati, addestramenti A/B e ripartenza da ambiente pulito. Scrivete le sezioni dati e metodo della relazione mentre preparate scheda dati e configurazioni, a partire dai giorni 5–8. Questo lascia i giorni 14–15 per chiudere risultati, riproduzione e demo.

## Decisioni se il tempo stringe

- **Al giorno 2** annotate tempi, qualità del collegamento fra dati e annotazioni e profilo provvisorio. **Entro il giorno 3** confermate la configurazione delle corse A/B secondo il [protocollo di calcolo](protocollo-sperimentale.md#cpu-locale-e-google-colab).
- **Al giorno 5** date precedenza a completare A e rendere B eseguibile. Se dati, maschere e baseline non sono ancora stabili, sospendete C e l'interfaccia. Usate l'unione semantica dei poligoni se la pipeline per istanze è troppo onerosa e documentate ogni limite all'analisi per dimensione.
- **Al giorno 8** attivate C soltanto con A e B valutabili, corse disponibili e margine esplicito per addestramento, doppia inferenza, fusione e validazione entro il giorno 10. Se i gruppi non permettono di apprendere il gate, potete provare un peso locale deterministico definito su sviluppo. Se C è pronto ma il gate è fuori budget, potete valutare Q3 sulla media delle due viste.
- **Al giorno 10** congelate ciò che funziona e ha un confronto interpretabile. Se A/B richiede ancora lavoro, dedicate i giorni 9–10 a chiuderlo. Se rimane un errore che invalida il confronto, usate il tempo di riserva per risolverlo su sviluppo prima di aprire Lokrum. La demo richiesta dal corso si può fare con notebook e figure.

Per le regole di valutazione, consultate il [protocollo sperimentale](protocollo-sperimentale.md). Per percorsi, scambi e consegna, consultate la [struttura tecnica e riproducibilità](struttura-e-riproducibilita.md).
