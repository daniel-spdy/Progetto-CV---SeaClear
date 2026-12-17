# Giorno 14 di Daniel — ricalcolo, pesi e persistenza

Incremento del 17 dicembre 2026, base Git
`657e298926f374609b0728c63423da874b4c7846`.
Le tre attività individuali di Daniel sono completate. Sono disponibili
il [testo di metodo ed esperimenti](giorno-14-metodo-ed-esperimenti.md),
il [ricalcolo Slano](giorno-14/ricalcolo-slano.json) e la
[verifica della consegna](giorno-14/verifica.json).

## Verifiche svolte

Il ricalcolo usa direttamente le funzioni di valutazione di Emilio,
richiamate da `evaluate_slano_replay.py`. Legge i target verificati del
pacchetto di sviluppo e le predizioni già salvate dei 50 Slano, rimuove
il padding, riproietta le probabilità e applica le cinque soglie congelate.
Riproduce i conteggi e le metriche per immagine e globali delle consegne
originali, compresi i gruppi negativi. Riproduce inoltre le fasce su Bistrina
e le tabelle per dominio e dimensione disponibili nelle consegne B e C.
Non legge i target di Lokrum e non esegue il modello.

Il controllo della consegna verifica:

- gli otto hash degli artefatti finali di Emilio e i 28 file congelati;
- 45 frame con soli positivi validi, 6 con soli negativi e 49 misti;
- i supporti bio e robot per telecamera riportati da Emilio;
- le sei parti Git dei due archivi Colab, i loro hash individuali, la
  concatenazione virtuale e la corrispondenza con gli ZIP originali;
- CRC e 633 hash della ricevuta di avvio in ciascun archivio;
- tutti i 1.652 hash della sessione persistente scaricata da Colab;
- i tre checkpoint migliori, con gli stessi SHA-256 del protocollo,
  presenti sia nell'avvio sia nella sessione persistente.

Il controllo legge i byte dei checkpoint senza deserializzarli. Gli
archivi originali rimangono in `outputs/colab/`, ricomponibili dalle parti
già condivise in Git. Questo conferma l'accesso agli asset locali e
condivisibili; non è stato effettuato un nuovo montaggio di Drive né una
nuova prova di accesso dall'account di Emilio. Il salvataggio reale Drive
e il replay Colab restano attestati dalla
[precedente sessione verificata](giorno-11-lokrum-colab-esito.md).

## Ripetizione da parte di Emilio

Dopo il commit condividere il relativo hash e questa nota. Non serve
un nuovo ZIP: il testo e i due rapporti sono versionati direttamente.
Servono l'ambiente CPU del progetto con pycocotools, il pacchetto di
sviluppo verificato e le predizioni del replay completo Slano.
Il percorso Slano locale di Daniel è quello del comando seguente;
Emilio può indicare la propria cartella equivalente con `bundle/` e
`predictions/`. Non usare la sessione Lokrum al suo posto.

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_slano_replay.py --workspace outputs/slano50-20261217T095327Z-1ba69625 --data-root outputs/sviluppo-ricevuto --output outputs/giorno-14-slano-ricalcolo
```

La destinazione deve essere nuova. Per ripetere sullo stesso computer,
usare per esempio `outputs/giorno-14-slano-ricalcolo-02` e passare il
relativo `report.json` al comando di controllo tramite `--metrics-report`.
Per ottenere i due ZIP Colab da un clone, se assenti:

```powershell
python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
python scripts/colab_archive_parts.py restore outputs/colab/lokrum-replay-20261217T132412Z-d0769a5b.zip.parts.json
```

Poi eseguire il controllo:

```powershell
.\.venv\Scripts\python.exe scripts/check_day14_delivery.py --metrics-report outputs/giorno-14-slano-ricalcolo/report.json
```

L'esito atteso è `PASSED`. Il controllo conserva una copia esatta del
rapporto del ricalcolo e salva versione Python, dipendenze, commit di
partenza, impronte degli script e degli archivi. I risultati intermedi
completi rimangono in `outputs/giorno-14-slano-ricalcolo/`; il rapporto
condiviso contiene tutti i risultati globali, per gruppo e per fascia.

## Passaggio successivo

Emilio deve scrivere dati, valutazione ed errori per la relazione e
provare il notebook di Daniel seguendo le istruzioni di consegna.
Poi integriamo i testi e completiamo insieme la checklist di
riproducibilità. La relativa voce del giorno 14 resta aperta.
Nessun nuovo addestramento o inferenza: budget sempre 5/6.
