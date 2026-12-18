# Giorno 14 di Emilio — bozza e prova incrociata del notebook

Ho scritto le sezioni dati, valutazione ed errori e le ho integrate con il metodo e gli esperimenti di Daniel in una bozza Markdown unica. La bozza include il confronto A/B, le due viste e la media C, Q3, la galleria e i limiti concordati il Giorno 13. L'impaginazione finale di 6–8 pagine è prevista al Giorno 15. [Bozza della relazione](../../relazione-bozza.md) · [Metodo di Daniel](../daniel/giorno-14-metodo-ed-esperimenti.md) · [Conclusioni concordate](../daniel/giorno-13-verifica-congiunta.md).

## Prova del 18 dicembre 2026

Sono partito dalle due parti di `avvio-lokrum-ABC.zip` condivise in Git. Ho ricomposto lo ZIP, verificato lo SHA-256 e usato la funzione di estrazione del notebook con i due file previsti per l'upload. La funzione ha verificato il CRC e i 633 file della ricevuta. Il notebook incluso nel pacchetto coincide con quello del repository. Ho eseguito tutte e sei le celle di codice in un kernel Jupyter nuovo, su CPU Windows, con una cartella di lavoro nuova alimentata dallo ZIP. Gli ingressi erano i 100 JPEG e i relativi metadati. [Notebook](../../../notebooks/seaclear_lokrum.ipynb) · [Rapporto della prova](giorno-14-notebook-verifica.json).

| Controllo | Esito |
| --- | --- |
| Confronto con il riferimento scientifico | 500 mappe NPY e 500 maschere PNG identiche byte per byte. Scarto massimo delle probabilità pari a 0 e zero pixel con classe cambiata. |
| Salvataggio persistente locale | Verificate le impronte di 1.652 file e lo SHA-256 e il CRC dello ZIP. Ripristinati e confrontati 643 file di codice, pesi, ingressi e riferimenti. |
| Ricalcolo dalle nuove predizioni | Riprodotti i sei CSV e la galleria del Giorno 12. Il rapporto del valutatore coincide nei risultati e riporta il nuovo hash di provenienza dell'inferenza. |
| Budget sperimentale | Zero passi di ottimizzazione. Una riproduzione da checkpoint congelati, con budget di addestramento 5/6. |

La prova di Emilio ha usato il ramo Jupyter locale. Il salvataggio e il montaggio Drive in Colab sono coperti dalla sessione CPU già eseguita da Daniel. I file grandi della nuova prova locale restano in `outputs/giorno-14-emilio-notebook/` e `outputs/giorno-14-emilio-metriche/`. [Prova CPU Colab di Daniel](../daniel/giorno-11-lokrum-colab-esito.md) · [Metriche ufficiali](giorno-12-risultati-lokrum.md).

## Istruzioni per riprodurre la consegna

1. Dalla radice del repository, ricomporre i due file da usare con il notebook. Il comando verifica le parti e l'archivio finale. Il checksum è già versionato accanto alle parti.

   ```powershell
   python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
   ```

2. Aprire `notebooks/seaclear_lokrum.ipynb` in un runtime Colab nuovo. Lasciare `DEVICE_REQUEST = "cpu"` e `PREVIOUS_SESSION_PATH` vuoto, avviare tutte le celle e fornire `outputs/colab/avvio-lokrum-ABC.zip` insieme a `avvio-lokrum-ABC.zip.sha256`. Il notebook chiede di montare Drive e riporta la cartella persistente. Il confronto atteso termina con `PASSED`.
3. Per ricalcolare la qualità usare il valutatore con `--predictions` rivolto alle predizioni salvate e il pacchetto di riferimento Lokrum del Giorno 11. Il notebook di inferenza riceve soltanto i RGB. Il valutatore riceve anche i target. [Istruzioni del valutatore](giorno-12-preparazione.md#valutazione-su-lokrum) · [Preparazione delle maschere](giorno-11-slano-e-apertura-lokrum.md).

## Checklist di riproducibilità per la revisione congiunta

- [x] Manifest, politica di validità, checkpoint e soglie corrispondono alla campagna congelata.
- [x] Il pacchetto condiviso permette l'inferenza in un kernel nuovo e il ripristino degli ingressi salvati.
- [x] Le metriche si ricalcolano dalle predizioni salvate e dai target verificati. I sei CSV e la galleria coincidono con la consegna ufficiale.
- [x] Nella bozza sono riportati domanda, dati, metodo, confronto primario, errori, limiti, fonti e licenza.
- [x] Conferma di Emilio sulla bozza e sulla checklist, registrata il 18 dicembre 2026.
- [x] Conferma di Daniel sulla stessa bozza e checklist, registrata il 18 dicembre 2026 dopo la revisione tecnica.

Daniel ha approvato esplicitamente nella conversazione: «Approvo la bozza
e la checklist per Daniel». La bozza approvata è quella del commit
`ae29c19`, con SHA-256 dopo conversione CRLF→LF
`64f5c47ec6deedb385ed2dec85f8884da75b5f1f9a0947bdb10736c63aa30dab`.
[Revisione e controlli di Daniel](../daniel/giorno-14-revisione-consegna-emilio.md).
Emilio ha confermato sullo stesso commit: «Approvo la bozza e la checklist per Emilio».
[Verifica congiunta del Giorno 14](giorno-14-verifica-congiunta.md).
