# Verifica tecnica del giorno 3 e scelte di Daniel

Il 16 dicembre 2026 Daniel ha autorizzato di fissare la configurazione A/B
e completare il controllo incrociato. La verifica confronta la consegna dati
di Emilio nel commit `a455d03` con le prove di ripresa e profilo di Daniel.
È una revisione tecnica svolta nella copia di Daniel; non attesta una firma
personale di Emilio o la sua ricezione del nuovo pacchetto.

## Decisione fissata

- Recupero P12 su CPU, letterbox 256 px e batch 2.
- U-Net del progetto con MobileNetV3-Small ImageNet-1K V1; encoder e BatchNorm congelati.
- Stato iniziale completo identico per A/B, decoder da seed 42.
- Adam a 0,001, CE + Dice foreground, peso 1, smoothing 1e-6, soli pixel validi.
- 20 epoche per metodo, massimo 2.000 aggiornamenti; stessa regola per batch ignorati.
- Stesso criterio di checkpoint e griglia di soglie su Slano; nessun uso del test.

Configurazione: [baseline_ab_cpu.json](../../../configs/baseline_ab_cpu.json).
Le 20 epoche sono il tetto scelto ora, prima di A/B; non derivano da un tuning
del pilota. Le misure CPU sostengono questa scelta come profilo di recupero,
con le esclusioni di costo già documentate. I tempi effettivi saranno registrati
sul pacchetto definitivo e il costo Enhanced sarà verificato prima di B.

## Esito del controllo incrociato

[Rapporto macchina](giorno-03-verifica-tecnica.json): tutti i 15 controlli superati.
Confermati hash e conteggi del manifest, siti/split, hash della tassonomia,
policy di validità, coerenza con il recupero scelto da Emilio, identità dello
stato iniziale, budget aritmetico, parità delle configurazioni A/B e prova di
ripresa. I campioni pilota restano separati e Lokrum escluso dallo sviluppo.

I parametri numerici coincidono con quelli già misurati: sono cambiati soltanto
stato, descrizione e riferimento a questa verifica. La configurazione eseguita
nel profilo resta conservata in `outputs/day3-candidate-cpu/executed-config.json`;
i rapporti storici non sono stati riscritti.

La parte tecnica del giorno 3 è completata nella copia di Daniel. Il passaggio
di mano avviene mediante il commit e il pacchetto di consegna; Emilio potrà
registrare la ricezione ed eventuali osservazioni. Queste conferme non vengono
presunte dal presente verbale.

## Passaggio al giorno 4

Prima di A restano pacchetto di sviluppo con maschere, verifica dei percorsi,
quasi duplicati e overlay. Per B si aggiunge il congelamento di White Balance
e CLAHE previsto al giorno 6. Nessun addestramento A/B viene avviato da questa
chiusura documentale e nessun formato dei dati di Emilio viene modificato.
