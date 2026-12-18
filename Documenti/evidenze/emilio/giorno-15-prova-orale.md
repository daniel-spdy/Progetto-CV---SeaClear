# Giorno 15 di Emilio — traccia orale e verifica delle risposte

Questa traccia riprende la divisione della demo di tre minuti. Gli esempi e i conteggi sono verificati nella relazione e nei CSV. La prova tecnica qui descritta è individuale. La prova in presenza di entrambi ha una registrazione separata. [Demo comune](../../demo.md) · [Risultati ufficiali](giorno-12-risultati-lokrum.md).

## Interventi per la demo

**0:00–0:20 · Domanda e split**

> Ci chiediamo se correggere il colore aiuti a distinguere i rifiuti da organismi e robot su un sito nuovo. Addestriamo su duecento frame di Bistrina, scegliamo pesi e soglie su cinquanta di Slano e valutiamo cento frame di Lokrum a scelte congelate.

**0:20–0:45 · Maschere e validità**

> Qui vedete un fotogramma, le annotazioni e le predizioni. L'arancione segna il rifiuto, il verde i negativi annotati. Il grigio è ignorato perché manca una classe affidabile. Nella valutazione, pesci e parti del robot sono negativi osservabili. Questa regola vale allo stesso modo per tutti i modelli.

**1:45–2:25 · Risultati e due errori**

> L'IoU confronta i pixel di rifiuto corretti con l'unione tra predizione e annotazione sui pixel validi. B sale dal cinquantasette virgola ottantatré al cinquantotto virgola venti per cento. Guadagna richiamo classificando tutti i pixel validi come rifiuto. Vediamo due conseguenze nella galleria: i pesci segnati in rosa e il cavo del robot. Entrambi sono falsi positivi. Il confronto con la soluzione tutto-rifiuto rende visibile il limite del guadagno.

**2:50–3:00 · Chiusura comune**

> Su Lokrum, l'IoU va letta insieme ai falsi positivi e alla copertura delle annotazioni.

## Risposte brevi verificate

| Domanda | Risposta |
| --- | --- |
| Che cosa cambia fra A e B? | La rappresentazione RGB. Stessa piccola U-Net con encoder MobileNetV3-Small preaddestrato e congelato, stessi split, maschere, geometria e budget. B applica White Balance e CLAHE. C è il confronto secondario a pesi condivisi. |
| Perché tre siti? | Bistrina serve a imparare i pesi, Slano a scegliere checkpoint e soglie, Lokrum a verificare il trasferimento dopo il congelamento. Il sito è il gruppo conservativo e il test usa un singolo sito. |
| Come calcoli l'IoU? | Sommo TP, FP e FN sugli stessi pixel validi di tutti i frame e calcolo `TP / (TP + FP + FN)`. Per B, `3.630.238 / (3.630.238 + 2.607.094 + 0) = 0,582018`. |
| B è quindi preferibile? | Su questo supporto B recupera tutti i positivi e classifica come rifiuto tutti i negativi, con il 100% di falsi positivi su organismi e robot. Il suo punteggio coincide con tutto-rifiuto. |
| Perché i risultati per telecamera e dimensione sono così diversi? | La Bluerobotics contiene tutti i robot validi, la SIP-E323CV ha solo rifiuti validi. Nei frame di sola fascia piccola molti falsi positivi abbassano l'IoU anche con richiamo per istanza elevato. |
| Che cosa dimostra il replay? | Da soli RGB e pesi congelati si riproduce l'export. Con i target nel valutatore si ricostruiscono le tabelle. Le prove in locale e Colab verificano la riproducibilità della stessa campagna. |

[Metodo e budget](../daniel/giorno-14-metodo-ed-esperimenti.md) · [Conteggi usati per l'IoU](giorno-12-lokrum/globali.csv) · [Galleria](giorno-12-lokrum/galleria.jpg).

## Controllo dei tempi

Il 18 dicembre 2026 la lettura sintetica in italiano a velocità normale ha prodotto questi tempi. La misura riguarda la sola traccia parlata, con l'avvio e i cambi schermata affidati alla prova congiunta.

| Intervento | Tempo misurato | Tempo assegnato |
| --- | ---: | ---: |
| Domanda e split | 16,59 s | 20 s |
| Maschere e validità | 22,69 s | 25 s |
| Risultati e due errori | 32,71 s | 40 s |
| Chiusura comune | 6,45 s | 10 s |
