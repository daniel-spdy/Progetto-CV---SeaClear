# SeaClear in parole semplici

## Il progetto in quattro frasi

Abbiamo preso foto del fondale e chiesto a un programma di **colorare i punti in cui vede un rifiuto**. Volevamo capire se sistemare i colori delle foto aiutasse il programma a distinguere meglio i rifiuti dai pesci e dalle parti del robot. Abbiamo fatto la prova finale a **Lokrum**, un posto che avevamo tenuto da parte mentre sceglievamo come far funzionare il programma. La versione con i colori corretti ha preso un punteggio leggermente più alto, perché sui punti valutati ha chiamato **tutto** rifiuto, compresi pesci e parti del robot.

**Se devi presentarlo tra poco**, apri la [relazione finale](output/pdf/seaclear-relazione.pdf) a pagina 3, la [galleria degli errori](Documenti/evidenze/emilio/giorno-12-lokrum/galleria.jpg) e il [notebook già eseguito nella copia di Emilio](outputs/giorno-14-emilio-notebook/notebook-eseguito.ipynb). Poi vai alla sezione [Come fare la demo davanti al prof](#come-fare-la-demo-davanti-al-prof). Il terzo file è locale. Più sotto trovi come ricrearlo dopo un `git pull`.

## Che cosa fa il programma

1. Gli diamo una foto subacquea. Nella foto ci possono essere rifiuti, animali e parti del robot che l'ha scattata.
2. Il programma dà a ogni **pixel**, cioè a ogni puntino della foto, un punteggio da 0 a 1. Più è alto, più il programma pensa che lì ci sia un rifiuto.
3. Applichiamo una **soglia**, cioè un numero che decide da dove in poi il puntino viene chiamato rifiuto. Otteniamo una **maschera**, l'immagine che colora i punti che il programma ha scelto.
4. Per dargli un voto usiamo le **annotazioni**, cioè i contorni disegnati da chi ha preparato il dataset. Confrontiamo la risposta del programma con quei contorni. Contiamo solo i pixel con una classe utilizzabile. Lasciamo fuori il fondo privo di annotazione e le zone in cui i contorni di rifiuti e negativi si sovrappongono.

Ci sono tre versioni del programma. **A RAW** lavora con le foto originali. **B Enhanced** lavora con le foto con i colori corretti. A e B usano lo stesso tipo di rete, lo stesso punto di partenza e lo stesso numero di aggiornamenti. **C** è un esperimento in più. Una sola rete impara con entrambi i tipi di foto e dà tre risposte sulla stessa immagine. Una dalla foto originale, una dalla foto corretta e una dalla media dei due punteggi. In tutto sono **cinque uscite** da confrontare. [Metodo nella relazione](output/pdf/seaclear-relazione.pdf).

## Perché abbiamo usato tre posti

Immagina un compito in classe. Servono degli esercizi per imparare, altri per provare le proprie scelte e un compito finale per capire come si va su qualcosa di nuovo. Abbiamo usato posti diversi per questi tre ruoli.

| Posto | Quante foto | Che cosa ci abbiamo fatto |
| --- | ---: | --- |
| **Bistrina** | 200 | Qui il programma ha imparato dai contorni. È l'**addestramento** (*train*). |
| **Slano** | 50 | Qui abbiamo scelto quale versione salvata usare e quale soglia mettere. È la **prova di sviluppo** (*validation*). |
| **Lokrum** | 100 | Qui abbiamo misurato i risultati finali, dopo aver bloccato tutte le scelte. È il **test**. |

Il prof prevedeva anche un percorso per chi lavora con la **CPU**, il processore normale del computer. Abbiamo usato quel percorso con immagini portate a 256 pixel sul lato lungo e una parte della rete già addestrata tenuta ferma. Abbiamo contato **5 addestramenti su 6 disponibili**. Ripetere le predizioni con pesi già salvati è come rifare il compito con lo stesso programma e non aggiunge un addestramento. [Scheda dati e manifest](Documenti/scheda-dati.md) · [Regole fissate prima del test](configs/final_protocol.json).

## Che cosa abbiamo fatto giorno per giorno

In breve, **Emilio** ha curato foto, contorni, voto finale e spiegazione degli errori. **Daniel** ha curato il modello, le prove di addestramento e il notebook che fa funzionare il programma. Ci siamo scambiati i file per controllare che le cose funzionassero su due copie diverse.

| Giorno | Emilio | Daniel |
| ---: | --- | --- |
| 1 | Ha contato e ordinato le foto per posto e telecamera. Ha studiato i nomi delle classi e iniziato a vedere gli esempi. | Ha preparato gli strumenti sul computer e su Colab. Ha fatto passare immagini finte nella rete per controllare che funzionasse. |
| 2 | Ha chiuso i primi 20 controlli sulle foto e preparato un piccolo pacchetto di immagini e maschere. Ha calcolato il primo voto e fatto il primo pannello. | Ha provato la rete su dati veri, consegnato le prime maschere su otto foto di Slano e misurato se il lavoro stava nei tempi e nelle risorse. |
| 3 | Ha scelto quali 200 foto di Bistrina, 50 di Slano e 100 di Lokrum usare. Ha fissato le regole per i contorni e i punti dubbi. | Ha scelto rete e impostazioni comuni per A e B. Ha provato che si potesse riprendere da un salvataggio senza ricominciare da zero. |
| 4 | Ha preparato 1.250 maschere sulle 250 foto di sviluppo. Ha controllato foto troppo simili e completato i 40 controlli visivi chiesti dal prof, con cavi e organismi. | Ha controllato che foto e contorni restassero allineati dopo il ridimensionamento. Ha iniziato l'addestramento di A e salvato la prima epoca. |
| 5 | Ha scritto la scheda dati e rifatto i conti di A su Slano, anche con esempi calcolati a mano. Ha creato la prima tabella e una figura. | Ha finito A, scelto il salvataggio migliore su Slano e ripetuto le predizioni partendo dai pesi salvati. |
| 6 | Ha fissato come distinguere rifiuti piccoli, medi e grandi usando Bistrina. Ha preparato i conti separati per telecamera, dimensione e tipo di errore. | Ha controllato e fissato il modo di correggere i colori. Poi ha avviato B. |
| 7 | Ha verificato che A e B fossero confrontati sulle stesse 50 foto di Slano. Ha controllato le maschere e fatto una prima galleria degli errori. | Ha proseguito B, esportato le risposte e provato su pochi dati la possibilità di far usare alla stessa rete entrambi i tipi di foto. |
| 8 | Ha messo insieme la tabella A/B e controllato quante prove e quante risorse restavano. | Ha chiuso B e salvato i pesi. Insieme abbiamo deciso di provare C con la stessa rete e una media semplice. |
| 9 | Ha controllato che la media di C fosse esatta e ha provato su Slano se l'incertezza aiutava a trovare gli errori. | Ha finito C, con metà aggiornamenti sulle foto originali e metà su quelle corrette. Ha consegnato entrambe le versioni e la media. |
| 10 | Ha verificato le cinque uscite di Slano e il confronto con «tutto-rifiuto». Ha integrato il documento che fissava le scelte. | Ha preparato il notebook che usa i pesi già salvati. Abbiamo bloccato pesi, soglie e regole prima di aprire il test. |
| 11 | Ha ripetuto i conti di Slano da una copia pulita. Poi ha preparato le 500 maschere di riferimento per i 100 fotogrammi di Lokrum, cinque tipi di maschera per foto. | Ha rifatto le predizioni di Slano, poi ha prodotto le cinque uscite di Lokrum dai soli RGB con i pesi fissi. Ha verificato anche la riproduzione in Colab. |
| 12 | Ha calcolato i risultati di Lokrum per metodo, telecamera e dimensione. Ha controllato l'incertezza e selezionato sei esempi per la galleria. | Ha controllato i file prodotti e misurato quanto impiegano A, B e C sulla CPU. |
| 13 | Ha spiegato gli errori su pesci, robot e piccoli rifiuti e i limiti delle annotazioni. | Ha spiegato l'effetto della correzione, i tempi, la media C e l'incertezza. Abbiamo concordato che cosa si poteva concludere. |
| 14 | Ha integrato dati, risultati ed errori nella bozza. Ha usato il notebook di Daniel in un ambiente nuovo e rifatto i conti dalle nuove predizioni. | Ha scritto metodo ed esperimenti, rifatto i conti di Slano di Emilio e verificato pesi, salvataggi e bozza. Entrambi abbiamo approvato la bozza e la lista dei controlli. |
| 15 | Ha chiuso la relazione di sei pagine, le figure e le note impaginate. Ha preparato le risposte da dare al prof e verificato i suoi tempi con una lettura sintetica. | Ha chiuso notebook, indice e nota individuale e preparato la scaletta comune. La prova della demo con entrambi e l'ultimo controllo della consegna sono ancora da fare. |

[Piano dei 15 giorni con le prove](Documenti/piano-operativo.md) · [Registro degli esperimenti](Documenti/evidenze/registro-esperimenti.md).

## Che cosa chiede il prof e che cosa mostrargli

| Richiesta del prof | Dove si vede che l'abbiamo fatta |
| --- | --- |
| Segnare i pixel dei rifiuti e controllare che organismo e robot vengano trattati come negativi, con 40 immagini controllate a vista. | [Scheda dati](Documenti/scheda-dati.md), [controllo delle annotazioni](Documenti/evidenze/emilio/giorno-04-sviluppo-e-consegna.md) e [galleria di Lokrum](Documenti/evidenze/emilio/giorno-12-lokrum/galleria.jpg). |
| Separare le foto per posto, lasciare il test per la fine e confrontare foto originali con una correzione classica a condizioni paragonabili. | Pagine 1–2 della [relazione](output/pdf/seaclear-relazione.pdf), [liste delle foto](manifests/) e [regole congelate](configs/final_protocol.json). |
| Dare IoU, Dice, precisione, richiamo e falsi allarmi su organismi e robot. Far vedere come cambiano con telecamera e dimensione del rifiuto. | Pagina 3 della [relazione](output/pdf/seaclear-relazione.pdf), [tabella generale](Documenti/evidenze/emilio/giorno-12-lokrum/globali.csv), [telecamere](Documenti/evidenze/emilio/giorno-12-lokrum/domini.csv) e [dimensioni](Documenti/evidenze/emilio/giorno-12-lokrum/dimensioni.csv). |
| Mostrare esempi concreti di errori. | Pagina 4 della [relazione](output/pdf/seaclear-relazione.pdf). Mostra soprattutto i pesci e il cavo del robot. |
| Dare codice, istruzioni, dati di riferimento, pesi e risultati che si possano ripetere senza rifare gli addestramenti. | [Guida di consegna](Documenti/consegna.md), [notebook di Lokrum](notebooks/seaclear_lokrum.ipynb), [prova di riproduzione](Documenti/evidenze/emilio/giorno-14-prova-notebook.md) e pacchetto di valutazione da rendere accessibile al prof insieme al suo SHA. |
| Consegnare un repository o ZIP ordinato, una relazione di 6–8 pagine, una demo di circa tre minuti e una nota di mezza pagina a persona. | [PDF di sei pagine](output/pdf/seaclear-relazione.pdf), [due note impaginate](output/pdf/seaclear-note-individuali.pdf), [scaletta](Documenti/demo.md) e [guida ai file da consegnare](Documenti/consegna.md). |

C e lo studio dell'incertezza sono approfondimenti. Il confronto che risponde alla domanda della traccia è **A contro B sul sito Lokrum**. Il prof scrive che un risultato negativo va bene se il confronto è corretto e si spiega dove il metodo sbaglia. [Traccia P12](Documenti/Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#p12-segmentare-rifiuti-marini-senza-confonderli-con-organismi-e-robot) · [Regole di consegna](Documenti/Progetti%20Computer%20Vision/Catalogo_progetti_Computer_Vision.md#cosa-consegnare).

## I nostri risultati sono buoni?

### Il voto principale, spiegato prima dei numeri

La **IoU** misura quanto la zona che il programma ha colorato coincide con quella del riferimento. Conta anche se il programma colora troppo o troppo poco. Esempio semplice. Colora bene 6 puntini, ne colora 2 di troppo e ne lascia fuori 2 che doveva colorare. La IoU è **6 ÷ (6 + 2 + 2) = 60%**. I puntini di troppo sono **falsi positivi**, quelli mancanti sono **falsi negativi**.

### Che cosa è successo sulle 100 foto di Lokrum

| Uscita | IoU | Pixel validi di organismi chiamati rifiuto | Pixel validi di robot chiamati rifiuto |
| --- | ---: | ---: | ---: |
| **A, foto originali** | **57,83%** | **84,38%** | **99,48%** |
| **B, foto corrette** | **58,20%** | **100%** | **100%** |
| C, vista originale | 57,26% | 82,39% | 98,43% |
| C, vista corretta | 57,98% | 99,77% | 100% |
| C, media delle due viste | 57,07% | 87,40% | 99,56% |
| Regola di controllo «tutto-rifiuto» | 58,20% | 100% | 100% |

Gli altri numeri del confronto principale sono **Dice 73,28% per A e 73,58% per B**, **precisione 58,20% per entrambi** dopo l'arrotondamento, e **richiamo 98,91% per A e 100% per B**. La tabella completa è a pagina 3 della [relazione](output/pdf/seaclear-relazione.pdf).

- **B vince di poco nella IoU, di 0,37 punti percentuali.** Recupera i 39.464 pixel di rifiuto che A aveva perso e aggiunge 27.924 falsi allarmi. Sui pixel valutati la sua risposta coincide esattamente con dire «è tutto rifiuto». Quindi il punteggio più alto **non dimostra che la correzione separi meglio rifiuti, pesci e robot**.
- **Come prova, il risultato è utile. Come strumento per il robot, è debole.** Abbiamo una risposta chiara alla domanda e sappiamo anche dove il programma sbaglia. Perfino A confonde quasi tutti i pixel validi del robot. Anche C RAW, la vista con meno falsi allarmi fra le cinque, ne fa ancora moltissimi.
- **Fare la media non ha risolto il problema.** La media di C segna una IoU più bassa delle sue due risposte prese da sole. Abbiamo anche provato a lasciare da parte i punti più incerti. I tre tagli scelti a Slano aumentano la quota di errori sui punti che rimangono a Lokrum. Nel grafico completo un indicatore, l'entropia, fa leggermente meglio del caso come media sull'intera curva. Ai tagli scelti per usarlo, il vantaggio scompare.
- **Il contesto conta.** Su Slano A e B stanno intorno al 94% di IoU, ma lì quasi tutti i pixel valutabili erano rifiuti e mancavano pixel validi del robot. Su Lokrum abbiamo valutato il **3,01% dei pixel originali**, quelli con annotazioni utilizzabili. Tutto il robot annotato e valido proviene da una sola telecamera. Nei frame con soli rifiuti piccoli, A e B trovano molti punti corretti, ma i falsi allarmi portano la IoU a circa il **26,1%**. Il test copre un posto solo.

[Risultati completi](Documenti/evidenze/emilio/giorno-12-risultati-lokrum.md) · [Errori e limiti](Documenti/evidenze/emilio/giorno-13-errori-e-limiti.md) · [Grafico dell'incertezza](Documenti/figure/lokrum-rischio-copertura.png).

## Come fare la demo davanti al prof

### Prima del colloquio, apri tre cose

1. **[La relazione a pagina 3](output/pdf/seaclear-relazione.pdf).** È la tabella con A, B, C e «tutto-rifiuto». Pagina 1 per lo split, pagina 4 per gli errori e pagina 5 per l'incertezza.
2. **[La galleria](Documenti/evidenze/emilio/giorno-12-lokrum/galleria.jpg).** Aprila in un'altra scheda e ingrandisci le ultime due righe. Nella legenda, arancione è rifiuto, verde è negativo annotato, rosa è un falso allarme, azzurro è un rifiuto perso e grigio è una zona ignorata. In `seaclear_03560` indica i pesci in rosa. In `seaclear_03321` indica il cavo e la gamba del robot in rosa.
3. **Il notebook già eseguito.** In VS Code usa **File → Apri file** e scegli `outputs/giorno-14-emilio-notebook/notebook-eseguito.ipynb`. È la copia di Emilio con le risposte già calcolate. Scorri fino a **Confronto con le predizioni consegnate** e cerca `PASSED`, `images: 100` e le cinque uscite. Puoi poi indicare l'ultima cella, che dice dove sono stati salvati i file. Il notebook ufficiale in `notebooks/` ha le celle da eseguire, mentre la copia in `outputs/` contiene anche il risultato della prova.

Spiega al prof che gli stai mostrando **una vera esecuzione fatta prima**. `PASSED` vuol dire che il programma è riuscito a rifare la prova e che le risposte sono state confrontate con quelle salvate. Il voto di qualità si legge nella tabella delle metriche. Nella prova locale sono risultate identiche 500 mappe di punteggi e 500 maschere. [Rapporto della prova di Emilio](Documenti/evidenze/emilio/giorno-14-notebook-verifica.json).

### Durante i tre minuti

| Tempo | Chi parla | Cosa fare sullo schermo e cosa dire |
| --- | --- | --- |
| 0:00–0:20 | Emilio | Mostra la tabella dei tre posti. «Abbiamo provato a vedere se correggere il colore aiuta a separare i rifiuti da pesci e robot in un posto nuovo.» |
| 0:20–0:45 | Emilio | Mostra una riga della galleria. Indica foto, maschera di riferimento e risposta del programma. Spiega perché il grigio è fuori dal voto. |
| 0:45–1:15 | Daniel | Mostra le celle con le impostazioni. «A guarda la foto originale. B guarda la stessa foto con i colori corretti. Le condizioni del confronto sono le stesse.» |
| 1:15–1:45 | Daniel | Mostra `PASSED`, 100 foto, cinque uscite e salvataggio. «Questa è la prova dai pesi già salvati. Da una foto il programma produce la sua maschera.» |
| 1:45–2:25 | Emilio | Torna alla tabella di pagina 3. Indica **57,83%**, **58,20%** e la riga **tutto-rifiuto**. Fai vedere i pesci e il cavo nella galleria. |
| 2:25–2:50 | Daniel | «Abbiamo provato anche a fare la media delle due viste e a segnalare i punti incerti. Su questo test la media e i tre tagli d'incertezza non hanno dato il vantaggio sperato.» |
| 2:50–3:00 | Entrambi | «Per capire se funziona dobbiamo guardare il voto e anche gli errori, sulle zone che possiamo davvero valutare.» |

Tenete PDF e galleria aperti anche se state usando Colab. Se l'upload impiega troppo, potete mostrare direttamente i file già pronti. Fate una prova insieme prima del colloquio per prendere i tempi dei cambi di scheda. [Scaletta comune](Documenti/demo.md) · [Traccia orale di Emilio](Documenti/evidenze/emilio/giorno-15-prova-orale.md).

### Come farlo partire da zero in Google Colab

Fallo prima della presentazione. Questa è la prova che rifà le predizioni, usando i pesi già pronti. Serve un account con il permesso di salvare su Google Drive.

1. Apri PowerShell nella cartella del progetto, quella che contiene `README.md`. Esegui:

   ```powershell
   python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
   ```

   Il comando ricompone un file ZIP che su Git è diviso in pezzi. Se `python` non è disponibile e usi l'ambiente già preparato da Emilio, sostituiscilo con `.\.venv\Scripts\python.exe`.

2. Apri [Google Colab](https://colab.research.google.com/). Carica **`notebooks/seaclear_lokrum.ipynb`** dal computer. Questo è il notebook del test finale. Lascia `DEVICE_REQUEST` su `cpu` e `PREVIOUS_SESSION_PATH` vuoto, come nelle impostazioni di partenza.
3. Esegui tutte le celle in ordine. Consenti il montaggio di Google Drive quando viene chiesto. Quando compare la richiesta di caricare i file, scegli **entrambi** i file dalla cartella `outputs/colab/`:

   - `avvio-lokrum-ABC.zip`
   - `avvio-lokrum-ABC.zip.sha256`

4. Aspetta che finisca. Vedrai `PASSED`, 100 foto, le cinque uscite e `optimizer_updates: 0`, cioè nessun nuovo aggiornamento dei pesi. In Colab il confronto ammette piccoli scarti numerici perché l'ambiente può essere diverso dal computer usato per il test ufficiale. Nella parte finale c'è il percorso su Drive, sotto `MyDrive/SeaClear/outputs/`, dove sono salvati cartella, ZIP e impronte della prova. Puoi lasciare aperto il notebook col risultato oppure scaricarlo come `.ipynb` dopo l'esecuzione per aprirlo sul tuo computer.

Per la presentazione basta mostrare uno di questi risultati già fatti. Per la riproduzione, chi prende il repository può seguire i passi qui sopra. [Guida dettagliata](Documenti/consegna.md#riproduzione-dellinferenza-in-colab).

### Se il prof vuole rifare anche il voto sul suo computer

Le operazioni sono due. Il notebook vede le **foto** e produce le **risposte**. Il programma `evaluate_final_campaign.py` prende **risposte e contorni di riferimento** e rifà le tabelle. Può usare le predizioni ufficiali che abbiamo già salvato.

Per dare al professore tutti gli ingressi, includi il repository o lo ZIP con il codice e i PDF e rendi disponibili, dalla cartella locale `outputs/p12-cpu-v1-final-v1-lokrum/`, anche **`pacchetto-lokrum-valutazione.zip`** e **`pacchetto-lokrum-valutazione.zip.sha256`**. Questi due file contengono il riferimento del voto e la sua impronta. Vanno condivisi a parte oppure inclusi nello ZIP di consegna. Un clone Git, da solo, non contiene quel pacchetto locale.

Per il ricalcolo su Windows, crea o usa l'ambiente dati e ricomponi lo ZIP delle predizioni ufficiali. Dalla radice del progetto:

```powershell
python -m venv .venv-data
.\.venv-data\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv-data\Scripts\python.exe scripts/colab_archive_parts.py restore outputs/consegna-emilio-lokrum.zip.parts.json
```

Salta le prime due righe se l'ambiente dati è già pronto. Estrai `outputs/consegna-emilio-lokrum.zip` in `outputs/predizioni-lokrum-ricevute/`, dove `report.json` deve stare accanto alle cinque cartelle dei metodi. Metti il pacchetto di valutazione e il suo SHA in `outputs/p12-cpu-v1-final-v1-lokrum/` ed estrai lo ZIP nella sua sottocartella `pacchetto/`. Tieni anche lo ZIP originale perché il valutatore ne controlla l'impronta. Poi esegui:

```powershell
.\.venv-data\Scripts\python.exe scripts/evaluate_final_campaign.py `
  --split test `
  --data-root outputs/p12-cpu-v1-final-v1-lokrum/pacchetto `
  --predictions outputs/predizioni-lokrum-ricevute `
  --output outputs/metriche-lokrum-ricalcolo
```

Se le cartelle estratte esistono già nella tua copia, puoi riusarle. L'ultima cartella, quella dei nuovi risultati, deve essere nuova. Dopo il comando apri `globali.csv` per la tabella finale e `galleria.jpg` per gli esempi. `rapporto.json` dice su quale prova hai lavorato. [Cartella con i risultati ufficiali](Documenti/evidenze/emilio/giorno-12-lokrum/) · [Verifiche e istruzioni di ricalcolo](Documenti/evidenze/emilio/giorno-12-risultati-lokrum.md#riproduzione-e-verifica-incrociata).

### Tre domande probabili e come rispondere

- **«Quindi la correzione ha funzionato?»** «Ha alzato un po' la IoU, ma il programma corretto ha segnato tutti i pixel validi come rifiuto. Quando contiamo gli errori sui pesci e sul robot, il miglioramento numerico non corrisponde a una separazione migliore.»
- **«Perché non avete usato il test per aggiustare la soglia?»** «Così Lokrum resta un posto nuovo per le nostre scelte. Se usassimo le risposte di Lokrum per ritoccare la soglia, il suo voto finale sarebbe troppo favorevole.»
- **«Cosa ci dice la telecamera con IoU quasi perfetta?»** «Nel nostro campione, la SIP-E323CV ha pixel validi solo di rifiuto. Quel voto ci dice quanti di quei punti abbiamo recuperato. Per vedere gli errori sul robot bisogna aprire la riga della Bluerobotics, dove il robot è effettivamente annotato.»

## Dizionario corto

| Parola | Significato semplice |
| --- | --- |
| **Dataset, frame, RGB** | Raccolta di foto e contorni. Un frame è una singola immagine. RGB indica i tre colori con cui è salvata la foto, rosso, verde e blu. |
| **Split e manifest** | Lo split è come dividiamo le foto tra imparare, scegliere e dare il voto finale. Il manifest è l'elenco dei file che dice dove va ciascuna foto. |
| **Annotazione o ground truth** | Il contorno di riferimento fatto dagli annotatori. È la risposta che usiamo per dare il voto, con i limiti delle zone segnate. |
| **Segmentazione e maschera** | La segmentazione decide la classe puntino per puntino. La maschera è la figura che mostra il risultato. |
| **Overlay** | Una maschera disegnata sopra la foto, così vediamo se è nel posto giusto. |
| **Positivo e negativo** | Il positivo è un punto di rifiuto. I negativi osservabili sono i punti segnati come organismo o robot. |
| **IoU, Dice, precisione e richiamo** | IoU e Dice misurano la sovrapposizione delle due maschere con formule diverse. La precisione chiede «di tutto quello che ho chiamato rifiuto, quanto era giusto?». Il richiamo chiede «di tutto il rifiuto vero, quanto ho trovato?». |
| **Baseline, RAW, Enhanced** | Baseline è la versione di partenza con cui ci confrontiamo. RAW significa foto originale. Enhanced significa foto con i colori corretti. |
| **White Balance e CLAHE** | Il primo prova a riequilibrare il colore. Il secondo rende più visibili le differenze di luce e buio in piccole zone. |
| **U-Net, encoder, decoder e pesi** | La U-Net è il tipo di rete che facciamo lavorare. L'encoder cerca schemi utili nella foto e lo teniamo fermo. Il decoder usa quegli schemi per disegnare la maschera. I pesi sono i numeri salvati che dicono alla rete come lavorare. |
| **Addestramento, epoca, loss e checkpoint** | Addestrare vuol dire far cambiare i pesi usando esempi e risposte. Un'epoca è un giro sui dati di addestramento. La loss è il numero che dice alla rete quanto sta sbagliando mentre impara. Un checkpoint è un salvataggio della rete a un certo punto. |
| **Inferenza e notebook** | Inferenza vuol dire dare una foto a un programma già addestrato e ottenere la maschera. Il notebook è un file con istruzioni e pezzi di codice da eseguire, con i risultati sotto. |
| **CPU, GPU, Colab e runtime** | CPU è il processore normale. GPU è un processore che può accelerare molti calcoli insieme. Colab permette di eseguire un notebook sul web. Il runtime è il computer temporaneo usato da Colab. |
| **Entropia, disaccordo e combinato** | L'entropia cresce se il punteggio è indeciso. Il disaccordo cresce se le due viste danno punteggi diversi. Il combinato fa la media di queste due misure. |
| **Copertura e rischio** | Se mettiamo da parte i punti incerti, la copertura dice quanti punti teniamo. Il rischio dice quanti fra quelli tenuti sono errori. |
| **AURC** | Riassume il rischio lungo tutto il grafico, mentre cambiamo quanti punti tenere. Il risultato a una soglia precisa si legge invece nel punto corrispondente. |
| **CSV, JSON, NPY e PNG** | CSV è una tabella di testo, JSON un file di informazioni ordinate. NPY salva i punteggi numerici della rete. PNG è il file immagine con la maschera. |
| **SHA-256 e `PASSED`** | Lo SHA-256 è l'impronta di un file, utile per controllare se è proprio quello giusto. `PASSED` vuol dire che il controllo è andato a buon fine. |
| **ROV** | Il robot subacqueo guidato a distanza. Nelle immagini si possono vedere, fra le altre cose, un pezzo della sua struttura o il suo cavo. |

## Da controllare prima di inviare

- [ ] Fare insieme la demo sul computer che useremo e segnare il tempo effettivo.
- [ ] Verificare che dalla consegna si aprano relazione, note, notebook, risultati e figure.
- [ ] Verificare che il professore possa prendere il pacchetto di valutazione con lo SHA, oltre agli altri file.

[Stato dei lavori](Documenti/piano-operativo.md#giorno-15) · [Guida di consegna completa](Documenti/consegna.md).
