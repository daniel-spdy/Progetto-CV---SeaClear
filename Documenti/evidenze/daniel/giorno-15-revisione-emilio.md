# Revisione di Daniel della chiusura del giorno 15 di Emilio

Controllo del 18 dicembre 2026 sul commit `88456b7`, con repository
inizialmente pulito. Emilio ha consegnato relazione e note individuali
impaginate, figura rischio–copertura, conferma della checklist del giorno
14 e traccia orale individuale.

## Esiti verificati

La [relazione finale](../../../output/pdf/seaclear-relazione.pdf) ha
**sei pagine A4**. Le [note individuali](../../../output/pdf/seaclear-note-individuali.pdf)
occupano una pagina A4, Emilio nella metà superiore e Daniel nella
metà inferiore. L'estrazione del testo conferma che ciascuna nota
contiene il proprio sorgente completo entro la metà pagina assegnata.
Il testo di Daniel non è stato cambiato.

Daniel ha controllato visivamente tutte le sei pagine renderizzate e
la pagina delle note: non emergono tagli o sovrapposizioni; tabelle,
galleria, figura rischio–copertura e riferimenti sono leggibili.
La figura usa le quattro curve e i tre punti operativi già presenti
nei CSV ufficiali. Il sorgente di impaginazione non esegue inferenza
o addestramento e non modifica il Markdown approvato.

Il [controllo automatico](giorno-15-revisione-emilio.json) conferma anche
le sei righe della tabella principale rispetto ai CSV, sette hash dei
risultati, identità del notebook e corrispondenza del notebook confezionato.
Conserva impronte dei due PDF e della figura, oltre alla versione del
lettore PDF. I rendering temporanei usati per l'ispezione rimangono
locali in `outputs/verifica-pdf/`, esclusi da Git: la pulizia è stata
bloccata dalla revisione automatica dell'eliminazione. I PDF consegnati
non sono stati rigenerati.

Il [verbale di Emilio](../emilio/giorno-14-verifica-congiunta.md) registra
la sua approvazione personale e quella già fornita da Daniel sulla stessa
bozza. Il giorno 14 è quindi chiuso. La lettura sintetica dei suoi
interventi è documentata come prova individuale e non viene considerata
una demo effettuata da entrambi.

## Ripetere la verifica dei documenti e dei PDF

Il lettore è installato in una cartella isolata, senza cambiare
l'ambiente del modello. Dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe -m pip install --target outputs/verifica-pdf-tools PyMuPDF==2.3
.\.venv\Scripts\python.exe scripts/check_final_documents.py --pdf-tools outputs/verifica-pdf-tools --output Documenti/evidenze/daniel/giorno-15-revisione-emilio.json
```

Se il lettore è già installato, saltare il primo comando. L'opzione
`--pdf-tools` abilita lettura del numero di pagine, formato A4 e verifica
dei testi delle note nelle due metà. Senza questa opzione il controllo
documentale resta utilizzabile con la sola libreria standard e non
certifica l'impaginazione. L'esito atteso del controllo è `PASSED`.

## Ciò che manca per la chiusura complessiva

**Demo con entrambi.** La scaletta è pronta. La prova effettiva non è
ancora registrata. Emilio e Daniel devono provarla insieme e annotare
data, durata misurata, sessione mostrata ed eventuali correzioni.
La [scaletta](../../demo.md) distingue intervalli previsti e tempi reali.

**Pacchetto dei target.** Nella copia di Daniel la cartella
`outputs/p12-cpu-v1-final-v1-lokrum/` contiene i soli ingressi RGB.
Il pacchetto di valutazione e il suo SHA non risultano condivisi in Git.
La verifica locale dichiarata da Emilio non dimostra l'accessibilità
del pacchetto al destinatario. Non occorre ricostruirlo o ritoccare
le maschere: serve condividere l'originale già verificato.

Messaggio da inoltrare a Emilio:

> Ho verificato PDF, note e figura: sono corretti e il giorno 14 risulta
> chiuso. Per verificare la consegna completa mi mancano
> `outputs/p12-cpu-v1-final-v1-lokrum/pacchetto-lokrum-valutazione.zip`
> e il relativo `.sha256`. Condividi i due file originali tramite Git
> o un percorso accessibile anche al destinatario. L'archivio atteso
> è di 33.288.642 byte, SHA-256
> `82315ba70c0e973a33f4fe6a01e9220cdc1e8a175eb797a8919aa782a1a60e92`.
> Dopo la ricezione controlleremo ricevuta e ricalcolo, poi registreremo
> la demo insieme e il controllo finale della consegna.

Le dimensioni e l'impronta derivano dalla
[ricevuta originale di Emilio](../emilio/giorno-11-maschere-lokrum.json).
Nessun nuovo training o inferenza. Il budget resta 5/6. La voce congiunta
del giorno 15 rimane aperta fino a questi ultimi controlli.

Aggiornamento dopo la consegna `7b404ff`: ZIP e SHA sono ora ricevuti,
condivisi in Git e [verificati da Daniel](giorno-15-ricezione-valutazione.md),
con ricalcolo completo dai target. Il messaggio sopra descriveva il
passaggio di mano inizialmente necessario ed è stato soddisfatto.
Restano la demo effettiva con entrambi e il controllo congiunto conclusivo.
