# Revisione di Daniel della consegna del giorno 14 di Emilio

Revisione del 18 dicembre 2026 sul commit
`ae29c19f59442d25dca8f4de1d80ec81cf5725ee`. Il repository era pulito
all'avvio. Emilio ha integrato la [bozza della relazione](../../relazione-bozza.md)
e documentato la [prova incrociata del notebook](../emilio/giorno-14-prova-notebook.md).

## Contributo ricevuto

La bozza integra dati, annotazioni, metodo ed esperimenti, valutazione,
risultati A/B/C, errori, incertezza, limiti e riferimenti. Mantiene le
conclusioni concordate al giorno 13 e contiene la galleria ufficiale.
È ancora una bozza Markdown: il requisito di 6–8 pagine sarà verificato
sul documento impaginato del giorno 15.

Il rapporto di Emilio attesta tutte le sei celle eseguite in un nuovo
kernel Jupyter CPU Windows, partendo dal pacchetto condiviso. Riporta
500 NPY e 500 PNG identici, zero scarto massimo e zero pixel di classe
diversa, 1.652 file persistenti verificati e 643 ingressi ripristinati.
Il ricalcolo sulle nuove predizioni riproduce i sei CSV e la galleria
ufficiali, aggiornando soltanto la provenienza del rapporto di inferenza.
Questa prova è locale; la prova reale Colab è quella già svolta da Daniel.

## Controlli di Daniel

Il [rapporto della revisione](giorno-14-revisione-consegna-emilio.json)
registra versione Python, commit e impronte degli ingressi. Il controllo:

- confronta le sei righe della tabella principale della bozza con i CSV
  Slano e Lokrum, incluse precisione, richiamo e quote FP per gruppo;
- confronta i sette hash dei risultati dichiarati da Emilio con gli
  artefatti ufficiali e le impronte del giorno 12;
- verifica l'hash del notebook sorgente e la sua identità con quello
  incluso nel pacchetto di avvio, oltre alla sintassi delle sei celle;
- controlla i collegamenti locali di bozza, README e nota della prova;
- verifica la coerenza del rapporto di Emilio con una riproduzione CPU
  esatta, senza addestramenti aggiuntivi.

La lettura tecnica della bozza conferma configurazione, soglie, tempi,
conclusioni e limiti già discussi nelle due note del giorno 13. Non sono
emerse modifiche scientifiche necessarie. Il README contiene soltanto
collegamenti ai nuovi documenti.

Non è stata rieseguita l'inferenza di Emilio né acquisito il suo nuovo
ZIP locale: l'esecuzione nel kernel è attestata dal suo rapporto e dalle
impronte dichiarate. I file grandi rimangono nella sua copia; il pacchetto
di avvio già condiviso e i riferimenti ufficiali rimangono disponibili.
Non serve un altro training o una nuova prova Colab per questa revisione.

Per ripetere il controllo, con l'avvio Colab originale presente o
ricomposto dalle parti Git:

```powershell
.\.venv\Scripts\python.exe scripts/check_final_documents.py
```

L'esito atteso è `PASSED`. Il controllo usa la libreria standard e
aggiorna il JSON accanto a questa nota. Non modifica bozza, notebook,
configurazioni o risultati ufficiali.

## Conferme ancora da raccogliere

Daniel ha confermato esplicitamente il 18 dicembre 2026: «Approvo la bozza
e la checklist per Daniel». L'approvazione riguarda la bozza del commit
`ae29c19`, con SHA-256 CRLF→LF
`64f5c47ec6deedb385ed2dec85f8884da75b5f1f9a0947bdb10736c63aa30dab`.
La sua voce nella checklist comune è aggiornata. La conferma personale di
Emilio resta a lui e rimane aperta; non viene dedotta dall'esito della prova.
La verifica congiunta del giorno 14 resta aperta fino alla sua conferma.

Dopo la chiusura, il giorno 15 comprende relazione impaginata e figure
di Emilio, chiusura di notebook e indice README, note individuali e demo
congiunta. La prova della demo e il numero di pagine non sono ancora
certificati. Nessun nuovo addestramento o inferenza, budget invariato 5/6.

Aggiornamento dopo il commit `88456b7`: Emilio ha registrato la propria
conferma personale nel [verbale congiunto](../emilio/giorno-14-verifica-congiunta.md).
Il giorno 14 è chiuso. Relazione e note sono ora impaginate e
[verificate da Daniel](giorno-15-revisione-emilio.md); restano demo e
controllo della consegna completa.
