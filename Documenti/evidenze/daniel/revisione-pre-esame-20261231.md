# Revisione pre-esame di Daniel — 31 dicembre 2026

Esaminati tutti i cinque commit successivi al collaudo del 19 dicembre,
da `ec96737` a `8c71e97`. Il repository era pulito all'inizio della revisione.
Esito: **materiali tecnici e scientifici pronti**, con alcune precisazioni
operative applicate. Restano da registrare la demo con entrambi e il
controllo dell'accesso del destinatario. Non sono state cambiate scelte
sperimentali o ripetuti addestramenti.

## Che cosa ha aggiunto Emilio

| Commit | Contributo |
| --- | --- |
| `ec96737` | Guida passo per passo per Colab, ricalcolo e notebook locale. |
| `6dfb76c` | Relazione LaTeX e PDF, guida illustrata per l'esame, aggiornamento degli indici. |
| `a243354` | Revisione del testo LaTeX e dei PDF di relazione e ripasso. |
| `9782a2b` | Ulteriore aggiornamento della guida illustrata. |
| `8c71e97` | Undici figure e fotogrammi, script di rigenerazione, nuova impaginazione e dettagli numerici. |

Le modifiche fra il precedente collaudo e questi commit non interessano
`src/`, configurazioni, manifest, notebook o dipendenze del modello.

## Controlli completati

- Letti il sorgente LaTeX completo, la guida ai test, gli aggiornamenti
  della spiegazione semplice e tutte le 33 pagine della guida illustrata.
- Aperta e controllata la nuova relazione: **otto pagine A4 complessive**,
  con copertina, indice/sommario e sei pagine numerate di contenuto.
  Rientra nel limite di 6–8 pagine anche contando tutto il PDF.
- Note individuali ancora complete nelle due metà di una pagina A4.
- Tabella principale LaTeX confrontata con i CSV ufficiali: sei uscite
  comprendenti A/B, tre viste C e riferimento tutto-rifiuto, tutte corrette.
- I nuovi esempi puntuali sono stati ricalcolati dalle probabilità e dai
  target originali: contenitore `04682`, robot `03460`, cavo `03321` e
  pesci `03560`. Etichette, coordinate e probabilità coincidono con il testo.
- Verificato l'esempio C sulla griglia `[128,128]` di `03560` e la media
  esatta di tutta la mappa. Corretti anche i conteggi 3.826, 10.005 e
  4.635 pixel recuperati dalle tre viste sul contenitore.
- Rigenerate tutte le **11 nuove figure** in una cartella separata con
  ReportLab 5.2.0 e pypdfium2 5.15.2: pixel identici a quelli pubblicati.
  Le figure e i PDF originali non sono stati sovrascritti.
- Controllata l'impaginazione della relazione e la pagina della demo
  illustrata. Nessun testo rilevato fuori pagina nei tre PDF esaminati.
- Gli otto blocchi PowerShell delle due guide principali hanno sintassi
  valida. Il comando `jupyter-execute` è stato provato su un notebook
  minimo: usa l'interprete della `.venv` di Daniel.
- Il modello non è stato rieseguito: i sorgenti scientifici sono invariati
  e il precedente collaudo completo rimane valido.

Il [rapporto documentale aggiornato](revisione-documentazione-20261231.json)
controlla ora il PDF LaTeX effettivo, anziché soltanto il vecchio PDF.
Il [riscontro degli esempi e delle figure](riscontri-pre-esame-20261231.json)
conserva risultati e impronte delle verifiche aggiuntive.

## Precisazioni sistemate nella documentazione

1. Il nome della cartella non deve essere obbligatoriamente
   `Progetto-CV---SeaClear`. Si riconosce la radice dalla presenza di
   `README.md`, `scripts/` e `notebooks/`.
2. Nella copia di Daniel non esiste `.venv-data` alla radice. Il primo
   comando di ricomposizione ora usa Python standard, con alternativa
   `.venv`, e non presume che l'ambiente dati sia già stato creato.
3. La relazione da inviare è `output/pdf/relazione-seaclear.pdf`.
   `seaclear-relazione.pdf` conserva la versione precedente. La guida
   illustrata di 33 pagine è materiale di ripasso separato dalla relazione.
4. Gli otto hash tutti uguali citati a pagina 13 della guida illustrata
   descrivono la prova di Emilio. In un altro ambiente sono possibili le
   differenze CRLF/LF e i minimi arrotondamenti AP già documentati.
   Questo è chiarito nella guida test; non si devono cambiare soglie
   o modelli per ottenere otto `True`.

Un dettaglio da spiegare all'orale: sul pesce i valori mostrati a tre
decimali sono 0,902 e 0,886, la cui differenza è 0,016. Dai float originali
la differenza è circa 0,01528. È un arrotondamento dell'esempio, senza
effetti su decisione, metriche o conclusioni.

La nuova compilazione con Tectonic non è stata eseguita nella copia di
Daniel, dove il comando non è installato. Sono stati controllati il
sorgente, il PDF consegnato e la rigenerazione delle figure. Non occorre
installare il compilatore per aprire o presentare il PDF già pronto.

## Cosa deve fare Daniel per l'esame

- Studiare la [guida illustrata](../../../output/pdf/seaclear-guida-esame.pdf):
  pagine 14–25 per la propria parte, 26–27 per la demo breve, 28–29 per le
  domande e 30–33 per le tavole da proiettare. Le tre pagine di discorso
  esteso sono per il ripasso e non vanno lette integralmente nei tre minuti.
- Prima della presentazione aprire la relazione alla sezione «Valutazione
  e risultati», galleria o tavole e una vera esecuzione del notebook già
  verificata. Non avviare upload e calcolo dentro i tre minuti della demo.
- Provare insieme a Emilio cambi di schermata e passaggi di parola,
  registrando durata effettiva e sessione mostrata. La prova non risulta
  ancora registrata: non può essere sostituita da questo controllo tecnico.
- Verificare che il docente possa accedere al repository o allo ZIP finale,
  compresi parti degli archivi, pesi, target e checksum. La presenza dei
  file condivisi è verificata; non sono stati verificati i permessi di un
  eventuale account del destinatario.

Non servono nuove reti, addestramenti o ricalcoli completi. Budget sempre
5/6. Restano aperte soltanto le voci congiunte già indicate nel piano.
