# Demo SeaClear — scaletta di circa tre minuti

Scaletta pronta per la prova con Emilio e Daniel. Gli intervalli sono
obiettivi di presentazione: la durata effettiva non è ancora misurata.
La prova completa insieme deve essere registrata prima di spuntare la
voce corrispondente nel piano operativo.

## Preparazione prima di avviare il cronometro

Aprire la [relazione finale](../output/pdf/relazione-seaclear.pdf) alla sezione «Valutazione e risultati», la
[galleria](evidenze/emilio/giorno-12-lokrum/galleria.jpg), il
[notebook finale](../notebooks/seaclear_lokrum.ipynb) e i
[risultati globali](evidenze/emilio/giorno-12-lokrum/globali.csv).
Per mostrare output del notebook usare una sessione realmente eseguita,
con il suo ID e il rapporto `PASSED`; il sorgente Git è privo di output.
La prova di Emilio e la sessione Colab di Daniel sono documentate nelle
[evidenze incrociate](evidenze/emilio/giorno-14-prova-notebook.md).

Nella copia locale di Daniel è già disponibile
`outputs/giorno-11-lokrum-notebook/notebook-eseguito.ipynb`, con gli output
della prova CPU verificata. È un artefatto locale escluso da Git; Emilio
può usare `outputs/giorno-14-emilio-notebook/notebook-eseguito.ipynb`,
sessione `lokrum-replay-20261218T092249Z-3d8387df`.

Se si vuole usare un'esecuzione nuova, completarla prima della presentazione
seguendo la [guida di consegna](consegna.md). Installazione, upload e
montaggio Drive hanno tempi variabili. Durante la demo mostrare gli
output reali salvati, dichiarando che provengono da una riproduzione
precedente; il requisito di ripetibilità è sostenuto dal notebook e dalle
verifiche incrociate. Non avviare training o scegliere nuove soglie.

## Sequenza proposta

| Intervallo | Responsabile | Cosa mostrare e spiegare |
| --- | --- | --- |
| 0:00–0:20 | Emilio | Domanda P12 e split geografico Bistrina/Slano/Lokrum. |
| 0:20–0:45 | Emilio | RGB e riferimento della galleria, distinguendo rifiuto, negativi e pixel ignorati. |
| 0:45–1:15 | Daniel | Rete, correzione e budget condiviso; celle di configurazione e caricamento pesi. |
| 1:15–1:45 | Daniel | Esito reale del notebook, cinque uscite, CPU e salvataggio persistente. |
| 1:45–2:25 | Emilio | Confronto A/B e due errori su organismi e robot. |
| 2:25–2:50 | Daniel | Media C, trasferimento Q3 e costo delle due viste. |
| 2:50–3:00 | Entrambi | Limite del supporto annotato e conclusione. |

## Traccia parlata

**Emilio, domanda e dati.** «Studiamo se correggere il colore aiuta a
segmentare rifiuti in un sito mai usato per scegliere il metodo. Addestriamo
su 200 immagini di Bistrina, selezioniamo su 50 di Slano e valutiamo 100 di
Lokrum dopo il congelamento. Le zone senza annotazione sono ignorate;
organismi e robot sono negativi osservabili.»

**Daniel, metodo.** «Usiamo una U-Net con encoder MobileNetV3-Small
preaddestrato e congelato, ingresso a 256 pixel e loss Cross-Entropy più
Dice. A usa RAW; B applica White Balance e CLAHE prima della geometria
comune. C alterna le due viste con gli stessi pesi. Ogni rete completa
20 epoche e 2.000 aggiornamenti; checkpoint e soglie sono scelti su Slano.»

**Daniel, riproduzione.** «Il notebook riceve soltanto RGB e pesi congelati
e produce cinque uscite. Qui mostriamo una sessione già eseguita, con
controllo del dispositivo, confronto con il riferimento e salvataggio
persistente. Il ricalcolo delle metriche usa separatamente le predizioni
salvate e i target verificati.»

**Emilio, risultati.** «B passa da IoU 0,5783 di A a 0,5820, ma classifica
come rifiuto tutti i pixel validi, inclusi organismi e robot. Il piccolo
vantaggio deriva dal richiamo completo. Qui vediamo i pesci del frame
03560 e il cavo e la gamba del ROV del frame 03321: sono falsi positivi,
non rifiuti correttamente riconosciuti.»

**Daniel, estensioni.** «La media C è peggiore delle due viste singole.
I tagli di incertezza fissati su Slano aumentano il rischio sui pixel
mantenuti di Lokrum. L'entropia conserva un piccolo vantaggio nell'AURC
complessiva, senza vantaggio al taglio operativo. La lavorazione CPU
dei 100 frame costa circa 12 secondi per A, 37 per B e 49 per C a due viste.»

**Conclusione.** «La sola IoU non basta: il risultato va letto con falsi
positivi e supporto annotato. Le conclusioni riguardano questo campione
e questo protocollo geografico.»

## Domande da preparare entrambi

- Perché Slano può guidare le scelte e Lokrum deve restare fuori dallo sviluppo?
- Perché il fondo senza annotazione è ignorato e il riferimento tutto-rifiuto è utile?
- Perché C usa una rete e due passaggi, con lo stesso budget di aggiornamenti?
- Perché selezionare un checkpoint all'epoca 1 non significa aver addestrato B per una sola epoca?
- Perché disaccordo basso non certifica correttezza e perché AUROC, AURC e punto operativo possono dare indicazioni diverse?
- Quali controlli distinguono una riproduzione numerica Colab dal riferimento CPU locale?

## Esito della prova da registrare

La [prova individuale di Emilio](evidenze/emilio/giorno-15-prova-orale.md)
ha verificato i suoi interventi con una lettura sintetica cronometrata.
La prova congiunta è ancora da svolgere. Dopo averla effettuata, annotare
data, presenti, durata misurata, ID della sessione mostrata ed eventuali
correzioni della scaletta. La sola somma degli intervalli non certifica
una demo di tre minuti realmente eseguita.
