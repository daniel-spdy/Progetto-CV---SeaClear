# Revisione di Emilio e blocco delle scelte

Revisionato il commit di Emilio `9cbfd9a`, successivo alla consegna Daniel
`4d1a937`. Repository inizialmente pulito. Nessuna modifica di Emilio ai
trainer, ai checkpoint o ai formati condivisi; aggiunti analisi Q3, tabelle
Slano, verbale proposto e relative impronte. README contiene soltanto nuovi
collegamenti, coerentemente con la convenzione del progetto.

## Verifiche nella copia di Daniel

Confermati 24 hash di sorgenti/configurazioni del verbale, tre impronte di
evidenze e gli archivi originali A/B/C. Il nuovo controllo include anche
requisiti e proprio sorgente: 28 file nel blocco finale. Verificati i tre
migliori e le soglie effettive nei rapporti delle consegne, con tutte le
ricevute degli archivi. I fine riga Windows/Unix sono normalizzati solo
per sorgenti e configurazioni; archivi e manifest restano vincolati ai byte.

Ripetuto lo script di Emilio sui 50 frame Slano, usando la consegna C
verificata, il replay CPU finale già disponibile e le metriche locali.
Curva CSV e figura coincidono byte per byte; soglie Q3 esatte. Solo le tre
average precision differiscono di meno di `1e-16`; tolleranza del controllo
`1e-12`. Le formule sono state controllate anche su entropia agli estremi,
pari merito e ordinamento perfetto. Nessuna modifica ai moduli di Emilio.

L'entropia resta il migliore indicatore descrittivo su Slano, ma all'80%
circa di copertura mantiene il 20,84% dei bio, tutti classificati come rifiuto.
Questo limite e lo sbilanciamento del supporto restano da riportare.
Il replay usato qui era già stato prodotto: questa revisione non equivale
alla nuova inferenza da copia pulita del giorno 11.

Dipendenza mancante nella copia Daniel: `matplotlib==3.11.2`. Aggiunto
`requirements-analysis.txt`, separato dall'ambiente delle corse. Installazione
riuscita e `pip check` superato. Versioni effettive incluse nel pacchetto.

[Verifica dell'allineamento](giorno-10-allineamento-emilio.json) ·
[Controllo del blocco](giorno-10-blocco-finale-verifica.json).

## Decisioni approvate

Daniel ha approvato esplicitamente nella conversazione il perimetro proposto
da Emilio. Il blocco è in [configs/final_protocol.json](../../../configs/final_protocol.json),
SHA-256 dopo conversione CRLF→LF:
`e1fd846743f664662ae5c3cd06a1bb2634d691fda7230fff0ae21c97959e4830`.

- A RAW e B Enhanced come confronto primario P12.
- C RAW, C Enhanced e C media come confronto secondario, stessi pesi consegnati.
- Q3 su maschera C-MEAN 0,45 fissa: entropia, disaccordo, combinato 50/50
  e casuale atteso. Tagli già ricavati su Slano, senza nuova calibrazione:
  0,7675461173057556 / 0,11211085319519043 / 0,4490133821964264.
- Riferimento scientifico CPU. Colab resta una prova di portabilità e ripresa;
  non sostituisce il profilo dei confronti ufficiali.
- Gate, fusione adattiva, stress test e interfaccia esclusi dal confronto finale.

Il gate non richiede una nuova implementazione: la relativa voce del giorno
10 è chiusa come non applicabile, secondo il perimetro approvato.
Checkpoint, epoche, cinque soglie, dati, fasce e regole metriche coincidono
con la proposta di Emilio e sono verificati dal nuovo comando:

```powershell
.\.venv\Scripts\python.exe scripts/verify_freeze.py --output outputs/verifica-blocco-nuova.json
```

Il controllo rifiuta una soglia modificata e non apre immagini di Lokrum.
Verificare il blocco non autorizza il test.

## Consegna e prossimi passaggi

`outputs/consegna-emilio-day10-congelamento.zip` e `.zip.sha256` contengono
configurazione, verificatore, nuova dipendenza, esiti di Daniel, ricalcolo Q3,
curva, figura e versioni. Il commit di questi file è ancora da effettuare.
Il campo `approved_delivery_commit` resta nullo fino alla registrazione del
commit effettivo; non viene sostituito con una previsione del suo hash.

Prima di Lokrum restano:

1. Commit e condivisione del blocco approvato con Emilio.
2. Nuova inferenza completa sui 50 Slano dal notebook e dai pesi, da copia
   pulita, e verifica incrociata delle metriche di Emilio.
3. Registrazione del commit definitivo e dell'accesso alla campagna di test.

Questa consegna non apre Lokrum, non avvia nuovi addestramenti e non estende
il notebook da quattro a cinquanta immagini: quel passaggio è il successivo
incremento del giorno 11. Budget invariato a 5/6.

Per ripetere il ricalcolo Q3, estrarre la consegna C verificata in una cartella
nuova, predisporre replay e valutazione come nella nota di Emilio e usare:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
.\.venv\Scripts\python.exe scripts/review_day9_reliability.py --data-root outputs/sviluppo-ricevuto --received outputs/giorno-10-revisione-daniel/C-ricevuta --replay outputs/C-shared-p12-cpu-v1-seed42-inferenza-finale --evaluation outputs/C-shared-p12-cpu-v1-seed42-valutazione-finale --output outputs/ricalcolo-Q3-nuovo
```
