# Riproduzione Lokrum in Colab — verifica completata

Sessione `lokrum-replay-20261217T132412Z-d0769a5b`, completata il
17 dicembre 2026 alle 13:37:50 UTC. Dispositivo effettivo CPU, GPU non usata.
PyTorch `2.14.1+cpu`, torchvision `0.29.1+cpu`, NumPy `2.4.6`, Pillow `13.0.0`
e OpenCV headless `4.13.0.92`. Sono versioni diverse dal riferimento locale;
il confronto numerico usa la tolleranza assoluta già fissata `1e-4`.

| Modello | Secondi nel runtime Colab |
|---|---:|
| A RAW | 14,398981 |
| B Enhanced | 50,518379 |
| C condiviso | 66,447977 |

Tempi di questa esecuzione, separati dalle misure della prima inferenza
scientifica locale. Nessun aggiornamento o nuovo addestramento. È una
riproduzione della stessa campagna e delle stesse scelte congelate.

## Verifica indipendente

Ricevuti ZIP e SHA in `outputs/colab/`: archivio di 255.034.760 byte,
SHA-256 `3f9939d60bfbdaa2e37f20f214578ec21cbb2506444b461b010d430c21d7e234`.
Controllati CRC e tutti i 1.652 file della ricevuta. Il file aggiuntivo
rispetto ai 1.651 della sessione locale è `receipt.json` del pacchetto di
avvio caricato. Nessun risultato è mancante.

Ricalcolati tutti i 500 confronti, verificando riferimenti contro la prima
inferenza CPU locale, tre checkpoint, protocollo, sorgenti, ID, RGB, forme,
maschere e media C float32 esatta prima della riproiezione.
Massima differenza assoluta `8.702278137207031e-06`, sotto il limite `1e-4`.

| Uscita | Pixel con classe diversa | Immagini interessate |
|---|---:|---:|
| A RAW | 3 | 1 |
| B Enhanced | 0 | 0 |
| C RAW | 4 | 3 |
| C Enhanced | 0 | 0 |
| C media | 4 | 4 |

Tutti gli 11 cambi sono nella banda numerica ammessa intorno alla rispettiva
soglia. Gli effetti sul supporto valido e sulle metriche non sono stati
calcolati da Daniel: riferimenti e valutazione di Lokrum restano a Emilio.
Le coordinate complete sono nel [rapporto verificato](giorno-11-lokrum-colab-verifica.json).
Le considerazioni sui pixel validi del precedente replay Slano non vengono
trasferite a queste immagini di test.

Il riferimento ufficiale e la consegna `outputs/consegna-emilio-lokrum.zip`
restano la prima inferenza CPU locale, senza sovrascritture. Le ricevute
con flag Colab falso dei pacchetti preparati prima di questa prova descrivono
quell'istante di confezionamento; l'esito reale aggiornato è documentato qui.

## Archivio integrale condiviso

Lo ZIP originale rimane localmente e su Drive. Git condivide nella stessa
cartella quattro parti, da 80.000.000 / 80.000.000 / 80.000.000 / 15.034.760
byte, il manifest `.zip.parts.json` e lo SHA originale. La concatenazione
in memoria è stata verificata contro la medesima impronta, senza creare
un'altra copia temporanea da 255 MB.
[Verifica del trasporto](giorno-11-lokrum-colab-parti.json).

Dopo il pull, Emilio ricompone lo stesso archivio con la libreria standard:

```powershell
python scripts/colab_archive_parts.py restore outputs/colab/lokrum-replay-20261217T132412Z-d0769a5b.zip.parts.json
```

Per ripetere il controllo indipendente, con l'export ufficiale locale già
presente nella cartella indicata dalla guida:

```powershell
.\.venv\Scripts\python.exe scripts/verify_colab_campaign.py --archive outputs/colab/lokrum-replay-20261217T132412Z-d0769a5b.zip --output outputs/verifica-colab-lokrum-nuova.json
```

Il verificatore legge esclusivamente archivio e predizioni ufficiali, senza
eseguire codice presente nello ZIP o aprire annotazioni e maschere target.

## Passaggio successivo

Le prove di Daniel su locale e Colab sono completate. Non serve un'altra
inferenza per questo incremento. Condividere commit, consegna ufficiale e
parti Colab con Emilio, che può procedere alla valutazione congelata e alla
revisione dei casi. I risultati Colab sono una verifica di portabilità e
restano separati dalla tabella scientifica ufficiale.

Aggiornamento dopo la consegna di Emilio del giorno 12: il suo
[ricontrollo con le maschere valide](../emilio/giorno-12-lokrum/replay-colab.json)
conferma che tutti gli 11 pixel diversi sono ignorati. I conteggi e le
metriche sul supporto valido coincidono con il riferimento ufficiale.
Questa conferma successiva integra la verifica di portabilità di Daniel.
