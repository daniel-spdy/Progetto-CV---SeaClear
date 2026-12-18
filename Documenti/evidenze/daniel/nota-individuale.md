# Nota individuale — Daniel Spedicato

Nel progetto SeaClear, svolto con Emilio Pascadopoli per la traccia P12 di
Computer Vision, ho seguito ambiente di esecuzione, modello, addestramento,
correzione cromatica, checkpoint e inferenza. Ho preparato l'ambiente CPU
locale e i notebook Colab, registrando versioni, dispositivo effettivo e
artefatti persistenti. Le prime verifiche hanno riguardato batch sintetici,
forma dei logit e loss, inclusi pixel ignorati e maschere senza rifiuti.

Ho implementato il segmentatore U-Net con encoder MobileNetV3-Small
preaddestrato e congelato, la Cross-Entropy con soft Dice e il ciclo di
training con salvataggio e ripresa a fine epoca. Ho eseguito A RAW,
B Enhanced e C condiviso mantenendo inizializzazione, dati e budget
confrontabili. Per B ho implementato White Balance con guadagni limitati
e CLAHE sulla luminanza; per C l'alternanza delle viste e la media delle
probabilità, senza attivare gate o fusione adattiva.

Ho confezionato pesi, configurazioni e predizioni per Emilio, che ha
curato dati, annotazioni e valutazione. Ho verificato la riproduzione
dell'inferenza, il ricalcolo delle sue metriche su Slano e l'integrità
delle sessioni locali e Colab. Ho contribuito al congelamento del
protocollo e all'analisi di costo, correzione e incertezza, preparando
la sezione metodo ed esperimenti della relazione.

Il risultato principale richiede cautela: il piccolo vantaggio di IoU
di B su Lokrum coincide con la predizione tutto-rifiuto sul supporto
valido. La media C e i tagli d'incertezza trasferiti da Slano non migliorano
il comportamento operativo del campione. Questo lavoro mi ha permesso
di collegare implementazione e verifica sperimentale, distinguendo
richiamo, falsi positivi, composizione delle annotazioni e limiti della
generalizzazione a un sito tenuto fuori.
