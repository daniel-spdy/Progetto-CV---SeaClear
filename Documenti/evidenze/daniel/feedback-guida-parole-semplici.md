# Feedback di Daniel sulla guida «SeaClear in parole semplici»

Verifica del 19 dicembre 2026 sulla guida del commit `6f34cde`.
Esito: **i passaggi tecnici verificati funzionano** e la spiegazione
scientifica è coerente con risultati e protocollo. Le prove sono
registrate nel [rapporto del collaudo](verifica-guida-parole-semplici.json).

## Come è stato verificato il percorso del lettore

È stata preparata una copia isolata di 353 file tracciati, esportati da
Git: sorgenti, documenti, configurazioni e soltanto i tre pacchetti
richiesti dalla guida. Non è stato copiato l'ambiente locale di training
né sono state usate le vecchie cartelle delle predizioni per il ricalcolo.
La copia non è un secondo clone Git: è un'esportazione dei materiali
versionati necessari ai percorsi descritti.

Gli ZIP di avvio e predizioni sono stati ricomposti dalle parti condivise.
La ricevuta delle predizioni contiene 1.042 file; quella del pacchetto
dei target 605. Integrità e impronte sono state controllate prima delle
estrazioni in cartelle nuove.

## Esiti

| Passaggio della guida | Esito effettivo |
| --- | --- |
| Aprire relazione e note dalla consegna | PDF leggibili, rispettivamente sei pagine e una pagina; byte identici ai file del repository. |
| Aprire galleria e figura del rischio | Immagini integre e apribili dalla copia isolata. |
| Preparare l'ambiente dati | Nuovo ambiente Python 3.13.14 con i soli NumPy 2.5.4, Pillow 13.0.0 e pycocotools 2.0.11. `pip check` superato; PyTorch assente. |
| Ricalcolare il voto come indicato | Comando della guida completato sui 100 Lokrum usando target e predizioni estratti dagli ZIP. |
| Confrontare i risultati | Cinque CSV e galleria coincidono dopo normalizzazione dei terminatori. Restano soltanto i tre arrotondamenti AP e il metadato CRLF/LF già documentati. |
| Caricare il pacchetto del notebook | Usata la funzione di importazione del notebook su ZIP e SHA ricomposti, verificando ricevuta e contenuti. |
| Eseguire il notebook | Tutte le sei celle eseguite in un nuovo kernel Jupyter locale CPU; 100 immagini, cinque metodi, 500 confronti esatti. |
| Verificare probabilità e maschere | 500 mappe NPY e 500 PNG identici ai riferimenti scientifici. |
| Salvare i risultati | 1.652 file persistenti verificati e archivio locale con checksum prodotto dal notebook. |

Il notebook usa l'ambiente CPU del progetto già predisposto, con un kernel
nuovo. Soltanto l'ambiente dati è stato creato da zero in questo collaudo.
Il ricalcolo non richiede PyTorch, mentre la riproduzione delle predizioni
lo richiede. Le due procedure sono correttamente distinte nella guida.

## Feedback sul testo e piccola correzione applicata

La guida spiega correttamente perché il lieve vantaggio di IoU di B
coincide con tutto-rifiuto, perché il supporto valido conta e perché
checkpoint all'epoca 1 non significa training di una sola epoca.
Anche i limiti di C e Q3 sono presentati senza trasformarli in benefici.

Il percorso `outputs/giorno-14-emilio-notebook/notebook-eseguito.ipynb`
è locale alla copia di Emilio. Nella copia di Daniel non è presente.
È stato quindi aggiunto il percorso già disponibile per Daniel,
`outputs/giorno-11-lokrum-notebook/notebook-eseguito.ipynb`, chiarendo
che le copie eseguite non arrivano con Git. È una precisazione operativa,
senza cambiare notebook, pesi o formati condivisi.

È ora disponibile anche il nuovo notebook completo di questo collaudo:
`outputs/verifica-guida-daniel-20261219/notebook-eseguito.ipynb`.
Si può aprire per vedere le celle con gli output reali prima della demo.
È un artefatto locale; non sostituisce il sorgente condiviso in `notebooks/`.

## Limiti della verifica e attività umane ancora aperte

Non è stato effettuato un nuovo accesso al servizio Google Colab o
montato Drive: il notebook è stato eseguito nel suo ramo Jupyter locale.
I passaggi di account, upload e Drive restano coperti dalle precedenti
prove Colab registrate, non da una nuova prova cloud in questa sessione.
Non è stata simulata o certificata la demo con entrambi gli studenti.

Sono stati verificati presenza e accessibilità tecnica dei materiali
nella copia isolata, non i permessi di un account del professore.
Restano quindi aperti il controllo effettivo dell'accesso del destinatario
e la prova congiunta cronometrata sul computer della presentazione.
La durata della demo non si deduce dal tempo dell'inferenza.

## Messaggio pronto per Emilio

> Ho seguito la guida nella copia di Daniel e verificato i percorsi tecnici.
> Ambiente dati nuovo, ricomposizione ZIP e ricalcolo dei 100 Lokrum funzionano.
> Ho eseguito anche tutte le sei celle in un kernel CPU locale nuovo:
> 500 NPY e 500 PNG identici, 1.652 file persistenti verificati.
> Ho aggiunto il percorso del notebook eseguito di Daniel, perché quello
> indicato per Emilio è locale alla sua copia. Il resto della spiegazione
> è coerente con i risultati. Non ho fatto un nuovo avvio Colab né la demo
> insieme: restano la prova congiunta e l'accesso del destinatario.

Nessun nuovo addestramento o modifica alle scelte congelate. È una
riproduzione della stessa campagna; budget di addestramento invariato 5/6.
