# Piano operativo SeaClear P12

Piano per Emilio e Daniel, per 15 giornate lavorative a partire dal via del docente. Stima di **140 ore complessive di lavoro**, 65 pianificate e 5 di riserva a persona, nel perimetro di 120–160 ore proposto dal corso. I tempi delle macchine si stimano separatamente dopo la prima prova.

Riferimenti: [specifica SeaClear](SeaClear.md), [traccia P12](Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#p12-segmentare-rifiuti-marini-senza-confonderli-con-organismi-e-robot), [protocollo comune](Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#protocollo-comune-e-consegna), [proposta iniziale](Proposta%20Iniziale%20del%20Progetto.pdf).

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
| Giorno 4 | Emilio → Daniel | Pacchetto di sviluppo con 250 JPEG, maschere, COCO filtrato e ricevuta. Preflight sulla copia estratta, registro dei 40 overlay e verifica delle contaminazioni. |
| Giorni 5 e 8 | Daniel → Emilio | Predizioni di Slano, configurazioni e checkpoint, prima per A e poi per B. Emilio le valuta con lo stesso codice e verifica che gli ID coincidano. |
| Giorni 10 e 11 | Entrambi | Congelare i metodi e fare una prova di ripartenza su Slano. Solo dopo aprire l'accesso a Lokrum per la valutazione finale. |
| Giorni 13 e 14 | Entrambi | Incrociare risultati, figure e artefatti. Chi ripete un calcolo usa i comandi e i file che saranno consegnati. |

Per un passaggio di mano condividete il commit Git, il percorso degli artefatti e il comando o la cella per verificarli. Scambiate una breve nota con risultato atteso e problemi aperti. Se cambia un formato dopo il giorno 1, aggiornate insieme il contratto e provate lo scambio su un campione prima di rigenerare tutto.

## Ordine di lavoro per giornata

Spuntate una voce con `- [x]` quando il compito è completato e la sua evidenza è salvata. Tutte le voci partono da `- [ ]`. Per un'attività condizionata che decidete di saltare, annotate «non attivata» e il motivo accanto alla voce, lasciandola non spuntata. Alla fine di ogni giornata aggiungete i percorsi o i commit utili nelle evidenze.

### Giorno 1

**Emilio**

- [x] Contare i file per sito e telecamera.
- [x] Collegare nome immagine, ID COCO e percorso.
- [x] Consultare documentazione e codice degli autori per tassonomia e gruppi.
- [x] Iniziare il controllo di circa 20 esempi di sviluppo. Avviato con nove esempi ispezionati con Codex; completamento dei 20 previsto al giorno 2.

**Daniel**

- [x] Preparare l'ambiente locale.
- [x] Provare lettura, passaggio nel modello e loss su un batch sintetico.
- [x] Aprire Colab e registrare il dispositivo effettivamente assegnato.

**Verifica congiunta della giornata**

- [x] Contratto iniziale, inventario, prima nota su disponibilità dei dati e risorse. Verifica tecnica sulle evidenze condivise di Daniel e sulla copia di Emilio; convenzioni semantiche del pilota e accesso Drive ancora aperti.

Evidenze salvate o note: Daniel, 2026-12-14 — ambiente locale e prova sintetica
documentati nel [registro delle prove e dei risultati](evidenze/registro-esperimenti.md),
con commit, configurazioni, risultati, limiti e istruzioni di verifica.
Rapporti: [ambiente](evidenze/daniel/giorno-01-ambiente-venv.json) e
[batch sintetico](evidenze/daniel/giorno-01-batch-sintetico.json).
Notebook Colab preparato e verificato anche nel percorso locale; evidenza:
[verifica locale del notebook](evidenze/daniel/giorno-01-notebook-colab-locale.json).
Istruzioni in [guida di avvio](evidenze/guida-avvio.md#google-colab-ambiente-e-prova-sintetica).
Esecuzione reale Colab del 2026-12-14 documentata dagli output forniti da Daniel:
[Tesla T4, seconda prova senza note ambiente](evidenze/daniel/giorno-01-colab-daniel-t4.json).
Nota ambiente `jedi` risolta nel nuovo controllo; prima prova conservata nello
storico del registro. ZIP originale acquisito in `outputs/colab/`, verificato per
SHA-256 e hash interni; rapporti originali importati nell'evidenza della seconda
prova. Revisione congiunta del contratto e accesso di Emilio da verificare.
Dipendenze integrative dichiarate in `requirements-colab.txt`; notebook aggiornato
con cella C03b e registrazione delle versioni. Verifica locale della modifica:
[dipendenze Colab](evidenze/daniel/giorno-01-dipendenze-colab-locale.json).
Riordino delle evidenze per responsabile verificato: collegamenti aggiornati e
prova locale del notebook superata con i nuovi percorsi. Guida e registro comuni
sono nella radice di `evidenze/`; contenuti dei rapporti storici conservati.
Commenti e docstring del codice del progetto tradotti in italiano, con spiegazioni
dei passaggi principali; sintassi e struttura operativa Python verificate come
invariate rispetto al riordino. Convenzione salvata nel documento di struttura.

Emilio, 2026-12-14 — inventario, tassonomia, nove ispezioni preliminari e contratto
iniziale documentati nel [rapporto del giorno 1](evidenze/emilio/giorno-01-dati-e-contratto.md).
Verificati 1.601 JPEG estratti e la presenza di 8.610 nomi JPEG nel RAR, elencato
senza estrazione. Tutti i file locali sono associati univocamente al COCO e ai
domini ufficiali. Controlli di struttura e geometria su 718 immagini di sviluppo.
La verifica tecnica confronta i formati con il codice e i rapporti di Daniel.
L'accesso di Emilio alla cartella Drive resta da attestare. Zero corse consumate.

### Giorno 2

**Emilio**

- [x] Preparare e rendere disponibile il pacchetto pilota con manifest e maschere verificate. ZIP originale condiviso tramite Git nel commit `23a6e40`.
- [x] Confermare la ricezione del pacchetto da parte di Daniel. SHA-256, CRC e 125 hash interni verificati sullo ZIP originale.
- [x] Completare il controllo dei 20 esempi. Ispezione assistita documentata con tavole e note per immagine.
- [x] Preparare gli overlay di annotazioni e validità e verificare il programma di valutazione.
- [x] Preparare il pannello con la predizione e calcolare una prima metrica sull'output reale di Daniel. Ricalcolo su otto immagini Slano con soglia 0,5 e pannello di checkpoint salvato.

**Daniel**

- [x] Leggere il manifest pilota e verificare batch reale, geometria e loss.
- [x] Eseguire pochi aggiornamenti su Bistrina. Nuova corsa `daniel-day2-pilot-002`, sei aggiornamenti CPU.
- [x] Preparare le predizioni di tutti gli otto campioni Slano, checkpoint e pacchetto verificato per Emilio.
- [x] Confermare trasferimento e ricezione del pacchetto delle predizioni da parte di Emilio. Consegne CPU e T4 ricevute tramite il commit `a0ff708`, con CRC e hash verificati.
- [x] Misurare tempi e memoria del pilota su CPU.
- [x] Misurare il profilo del pilota su GPU Colab. Tesla T4, batch 2 a 256 px, forward/loss/backward senza Adam.step; archivio originale e 51 hash verificati. Non costituisce un training GPU completo.

**Verifica congiunta della giornata**

- [x] Pannello con frame annotato, maschera di riferimento e prima predizione, valore preliminare, manifest pilota e scelta preliminare sul recupero. Verifica tecnica chiusa il 16 dicembre 2026.

Il [rapporto del pilota](evidenze/emilio/giorno-02-pilota-e-maschere.md) documenta
i 12 campioni di Bistrina e gli 8 di Slano, le maschere COCO e le 20 ispezioni.
Daniel ha eseguito sei aggiornamenti CPU e ha misurato un profilo T4 a 256 px
senza passi Adam. Nella copia di Emilio sono stati verificati i tre archivi
e rieseguito il valutatore sulle predizioni CPU e T4. Entrambi danno
IoU, Dice e recall pari a 0 sugli otto campioni Slano, con maschere vuote.
[Pilota di Daniel](evidenze/daniel/giorno-02-pilota-originale.json) ·
[Profilo T4](evidenze/daniel/giorno-02-colab-t4.json).

Il recupero **CPU a 256 px con encoder congelato e campione 200/50/100** è
l'opzione preliminare. Al giorno 3 restano la conferma del profilo definitivo
A/B e la prova di ripresa del training. Budget usato 2 corse su 6.
[Chiusura del giorno 2](evidenze/emilio/giorno-02-chiusura.md) ·
[Pannello del checkpoint](evidenze/emilio/giorno-02-pannello-checkpoint.jpg).

### Giorno 3

**Emilio**

- [x] Verificare disponibilità e gruppi. Le cartelle estratte bastano per 200/50/100. Il sito resta il gruppo conservativo e i prefissi video sono documentati come indizi.
- [x] Documentare casi ambigui e regole di rasterizzazione. Verificata in memoria la regola dei pixel annotati non ambigui sulle 250 immagini di sviluppo.
- [x] Congelare campione e split per il recupero CPU. Manifest distinti per sviluppo e Lokrum, con SHA-256. Nessun gruppo interno riservato al gate appreso perché mancano acquisizioni indipendenti verificate.

**Daniel**

- [x] Provare salvataggio e ripresa. Su CPU a fine epoca, confronto esatto tra esecuzione continua e ripresa in un processo nuovo su dati sintetici.
- [x] Misurare il profilo più promettente. Candidato preaddestrato CPU 256 px e batch 2: Adam su fixture, caricamento e inferenza sul pilota; stima orientativa con limiti espliciti.
- [x] Fissare U-Net, pesi iniziali, loss e budget. Scelte fissate da Daniel: CPU 256 px, encoder ImageNet congelato, CE + Dice, 20 epoche e massimo 2.000 aggiornamenti per metodo; inizializzazione A/B identica verificata.
- [x] Preparare la configurazione condivisa per A e B. `configs/baseline_ab_cpu.json`, scelte tecniche fissate; ricetta Enhanced da congelare al giorno 6.

**Verifica congiunta della giornata**

- [x] Manifest con hash, mapping verificato, profilo scelto e configurazione. Daniel ha completato il controllo tecnico incrociato delle evidenze di entrambi con 15 controlli superati.

Ricezione nella copia di Emilio verificata al giorno 4 con checksum, CRC
e coincidenza dell'inizializzazione A/B. [Evidenza della ricezione](evidenze/emilio/giorno-04-sviluppo-e-consegna.md#ricezione-del-lavoro-di-daniel).

La parte dati di Emilio è pronta nel [rapporto del giorno 3](evidenze/emilio/giorno-03-campione-e-maschere.md).
Il campione di recupero `p12-cpu-v1` riporta 200 Bistrina, 50 Slano e 100 Lokrum.
I 20 ID del pilota sono separati dal nuovo campione e i manifest sono riproducibili
con gli stessi hash. Misure, configurazione e controllo incrociato di Daniel
sono completati nel [verbale tecnico](evidenze/daniel/giorno-03-verifica-tecnica.md).
Il controllo dei quasi duplicati e le maschere su disco
restano al giorno 4.

Ricezione nella copia di Daniel verificata il 16 dicembre 2026:
[controllo dei manifest](evidenze/daniel/giorno-03-ricezione-manifest.json).
Rigenerati entrambi i CSV con identità byte per byte e verificata la lettura
RGB dei 250 JPEG di sviluppo, senza decodificare Lokrum. Le cinque maschere
per ciascun frame sono destinazioni future e non sono ancora presenti.
I manifest versionati hanno radice nel repository; il lettore del pilota usa
invece la radice del pacchetto. Attendere il pacchetto di sviluppo con percorsi
adattati prima del batch definitivo. Questo controllo di ricezione è distinto
dalle verifiche di ripresa e profilo completate da Daniel e riportate sotto.

Proseguimento di Daniel: [metodo e consegna del giorno 3](evidenze/daniel/giorno-03-metodo-e-consegna.md),
[ripresa sintetica](evidenze/daniel/giorno-03-ripresa-sintetica.json) e
[profilo del candidato CPU](evidenze/daniel/giorno-03-profilo-candidato-cpu.json).
Scaricati e verificati i pesi ufficiali ImageNet, salvata l'inizializzazione
comune A/B. Nessun aggiornamento su immagini reali. Il profilo di recupero e
il tetto di 20 epoche sono fissati da Daniel; i tempi effettivi saranno verificati
sul pacchetto completo. Maschere e quasi duplicati restano al giorno 4.
La chiusura è tecnica: nuova ricezione e osservazioni di Emilio non sono presunte.

### Giorno 4

**Emilio**

- [x] Generare le 1.250 maschere dei 250 frame di sviluppo e il pacchetto con COCO filtrato.
- [x] Controllare dimensioni, valori 0/1, allineamento e supporto dopo resize. Il preflight di Daniel è passato nella copia di Emilio sul pacchetto estratto.
- [x] Verificare duplicati e quasi duplicati. Nessun candidato fra split è stato corroborato nei controlli automatici applicati ai 350 ID congelati.
- [x] Completare il controllo P12 di 40 overlay di sviluppo complessivi, con cavi e organismi. 20 del pilota e 20 nuovi dal campione congelato.

**Daniel**

- [x] Verificare normalizzazione, resize e padding. Casi sintetici con valori attesi analitici e preflight reale del pacchetto originale superato nella copia di Daniel; primo batch nel modello con logits e loss validi, senza aggiornamenti.
- [x] Predisporre il percorso A RAW e verificarlo su fixture: preflight, validation originale, checkpoint migliore/ultimo, log, ripresa e inferenza in processi nuovi.
- [x] Avviare A RAW. Corsa `A-raw-p12-cpu-v1-seed42`, prima epoca reale completata su 200 Bistrina e validation su 50 Slano; configurazione a 20 epoche invariata.
- [x] Salvare log e checkpoint a ogni epoca completata di A reale. Prima epoca salvata con ultimo/migliore, Adam, stati casuali e cronologia; verificata inferenza dai pesi in un processo nuovo.

**Verifica congiunta della giornata**

- [x] Maschere controllate, registro dei 40 overlay e prima corsa A tracciata. Evidenze dati di Emilio e prima epoca di Daniel verificate; consegna delle nuove predizioni pronta, ricezione di Emilio da attestare.

Preparazione di Daniel del 16 dicembre 2026:
[nota e consegna](evidenze/daniel/giorno-04-preparazione-raw.md),
[percorso sintetico](evidenze/daniel/giorno-04-percorso-raw-sintetico.json),
[regressione della ripresa](evidenze/daniel/giorno-04-regressione-ripresa.json).
La parte di Emilio è completa. [Consegna e istruzioni per Daniel](evidenze/emilio/giorno-04-sviluppo-e-consegna.md)
· [Registro dei 40 overlay](evidenze/emilio/giorno-04-registro-overlay.csv).
Il pacchetto pronto per il passaggio è in `outputs/giorno-04-sviluppo/`.
Ricezione nella copia di Daniel verificata sullo ZIP originale del commit
`d67f27a`: [evidenza](evidenze/daniel/giorno-04-ricezione-originale.json).
SHA-256 e CRC corrispondenti, 1.504 hash verificati; estratto in
`outputs/sviluppo-ricevuto/`. Preflight reale PASSED su 200/50 immagini,
inizializzazione comune confermata e batch nel modello verificato prima
dell'avvio. A RAW ha poi completato la prima epoca: [risultati e consegna](evidenze/daniel/giorno-04-A-prima-epoca.md)
e [verifica completa](evidenze/daniel/giorno-04-A-prima-epoca.json).
100 aggiornamenti, checkpoint e 50 predizioni verificati. IoU preliminare
0,937910 a soglia 0,5, quasi coincidente con il riferimento tutto rifiuto;
falsi positivi bio circa 99,668%. Nessun tuning anticipato. Giorno 4 tecnico
completato; continuazione di A alle epoche 2–20 prevista al giorno 5.

### Giorno 5

**Emilio**

- [x] Preparare la [scheda dati di una pagina](scheda-dati.md).
- [x] Validare le metriche con [esempi calcolati a mano](evidenze/emilio/giorno-05-verifica-RAW.md#metriche-controllate-a-mano) e conteggi indipendenti sulle 50 immagini.
- [x] Produrre [prima tabella](evidenze/emilio/giorno-05-tabella-slano.csv) e [figura su Slano](evidenze/emilio/giorno-05-figura-slano.png).

**Daniel**

- [x] Completare A.
- [x] Scegliere il checkpoint secondo la regola di validation.
- [x] Esportare predizioni e tempi.
- [x] Ripetere l'inferenza dal checkpoint.

**Verifica congiunta della giornata**

- [x] Baseline A riprodotta nella copia di Emilio con 50 NPY e 50 PNG identici. Scheda dati, figura e tabella disponibili.

Evidenze salvate o note:

- Daniel: [A RAW finale](evidenze/daniel/giorno-05-A-finale.md),
  [verifiche complete](evidenze/daniel/giorno-05-A-finale.json) e
  [ricevuta dello ZIP](evidenze/daniel/giorno-05-A-consegna.json).
  Completate 20 epoche e 2.000 aggiornamenti della stessa corsa; budget
  cumulativo 3/6. Migliore epoca 6, soglia finale 0,45 dalla griglia fissata.
  Nuova inferenza: 50 NPY e 50 PNG identici, conteggi indipendenti verificati.
  IoU Slano 0,938981, appena +0,112026 punti percentuali sul riferimento
  tutto rifiuto; falsi positivi bio circa 91,456%, supporto robot nullo.
  Tempi e curve conservati nella consegna finale. Nessuna apertura di Lokrum.
- Emilio: [ricezione, ricalcolo e nuova inferenza](evidenze/emilio/giorno-05-verifica-RAW.md)
  con [rapporto macchina](evidenze/emilio/giorno-05-verifica-RAW.json).
  I 186 hash della consegna e i conteggi di tutte le immagini coincidono.
  La verifica congiunta del giorno 5 è completa. Budget cumulativo 3/6.

### Giorno 6

**Emilio**

- [x] Definire le [fasce di dimensione](../configs/p12_size_bands.json) sui poligoni di Bistrina e i denominatori per `bio` e `robot`.
- [x] Impostare e verificare le tabelle su A RAW a Slano [per telecamera e gruppo](evidenze/emilio/giorno-06-slano-A-domini.csv) e [per dimensione](evidenze/emilio/giorno-06-slano-A-dimensioni.csv).

**Daniel**

- [x] Validare White Balance e CLAHE sui dati di sviluppo.
- [x] Ispezionare clipping e geometria.
- [x] Fissare parametri e avviare B Enhanced.

**Verifica congiunta della giornata**

- [x] Ricetta di correzione documentata, audit ripetuto e codice di valutazione verificato sulle predizioni reali di B.

La [verifica congiunta](evidenze/emilio/giorno-06-verifica-congiunta.md) conferma
250 frame con target, validità, geometria e padding identici, due casi di clipping
rivisti e tabelle B riprodotte nella copia di Emilio. [Regole e ricalcolo](evidenze/emilio/giorno-06-fasce-e-domini.md).

Daniel ha [verificato nella propria copia](evidenze/daniel/giorno-06-allineamento-emilio.md)
le fasce e le tabelle di Emilio usando le predizioni finali di A: risultati
coincidenti, nessuna nuova corsa.

La [ricetta Enhanced](evidenze/daniel/giorno-06-enhancement.md) è ora congelata
con [verifiche automatiche e revisione visiva](evidenze/daniel/giorno-06-enhancement.json)
su 250 frame e 17 esempi visivi. Target, validità, geometria e padding identici
a RAW. Conservati due casi critici di saturazione e i limiti della correzione.
Batch nel modello verificato senza aggiornamenti. [Consegna per Emilio](evidenze/daniel/giorno-06-enhancement-consegna.json)
pronta. [Collegamento e prima epoca di B verificati](evidenze/daniel/giorno-06-B-prima-epoca.md):
100 aggiornamenti reali, 200 ID distinti e checkpoint riletti; collaudo sintetico
di ripresa esatta superato. Budget ora 4/6. La stessa corsa è stata poi completata
alle epoche 2–20 nel giorno 7. Ricezione e revisione incrociata verificate da Emilio.

### Giorno 7

**Emilio**

- [x] Incrociare i 50 ID Slano delle predizioni A e B con il manifest congelato.
- [x] Controllare maschere, pixel validi e geometria. La nuova inferenza di B riproduce 50 NPY e 50 PNG byte per byte.
- [x] Preparare [analisi dei falsi positivi](evidenze/emilio/giorno-07-errori-AB.md) e [galleria di sviluppo](evidenze/emilio/giorno-07-galleria-slano.jpg).

**Daniel**

- [x] Proseguire B.
- [x] Esportare le predizioni di Slano.
- [x] Verificare confronto a parità di budget.
- [x] Se B procede nei tempi, provare su un batch l'alternanza delle viste e lo scambio delle due probabilità per C.

**Verifica congiunta della giornata**

- [x] Controllo di comparabilità, prime differenze su validation e prova tecnica delle due viste su fixture verificati nelle due copie.

Evidenze salvate o note:

- Daniel: [B completata e consegna](evidenze/daniel/giorno-07-B-finale.md),
  [verifiche finali](evidenze/daniel/giorno-07-B-finale.json) e
  [ricevuta dello ZIP](evidenze/daniel/giorno-07-B-consegna.json).
  Venti epoche e 2.000 aggiornamenti; migliore epoca 1, soglia 0,45.
  Cinquanta probabilità e maschere riprodotte identiche in nuova inferenza.
- [Comparabilità A/B](evidenze/daniel/giorno-07-confronto-AB.json) verificata:
  stessi dati, inizializzazione, loss, codice scientifico condiviso, ordine
  dei campioni e budget. IoU B 0,937861, inferiore ad A di 0,112026 punti
  percentuali e pari al riferimento tutto rifiuto. FP bio 100%, robot indefinito.
- [Prova delle due viste su fixture](evidenze/daniel/giorno-07-due-viste-sintetico.json)
  superata senza aggiornamenti; C non attivata, decisione al giorno 8.
  Budget complessivo 4/6. Lokrum chiuso.
- Emilio: [analisi a coppie e riproduzione](evidenze/emilio/giorno-07-errori-AB.md)
  con [rapporto macchina](evidenze/emilio/giorno-07-verifica-AB.json).
  B recupera 34.822 pixel di rifiuto persi da A e aggiunge 47.834 falsi
  positivi biologici. [Chiusura della verifica congiunta](evidenze/emilio/giorno-07-verifica-congiunta.md).

### Giorno 8

**Emilio**

- [x] Consolidare il confronto A/B su Slano con le verifiche di entrambi e la [tabella comune](evidenze/emilio/giorno-08-confronto-AB.csv).
- [x] Verificare gruppi interni, tempi misurati e corse rimaste. I tre prefissi candidati Bistrina compaiono già nel training e restano due corse.

**Daniel**

- [x] Chiudere B e salvare il checkpoint. I file migliore e ultimo della consegna di Daniel sono stati riletti e verificati.
- [x] Decidere con Emilio se avviare C usando la stessa architettura.
- [x] Chiudere la scelta architetturale.

**Verifica congiunta della giornata**

- [x] Tabella A/B. Decisione scritta su C e sulle estensioni. Da questo punto vale lo stop a nuove architetture.

[Confronto, disponibilità e proposta per il giorno 8](evidenze/emilio/giorno-08-confronto-e-decisione.md)
· [Rapporto con hash, gruppi e tempi](evidenze/emilio/giorno-08-confronto-risorse.json).
La proposta iniziale di Emilio lasciava C in attesa. Daniel ha poi riferito
il consenso di Emilio e autorizzato l'avvio di C: [decisione e contratto](evidenze/daniel/giorno-08-decisione-C.md).
Architettura definitiva U-Net con MobileNetV3-Small congelato; nessuna nuova
architettura dopo il giorno 8. Attive C-RAW, C-Enhanced e media 50/50;
gate appreso escluso. Il collaudo e la prima epoca reale sono verificati.
Budget ora 5/6: una sola corsa C, da proseguire senza riavvii da zero.

Daniel ha [ricalcolato il nuovo controllo di Emilio](evidenze/daniel/giorno-08-allineamento-emilio.md):
50 righe degli errori, transizioni e galleria coincidono; verificati anche
checkpoint, tempi e conteggi dei gruppi di Bistrina. Nessun passaggio tecnico
da recuperare prima della decisione. L'assenza di gruppi riservati riguarda
il gate appreso; C con fusione deterministica resta subordinata a decisione
e margine di lavoro esplicito, ora registrati nel successivo verbale di decisione.

### Giorno 9

**Emilio**

- [x] Verificare la media 50/50 e confrontare le tre viste di C su Slano. Valutare entropia, disaccordo e combinato a maschera C-MEAN fissata, con confronto casuale e coperture per gruppo.

**Daniel**

- [x] Se C è attivo, completare il training a viste alternate ed esportare entrambe le probabilità. Altrimenti consolidare riproduzione A/B e tempi.

**Verifica congiunta della giornata**

- [x] Predizioni C allineate sui 50 ID Slano, media esatta e ricalcolo riprodotto nelle due copie.

Evidenze salvate o note:

- Daniel: [C completata e consegna](evidenze/daniel/giorno-09-C-finale.md),
  [verifiche finali](evidenze/daniel/giorno-09-C-finale.json) e
  [ricevuta dello ZIP](evidenze/daniel/giorno-09-C-consegna.json).
  Venti epoche e 2.000 aggiornamenti, 1.000 per vista; unico migliore epoca 7,
  scelto dalla media a soglia 0,5. Soglie finali RAW 0,50, Enhanced 0,30, media 0,45.
  Centocinquanta NPY e PNG identici in nuova inferenza, media float32 esatta,
  ordine dei campioni e contatori verificati.
- [Confronto A/B/C](evidenze/daniel/giorno-09-confronto-ABC.csv): IoU C-RAW
  0,94093675, C-Enhanced 0,93885495, media 0,93991214. La media supera A
  di 0,093088 punti percentuali, ma non supera C-RAW. FP bio ancora elevati;
  supporto robot nullo. Budget 5/6, Lokrum chiuso.
- [Collaudo portabile](evidenze/daniel/giorno-09-C-verifica-portabilita.json)
  e [ricalcolo dagli indici ricevuti](evidenze/daniel/giorno-09-C-verifica-trasporto.json)
  superati.
- Emilio: [verifica delle tre viste e affidabilità](evidenze/emilio/giorno-09-C-e-affidabilita.md).
  Verificati 580 hash, 150 NPY e 150 PNG riprodotti identici. L'entropia
  ottiene AUROC 0,8694 e rischio 1,62% a copertura circa 80%. A quel punto
  mantiene il 20,84% dei pixel bio, tutti predetti come rifiuto. Scelte finali
  e soglie da congelare al giorno 10. Budget 5/6.

### Giorno 10

**Emilio**

- [x] Chiudere i [confronti su Slano](evidenze/emilio/giorno-10-slano-ABC.csv) per le cinque uscite e il riferimento tutto rifiuto.
- [x] Verificare metriche, soglie operative e fasce di dimensione sui file consegnati e nel ricalcolo.
- [x] Integrare la bozza di Daniel con il [verbale di Emilio](evidenze/emilio/giorno-10-verbale-congelamento.md), pronto per la revisione congiunta.

**Daniel**

- [x] Chiudere la decisione sul gate: escluso insieme alla fusione adattiva dal perimetro di Emilio approvato da Daniel; mantenute le tre viste C e Q3 senza gate.
- [x] Bloccare checkpoint, configurazioni e soglie in `configs/final_protocol.json`: tre migliori, cinque soglie operative e tagli Q3 verificati. Commit di consegna registrato al giorno 11.
- [x] Preparare il percorso di inferenza pulito: pesi A/B/C e notebook verificati in due kernel CPU; primo avvio Colab su Tesla T4 e archivio verificati; ripresa Colab e secondo archivio verificati, correzione Dopamine confermata da Daniel.

**Verifica congiunta della giornata**

- [x] Perimetro del verbale di Emilio approvato da Daniel. Metodi e configurazione con hash bloccati, con registrazione e prova pulita al giorno 11.

Evidenze: [inferenza autonoma e istruzioni Colab](evidenze/daniel/giorno-10-inferenza-pulita.md), [verifica locale](evidenze/daniel/giorno-10-inferenza-verifica.json), [pacchetto](evidenze/daniel/giorno-10-inferenza-consegna.json). Quattro RGB Slano, cinque uscite, nessun aggiornamento. [Esito Colab riportato](evidenze/daniel/giorno-10-inferenza-colab-esito.json): Tesla T4, confronto numerico PASSED. [ZIP e confronti verificati localmente](evidenze/daniel/giorno-10-inferenza-colab-verifica.json); [ripresa Colab e secondo ZIP verificati](evidenze/daniel/giorno-10-inferenza-colab-ripresa-verifica.json); perimetro successivamente approvato nella revisione seguente; commit finale, prova completa Slano e accesso a Lokrum ancora pendenti.

Emilio ha fissato la proposta nel [rapporto con hash, metodi, metriche e soglie](evidenze/emilio/giorno-10-congelamento-proposto.json).
Daniel ha approvato i metodi e il perimetro Q3. [Revisione e blocco](evidenze/daniel/giorno-10-revisione-e-blocco.md), [verifica incrociata](evidenze/daniel/giorno-10-allineamento-emilio.json) e [controllo del blocco](evidenze/daniel/giorno-10-blocco-finale-verifica.json). Commit `06e80f7` registrato e prova pulita documentata al giorno 11. Budget 5/6.

### Giorno 11

La precedente anticipazione su quattro RGB è documentata nel giorno 10. Il replay completo sui cinquanta Slano è verificato localmente e in Colab. Dopo il controllo incrociato, Emilio ha registrato l'accesso e preparato i riferimenti di Lokrum.

**Emilio**

- [x] Ripetere la valutazione su Slano da una copia pulita. Cinque uscite e Q3 riprodotti con lo stesso supporto e le stesse soglie.
- [x] Dopo il controllo incrociato, generare e verificare le 500 maschere dei 100 ID Lokrum con le regole congelate.

**Daniel**

- [x] Ripetere l'inferenza sui 50 Slano dal notebook e dai pesi: due kernel CPU nuovi, 250 NPY e PNG identici per esecuzione, ripresa e metriche verificate. Esecuzione CPU Colab completa verificata: 250 confronti numerici entro tolleranza, 11 pixel diversi di cui uno valido; riferimento locale invariato.
- [x] Produrre le cinque uscite sui 100 RGB Lokrum dopo il controllo incrociato: pipeline collaudata su Slano, accesso registrato, 500 NPY e PNG verificati, riproduzione nel notebook identica. Nessun uso di ground truth o nuovo training.

**Verifica congiunta della giornata**

- [x] Prova di ripartenza e verifica pulita completate, maschere di test verificate e accesso sperimentale a Lokrum registrato.

Evidenze: [replay e ripresa di Daniel](evidenze/daniel/giorno-11-replay-slano.md), [esito completo CPU Colab](evidenze/daniel/giorno-11-colab-esito.md), [verifica pulita e preparazione di Emilio](evidenze/emilio/giorno-11-slano-e-apertura-lokrum.md). Commit congelato `06e80f7`. [Registro di accesso](evidenze/emilio/giorno-11-accesso-lokrum.json) e [hash delle due consegne Lokrum](evidenze/emilio/giorno-11-maschere-lokrum.json).
Inferenza scientifica di Daniel completata nella stessa campagna CPU: [consegna, verifiche e notebook](evidenze/daniel/giorno-11-inferenza-lokrum.md). Cinquecento NPY e PNG verificati; metriche finali ancora assegnate a Emilio. Anche il replay CPU Colab è verificato: [esito completo](evidenze/daniel/giorno-11-lokrum-colab-esito.md), 500 confronti entro tolleranza e 11 pixel diversi, riferimento locale invariato. Zero nuovi addestramenti, budget 5/6.

### Giorno 12

**Emilio**

- [x] Preparare e collaudare su Slano il valutatore e la galleria per Lokrum.
- [x] Eseguire la valutazione sui 100 frame di Lokrum, con risultati globali, per telecamera, per dimensione e analisi Q3.
- [x] Selezionare e verificare visivamente sei casi rappresentativi, inclusi falsi positivi su organismi e robot.

**Daniel**

- [x] Verificare integrità e geometria dei 500 NPY e PNG Lokrum, incluse soglie, indici, checkpoint e media C esatta.
- [x] Misurare tempi CPU sui metodi fissati: A 12,012819 s, B 37,105533 s, C 49,233166 s; totale 100,457507 s con carico e controlli pesi.
- [x] Stress test esclusi dal protocollo congelato: nessuna esecuzione prevista.

**Verifica congiunta della giornata**

- [x] Metriche finali e denominatori ricontati, tempi CPU di Daniel confrontati con l'export ufficiale e figure di errore verificate.

Evidenze del giorno: [risultati finali e riproduzione](evidenze/emilio/giorno-12-risultati-lokrum.md), [galleria Lokrum](evidenze/emilio/giorno-12-lokrum/galleria.jpg), [verifica di Emilio](evidenze/emilio/giorno-12-lokrum/verifica.json) e [integrità e tempi di Daniel](evidenze/daniel/giorno-12-lokrum-integrita-e-tempi.json). Budget complessivo 5/6.

### Giorno 13

**Emilio**

- [x] Spiegare errori su organismi e robot, piccoli oggetti e differenze fra telecamere con casi e denominatori verificati.
- [x] Scrivere i limiti delle annotazioni e del test geografico.

**Daniel**

- [x] Spiegare effetti della correzione e del costo: confronto Slano/Lokrum, riferimento tutto-rifiuto e tempi CPU documentati.
- [x] Se attive, interpretare fusione e incertezza anche nei casi sfavorevoli: tre viste C e Q3 analizzati con soglie congelate; gate e fusione adattiva esclusi.

**Verifica congiunta della giornata**

- [x] Tabelle, galleria, conclusioni e limiti concordati: contributo di Emilio rivisto e conferma esplicita di Daniel registrata nella verifica congiunta.

Evidenze: [errori e limiti discussi da Emilio](evidenze/emilio/giorno-13-errori-e-limiti.md), [interpretazione di Daniel](evidenze/daniel/giorno-13-interpretazione-finale.md), [confronto e costi](evidenze/daniel/giorno-13/confronto-e-costi.csv), [trasferimento Q3](evidenze/daniel/giorno-13/trasferimento-q3.csv) e [ricontrollo delle tabelle](evidenze/daniel/giorno-13/verifica.json). Attività individuali e [verifica congiunta](evidenze/daniel/giorno-13-verifica-congiunta.md) completate. Nessun nuovo training o inferenza.

### Giorno 14

**Emilio**

- [x] Scrivere dati, valutazione ed errori e integrarli con il metodo di Daniel nella bozza della relazione.
- [x] Provare il notebook di Daniel dal pacchetto di consegna in un kernel CPU nuovo, con persistenza e ricalcolo delle metriche verificati.

**Daniel**

- [x] Scrivere metodo ed esperimenti: sezione pronta per l'integrazione nella relazione.
- [x] Ripetere un calcolo delle metriche di Emilio: cinque uscite sui 50 Slano ricalcolate dai target e dalle predizioni salvate, con conteggi e domini corrispondenti alle consegne.
- [x] Verificare accesso ai pesi e salvataggio persistente: parti Git, ricevute, sessione Colab scaricata e tre checkpoint congelati ricontrollati; nessun nuovo montaggio Drive o training.

**Verifica congiunta della giornata**

- [x] Bozza di relazione e checklist di riproducibilità approvate da Emilio e Daniel.

Evidenze: [bozza della relazione](relazione-bozza.md), [prova del notebook e checklist di riproducibilità](evidenze/emilio/giorno-14-prova-notebook.md), [rapporto della prova di Emilio](evidenze/emilio/giorno-14-notebook-verifica.json), [ricalcolo, pesi e persistenza di Daniel](evidenze/daniel/giorno-14-verifiche-e-consegna.md) e [verifica congiunta con entrambe le approvazioni](evidenze/emilio/giorno-14-verifica-congiunta.md).

### Giorno 15

**Emilio**

- [x] Chiudere relazione, figure e nota individuale impaginata. La versione LaTeX attuale ha otto pagine totali, di cui sei numerate di contenuto.
- [x] Verificare spiegazione di metodo, split e metrica, con risposte controllate e tempi misurati tramite lettura sintetica.

**Daniel**

- [x] Chiudere notebook, README e nota individuale: notebook identico a quello collaudato, indice e guida di consegna aggiornati, nota individuale impaginata.
- [ ] Provare con Emilio la demo completa.

**Verifica congiunta della giornata**

- [ ] Repository o ZIP verificato, relazione di 6–8 pagine, demo di circa tre minuti e nota di mezza pagina a persona.

Evidenze: [chiusura dei materiali di Emilio](evidenze/emilio/giorno-15-chiusura.md), [relazione finale](../output/pdf/seaclear-relazione.pdf), [note individuali](../output/pdf/seaclear-note-individuali.pdf), [chiusura dei materiali di Daniel](evidenze/daniel/giorno-15-chiusura-materiali.md), [guida di consegna](consegna.md) e [scaletta della demo](demo.md). [Revisione dei PDF](evidenze/daniel/giorno-15-revisione-emilio.md) superata: sei pagine A4 e note complete nelle rispettive metà pagina. Anche [ricezione dei target e ricalcolo finale di Daniel](evidenze/daniel/giorno-15-ricezione-valutazione.md) sono completati; ZIP e SHA già condivisi in Git. Restano la prova effettiva della demo con entrambi e il controllo finale comune.

Collaudo aggiuntivo del 19 dicembre: [feedback sulla guida in parole semplici](evidenze/daniel/feedback-guida-parole-semplici.md). Ricomposizione dei pacchetti, ricalcolo in un ambiente dati nuovo ed esecuzione delle sei celle in un kernel CPU locale nuovo verificati. Non costituisce una demo congiunta o un nuovo avvio Colab.

Revisione del 31 dicembre: [nuovi commit, relazione LaTeX e preparazione all'esame](evidenze/daniel/revisione-pre-esame-20261231.md). Relazione attuale di otto pagine, esempi numerici e undici figure verificati. Sistemate le istruzioni per la copia di Daniel; restano demo con entrambi e verifica dell'accesso del destinatario.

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
