# Giorno 15 di Daniel — materiali individuali e preparazione della demo

Incremento del 18 dicembre 2026, dalla base `ae29c19`. Completata la
prima attività individuale di Daniel del giorno 15: notebook confermato,
indice README aggiornato e nota individuale predisposta. La prova della
demo con Emilio rimane aperta.

## Materiali pronti

- [Nota individuale di Daniel](nota-individuale.md): circa 260 parole,
  con contributi coerenti con responsabilità ed evidenze salvate.
- [Guida di consegna](../../consegna.md): punto di ingresso per notebook,
  pesi, ricomposizione degli ZIP, inferenza, metriche e materiali finali.
- [Scaletta della demo](../../demo.md): sette intervalli contigui per
  180 secondi previsti, traccia parlata e domande da preparare entrambi.
- [README](../../../README.md): indice dei materiali, senza duplicare
  risultati o istruzioni sperimentali.

Il notebook sorgente è identico a quello provato da Emilio e a quello
nel pacchetto di avvio. Non sono state modificate celle, dipendenze,
pesi o scelte congelate e non è stata eseguita una nuova inferenza.

## Verifica

Il [controllo del giorno 15](giorno-15-verifica-consegna.json) verifica
tabella principale della relazione, hash dei risultati, notebook e
collegamenti dei documenti finali. Registra inoltre lunghezza indicativa
della nota individuale e continuità degli intervalli della demo.

```powershell
.\.venv\Scripts\python.exe scripts/check_final_documents.py --output Documenti/evidenze/daniel/giorno-15-verifica-consegna.json
```

Il controllo è passato. I precedenti rapporti restano conservati come
evidenze delle rispettive prove. La lunghezza testuale non certifica
la mezza pagina impaginata, così come i 180 secondi della scaletta non
certificano una prova realmente svolta. Questi aspetti restano nella
verifica congiunta finale.

## Passaggio di mano e attività ancora aperte

Condividere con Emilio il commit di questo incremento e i collegamenti
alla guida, alla nota e alla demo. Tutti i nuovi materiali sono piccoli
file versionabili; i pesi e gli archivi già condivisi non richiedono
un nuovo ZIP.

Per chiudere la consegna restano:

- conferma personale di Emilio su bozza e checklist del giorno 14;
- relazione impaginata in 6–8 pagine, figure e nota individuale di Emilio;
- verifica dell'impaginazione delle due note individuali e dell'accesso
  al pacchetto dei target per il ricalcolo da parte del destinatario;
- prova effettiva della demo con entrambi, registrando durata e sessione
  mostrata, poi controllo congiunto del repository o ZIP finale.

Il budget resta 5/6. Nessun addestramento o cambiamento del protocollo è
necessario per queste attività di chiusura.

Aggiornamento dopo il commit `88456b7` di Emilio: conferma del giorno 14,
relazione di sei pagine e note individuali nelle rispettive metà pagina
sono ora [verificate](giorno-15-revisione-emilio.md). Restano la demo
con entrambi e l'accessibilità del pacchetto dei target per chiudere
il controllo finale della consegna.
