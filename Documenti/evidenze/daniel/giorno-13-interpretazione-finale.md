# Giorno 13 di Daniel — correzione, costo, media e incertezza

Analisi del 17 dicembre 2026 sulla consegna di Emilio, commit
`a28b715759f615ab0627e59c1e070f1aa31ee3e8`. Il riferimento scientifico resta
la prima inferenza CPU locale sui 100 Lokrum. Checkpoint, soglie e politica
di validità sono quelli congelati in `06e80f7`. Nessun nuovo addestramento,
inferenza o adattamento al test. Il budget resta 5/6.

Questa nota completa le due attività di Daniel del giorno 13. Le conclusioni
sono pronte per la revisione di Emilio; la verifica congiunta rimane aperta.

## Ricezione e controlli prima dell'analisi

Emilio ha consegnato metriche globali, per telecamera e dimensione, risultati
Q3, una galleria con sei casi e il controllo dell'effetto del replay Colab.
Il [suo rapporto](../emilio/giorno-12-risultati-lokrum.md) documenta anche il
ricalcolo dalle maschere e due esecuzioni con risultati identici.

Il ricontrollo di Daniel verifica gli otto hash dichiarati, i 28 file
congelati, gli stessi 100 ID per tutti i metodi, le somme delle 600 righe per
immagine, le 30 aggregazioni per dominio, le metriche globali dai conteggi,
le soglie operative e le identità rischio/copertura dei quattro indicatori
nelle 400 righe delle curve. Verifica inoltre la corrispondenza dei tempi
con il rapporto ufficiale. [Evidenza del controllo](giorno-13/verifica.json).

È una verifica aritmetica sui risultati consegnati, senza ricostruire i
target o ripetere il valutatore dalle maschere. Le fasce di dimensione e la
galleria conservano la verifica di Emilio. Nel suo
[controllo Colab](../emilio/giorno-12-lokrum/replay-colab.json), tutti gli
11 pixel cambiati sono ignorati: matrici di confusione, IoU e falsi positivi
per gruppo coincidono con il riferimento locale.

## Q1: cosa mostra la correzione White Balance e CLAHE

| Uscita | IoU Slano | IoU Lokrum | FP organismi Lokrum | FP robot Lokrum |
| --- | ---: | ---: | ---: | ---: |
| A RAW | 0,938981 | 0,578280 | 84,38% | 99,48% |
| B Enhanced | 0,937861 | 0,582018 | 100,00% | 100,00% |
| C RAW | 0,940937 | 0,572589 | 82,39% | 98,43% |
| C Enhanced | 0,938855 | 0,579844 | 99,77% | 100,00% |
| C media | 0,939912 | 0,570726 | 87,40% | 99,56% |
| Tutto-rifiuto | 0,937861 | 0,582018 | 100,00% | 100,00% |

Fonti: [Slano](../emilio/giorno-10-slano-ABC.csv),
[Lokrum](../emilio/giorno-12-lokrum/globali.csv),
[confronto esportato](giorno-13/confronto-e-costi.csv).
Le quote FP usano rispettivamente 95.202 pixel bio e 2.511.892 pixel robot.

Sul test B supera A di **0,3738 punti percentuali di IoU**. Recupera i
39.464 pixel positivi persi da A e introduce altri 27.924 falsi positivi.
B coincide esattamente con il riferimento tutto-rifiuto sul supporto
valido. Il piccolo vantaggio nella metrica primaria deriva quindi dal
richiamo completo, accompagnato dalla perdita di tutti i negativi validi.
Non dimostra una migliore separazione fra rifiuti, organismi e robot.
Questa conclusione riguarda i pixel valutabili; il fondo non annotato
rimane escluso e non permette una valutazione sull'intera immagine.

Il confronto usa una sola ricetta con White Balance seguito da CLAHE.
Senza un'ablazione dedicata non possiamo separare il contributo delle due
operazioni. I valori sono descrittivi del campione e del seed adottati;
non abbiamo repliche indipendenti per sostenere un miglioramento
statisticamente significativo o valido per ogni sito.

La quota di rifiuto fra i pixel validi passa dal 93,79% di Slano al 58,20%
di Lokrum. Anche il riferimento tutto-rifiuto cambia nella stessa misura.
La diminuzione delle IoU fra i siti va letta insieme a questa composizione,
alla presenza di robot soltanto nel supporto test e alle telecamere
disponibili. Non può essere attribuita interamente al colore o al sensore.

## Costo misurato della correzione e delle due viste

| Esecuzione CPU | Secondi per 100 immagini | Media ms/immagine | Rapporto rispetto ad A |
| --- | ---: | ---: | ---: |
| A RAW | 12,013 | 120,13 | 1,00 |
| B Enhanced | 37,106 | 371,06 | 3,09 |
| C, entrambe le viste e media | 49,233 | 492,33 | 4,10 |

Sono tempi osservati sulla CPU locale registrata nel
[rapporto hardware e tempi](giorno-12-lokrum-integrita-e-tempi.json), con
due thread, batch 2, lato 256 e float32. Comprendono lettura, preprocessing,
forward ed export: la differenza B−A comprende l'intera pipeline e non
isola il tempo della sola correzione. La media per immagine è ottenuta
dividendo il tempo della lavorazione in batch; non misura la latenza di
una richiesta singola. Il totale di 100,458 secondi comprende anche
caricamento e verifica dei pesi.

Le tre uscite C provengono dalla stessa esecuzione con due forward.
Il costo di 49,233 secondi va contato una volta; non abbiamo misurato
separatamente C RAW e C Enhanced. Le misure Colab restano prove di
portabilità su un ambiente diverso e non entrano in questa tabella.

Nel campione misurato il maggior costo di B e C non è accompagnato da
una migliore discriminazione dei negativi. Questi tempi non consentono
estrapolazioni alla GPU, a 512 pixel o a un sistema operativo in tempo reale.

## Q2: interpretazione del modello condiviso e della media

C usa gli stessi pesi per RAW ed Enhanced; la media è deterministica
50/50 sulle probabilità alla risoluzione del modello, prima della
riproiezione. La fusione adattiva e il gate sono esclusi dal protocollo.

Su Lokrum C media ha IoU **0,570726**, inferiore sia a C RAW (0,572589)
sia a C Enhanced (0,579844), oltre che ad A e B. La media non garantisce
un vantaggio quando le viste condividono errori. C RAW limita maggiormente
i falsi positivi, ma perde più rifiuti; C Enhanced mantiene più richiamo
con quasi tutti i negativi classificati come rifiuto.

Le soglie congelate delle tre viste sono diverse: 0,50 per C RAW, 0,30
per C Enhanced e 0,45 per la media. Questi risultati confrontano le
uscite operative selezionate su Slano; non isolano l'effetto cromatico a
parità di soglia. Il training C divide i 2.000 aggiornamenti fra le due
rappresentazioni, mantenendo il budget complessivo di A e B.

## Q3: trasferimento dell'incertezza da Slano a Lokrum

Gli indicatori ordinano gli errori della stessa maschera C media a soglia
0,45, sugli stessi pixel validi. I tagli sono quelli fissati su Slano per
copertura circa 80%; non vengono ricalibrati sul test.

| Indicatore | AUROC Slano → Lokrum | AURC Lokrum | Copertura Lokrum | Rischio mantenuto Lokrum |
| --- | ---: | ---: | ---: | ---: |
| Entropia | 0,8694 → 0,4635 | 0,4173 | 72,47% | 44,36% |
| Disaccordo | 0,7337 → 0,2718 | 0,5882 | 78,46% | 49,93% |
| Combinato | 0,8460 → 0,4219 | 0,4380 | 75,23% | 46,49% |
| Casuale atteso | 0,5000 → 0,5000 | 0,4277 | 80,00% | 42,77% |

[Confronto Q3 esportato](giorno-13/trasferimento-q3.csv),
[punti operativi completi](../emilio/giorno-12-lokrum/q3-sintesi.csv) e
[curve](../emilio/giorno-12-lokrum/q3-curve.csv).

Senza astensione C media sbaglia il **42,77%** dei pixel validi. Tutti i
tre tagli operativi aumentano il rischio sui pixel mantenuti: di 1,59,
7,16 e 3,72 punti percentuali. Le coperture effettive sono diverse
dall'80% di sviluppo. I punti fissati su Slano non trasferiscono quindi
il beneficio operativo osservato in validation.

L'entropia ha AURC leggermente migliore del riferimento casuale sull'intera
curva, pur avendo AUROC inferiore a 0,5 e un punto operativo peggiore.
Sono misure diverse dell'ordinamento e della selezione: non è corretto
descrivere ogni sua metrica come peggiore del casuale. Il disaccordo
fallisce nettamente nell'ordinamento globale, con AUROC 0,2718. Un basso
disaccordo può accompagnare due viste entrambe sbagliate; non certifica
la correttezza della segmentazione. La combinazione non risolve il limite.

Ai tagli di entropia e combinato, tutti gli organismi mantenuti sono
ancora falsi positivi. Q3 non documenta la copertura dei robot: non
possiamo estendere a quel gruppo le conclusioni sui pixel trattenuti.
Non sono state misurate ECE o Brier, quindi questa analisi non quantifica
la calibrazione probabilistica. Non invertiamo gli indicatori né scegliamo
nuove soglie dopo aver osservato Lokrum.

## Consegna a Emilio e ripetizione del controllo

Tutti i nuovi materiali sono piccoli file versionabili: questa nota,
due CSV, il JSON di verifica e lo script. Non serve un nuovo ZIP o una
sessione Colab. Dopo il commit condividere con Emilio il relativo hash
e il collegamento a questa nota. Dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe scripts/analyze_final_results.py
```

Lo script usa soltanto la libreria standard e rigenera i file in
`Documenti/evidenze/daniel/giorno-13/`. L'esito atteso è `PASSED`.
Il JSON registra commit di partenza, versione Python, impronte degli ingressi
e dei CSV prodotti. Data e commit del ricontrollo possono cambiare;
i due CSV devono restare identici a parità di ingressi e script.

Emilio deve integrare la propria discussione di organismi, robot,
dimensioni, telecamere e limiti delle annotazioni. Poi concordiamo
conclusioni e limiti del giorno 13. Le attività di relazione e verifica
incrociata completa del giorno 14 restano distinte da questo controllo.

Aggiornamento dopo la consegna di Emilio e la conferma esplicita di Daniel:
la [verifica congiunta del giorno 13](giorno-13-verifica-congiunta.md)
è completata. Le indicazioni precedenti sui passi ancora aperti descrivono
lo stato iniziale di questa nota.
