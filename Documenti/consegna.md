# SeaClear — avvio e materiali di consegna

Questa guida raccoglie i percorsi attuali per esaminare e riprodurre
la campagna. Le istruzioni storiche e i risultati restano nelle evidenze.
La relazione e le note sono impaginate. La prova congiunta della demo
e il controllo finale della consegna devono ancora essere registrati.

## Materiali da aprire

| Materiale | Percorso |
| --- | --- |
| Relazione finale | [PDF impaginato in LaTeX](../output/pdf/relazione-seaclear.pdf) · [sorgente LaTeX](relazione-seaclear.tex) |
| Protocollo effettivo | [Configurazione congelata](../configs/final_protocol.json) |
| Avvio e riproduzione completi | [Guida comune](evidenze/guida-avvio.md) |
| Notebook della campagna finale | [seaclear_lokrum.ipynb](../notebooks/seaclear_lokrum.ipynb) |
| Risultati finali e galleria | [Valutazione Lokrum](evidenze/emilio/giorno-12-risultati-lokrum.md) |
| Prova incrociata | [Notebook provato da Emilio](evidenze/emilio/giorno-14-prova-notebook.md) |
| Contributi individuali | [Note impaginate](../output/pdf/seaclear-note-individuali.pdf) · [Emilio](evidenze/emilio/nota-individuale.md) · [Daniel](evidenze/daniel/nota-individuale.md) |
| Presentazione | [Scaletta della demo](demo.md) · [Traccia orale di Emilio](evidenze/emilio/giorno-15-prova-orale.md) |
| Verifiche e rigenerazione dei PDF | [Verifica congiunta del Giorno 14](evidenze/emilio/giorno-14-verifica-congiunta.md) · [Impaginazione e figure](evidenze/emilio/giorno-15-chiusura.md) |
| Stato e responsabilità | [Piano operativo](piano-operativo.md) |

Per l'invio usare `output/pdf/relazione-seaclear.pdf`: la versione attuale
conta otto pagine totali, con copertina, indice/sommario e sei pagine numerate
di contenuto. `output/pdf/seaclear-relazione.pdf` conserva la precedente
versione ed è un riferimento storico delle verifiche. La
[guida illustrata di 33 pagine](../output/pdf/seaclear-guida-esame.pdf)
serve al ripasso e alla proiezione delle tavole; è separata dalla relazione
di 6–8 pagine richiesta per la consegna.

## Compilazione della relazione

Dalla radice del repository, con Tectonic installato, eseguire il comando
seguente per aggiornare il PDF LaTeX. La galleria e il grafico sono già
presenti nelle rispettive cartelle del progetto.

```powershell
tectonic --outdir output/pdf Documenti/relazione-seaclear.tex
```

La [bozza Markdown approvata](relazione-bozza.md) resta disponibile per
ricostruire il percorso di revisione.

## Riproduzione dell'inferenza in Colab

Da un clone con tutte le parti Git, ricomporre il pacchetto con Python
senza dipendenze aggiuntive, dalla radice del repository:

```powershell
python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
```

Il comando verifica gli hash e ricostruisce lo ZIP originale. Aprire
`notebooks/seaclear_lokrum.ipynb` in Colab, lasciare dispositivo `cpu`
e `PREVIOUS_SESSION_PATH` vuoto, poi eseguire le celle nell'ordine.
Caricare insieme `outputs/colab/avvio-lokrum-ABC.zip` e
`outputs/colab/avvio-lokrum-ABC.zip.sha256`. Il pacchetto contiene i
tre checkpoint migliori, codice, RGB, configurazioni e riferimenti
numerici della prima inferenza. Non contiene target per l'inferenza.

Seguire le celle per dipendenze e dispositivo effettivo. Il notebook
salva cartella, ZIP e impronte su Drive. L'esito atteso è `PASSED`
per 100 immagini e 500 confronti, con zero aggiornamenti. Il riferimento
scientifico resta la prima inferenza CPU locale; la tolleranza
numerica delle prove fra runtime diversi è già fissata a 10⁻⁴.
[Esecuzioni locali e Colab verificate](evidenze/daniel/giorno-11-lokrum-colab-esito.md).

Per rileggere una sessione persistente, impostare `PREVIOUS_SESSION_PATH`
nella cella di configurazione con la cartella Drive della propria sessione
e seguire il percorso di ripresa del notebook. Conservare il suo ID e
le impronte riportate. Il nuovo montaggio e l'accesso a Drive dipendono
dall'account di chi ripete la prova.

## Metriche senza addestramento

Inferenza e valutazione hanno ingressi distinti. Per ricalcolare i
risultati servono predizioni salvate e pacchetto di riferimento Lokrum
verificato da Emilio. Lo ZIP di avvio per inferenza non sostituisce
il pacchetto dei target. I file `pacchetto-lokrum-valutazione.zip` e
il suo `.sha256` sono ora condivisi in Git nella cartella
`outputs/p12-cpu-v1-final-v1-lokrum/`, dal commit `7b404ff`.
Daniel ha verificato ricezione e ricalcolo completo dalle predizioni.
[Esito e comandi di riproduzione](evidenze/daniel/giorno-15-ricezione-valutazione.md).
[Impronte del riferimento](evidenze/emilio/giorno-11-maschere-lokrum.json).

La [procedura del valutatore](evidenze/emilio/giorno-12-preparazione.md#valutazione-su-lokrum)
indica ambiente dati e comandi di ricalcolo. Usare percorsi effettivi
e una destinazione nuova dentro `outputs/`. I risultati ufficiali da
confrontare sono sei CSV, galleria e rapporto nella cartella
`Documenti/evidenze/emilio/giorno-12-lokrum/`. La provenienza del nuovo
rapporto di inferenza può cambiare; conteggi, metriche e scelte congelate
devono restare coerenti.

## Verifiche disponibili

Il controllo di documenti e notebook non esegue inferenza:

```powershell
.\.venv\Scripts\python.exe scripts/check_final_documents.py --output Documenti/evidenze/daniel/giorno-15-verifica-consegna.json
```

Usa solo la libreria standard e richiede lo ZIP di avvio già ricomposto.
Per il controllo completo di pesi, ricevute e persistenza è disponibile
la [verifica del giorno 14](evidenze/daniel/giorno-14-verifiche-e-consegna.md).
Il controllo automatico non certifica approvazioni personali, durata
della demo o impaginazione delle note e della relazione.

## Materiali di grandi dimensioni e licenze

Gli ZIP Colab completi rimangono in `outputs/colab/`; Git condivide parti,
manifest `.parts.json` e SHA. Non occorre caricare nuovamente pesi o
dataset per questo incremento. Il pacchetto di valutazione va condiviso
con le istruzioni e le attribuzioni pertinenti prima della consegna.
Fonte e licenza del dataset e dei pesi sono documentate nella
[scheda dati](scheda-dati.md), nel
[metodo](evidenze/daniel/giorno-14-metodo-ed-esperimenti.md) e nelle
consegne originali. Il README rimane un indice, senza duplicare i risultati.
