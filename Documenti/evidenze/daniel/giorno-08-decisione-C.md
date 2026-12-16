# Giorno 8: attivazione di C e chiusura architetturale

## Decisione e perimetro

Daniel ha riferito il consenso di Emilio ad avviare C e ha autorizzato
l'implementazione nella sessione successiva al controllo del commit `af51968`.
Questa decisione aggiorna la precedente proposta di Emilio di tenere C in attesa.
Si attiva il modello condiviso essenziale: C-RAW, C-Enhanced e media 50/50.
Gate appreso escluso per assenza di gruppi riservati indipendenti. Nessuna
nuova ricetta cromatica, ricerca architetturale, interfaccia o stress test.

Architettura definitiva: la U-Net con encoder MobileNetV3-small preaddestrato
e congelato gia usata da A/B, inclusi i buffer del backbone. Inizializzazione,
200/50 frame di sviluppo, geometria, normalizzazione, loss, optimizer, seed
e configurazione comune rimangono quelli verificati. Dopo il giorno 8 non si
introducono nuove architetture. Lokrum resta chiuso fino al congelamento e
alla prova pulita previsti ai giorni 10/11.

## Specifiche prima degli aggiornamenti reali

`configs/shared_views_cpu.json` spiega e fissa le opzioni aggiuntive di C.
La configurazione del giorno 3 e la ricetta WB + CLAHE restano invariate.

- 20 epoche, 100 aggiornamenti per epoca, **2.000 totali**, con lo stesso ordine
  di ID di A/B. Primo aggiornamento RAW, secondo Enhanced e cosi via:
  1.000 aggiornamenti per vista. Ogni aggiornamento usa una sola vista.
- L'alternanza dipende dagli aggiornamenti riusciti, ripristinati dal checkpoint.
  Un batch interamente ignorato non avanza optimizer o vista. Sul pacchetto
  reale verificato A/B non ha saltato batch; il controllo finale verifichera C.
- Un solo checkpoint migliore, selezionato dalla IoU aggregata di **C-MEAN
  a soglia 0,5** su Slano; parita risolta con l'epoca piu precoce.
- Media aritmetica float32 delle due probabilita debris a **risoluzione del
  modello**, prima di rimuovere padding e riproiettare. Non si mediano logits
  o maschere. Le geometrie delle due viste coincidono.
- Solo dopo le 20 epoche, sullo stesso migliore, tre soglie indipendenti
  per C-RAW, C-Enhanced e C-MEAN: stessa griglia e regola di parita di A/B.
  Non si scelgono tre epoche diverse e non si cambia criterio dopo i risultati.

La scelta di C-MEAN come vista di selezione e fissata prima del training:
offre un criterio unico e simmetrico tra gli ingressi. I confronti delle
singole viste usano quel medesimo checkpoint e dichiarano questa procedura.

## Contratto di consegna a Emilio

Ogni metodo mantiene il formato gia condiviso, in una cartella separata:

```text
C_RAW/index.csv           # sample_id,probability_path
C_RAW/probabilities/      # NPY float32 256x256, padding incluso
C_RAW/masks/              # PNG 0/1 alla risoluzione originale
C_ENHANCED/               # stessa struttura e stessi ID
C_MEAN/                   # stessa struttura, media delle due mappe NPY
```

Un unico rapporto collega le tre cartelle allo stesso checkpoint, alla ricetta,
alle tre soglie e alla regola di fusione. Il valutatore di pixel gia condiviso
legge separatamente ogni indice senza cambiarne lo schema. I nomi delle viste
sono `C_RAW`, `C_ENHANCED`, `C_MEAN`; eventuali adattamenti delle tabelle per
metodo vanno coordinati con Emilio, responsabile della valutazione. Non si
modificano manifest, annotazioni o maschere originali.

## Risorse, verifiche e responsabilita

Si riserva una sola nuova corsa reale: il totale passera da 4/6 a 5/6 al
primo aggiornamento di C. La ripresa mantiene la stessa corsa; resta una
riserva. Il riferimento B misurato e 22 min 13 s per invocazioni complete.
Per questa esecuzione si pianifica prudentemente una finestra macchina fino
a 90 minuti per una corsa C, doppia inferenza e controlli, con checkpoint a
ogni epoca e controllo dopo la prima. E una riserva operativa dell'incremento,
non una misura di C o una dichiarazione di ore personali disponibili di Emilio.
I tempi effettivi verranno registrati e confrontati con questa previsione.
La consegna e la validazione delle tre viste hanno priorita entro il giorno 10;
ulteriori estensioni richiedono un successivo controllo del margine residuo.

Daniel prepara training, ripresa, esportazione e pacchetto. Emilio verifica
allineamento, metriche, confronto delle viste e analisi degli errori. Non si
presume che la media migliori A/B. Le prove sintetiche precedono la corsa
reale e non consumano addestramenti. La [verifica sintetica](giorno-08-C-verifica-sintetica.json)
controlla anche ripresa dopo un numero dispari di aggiornamenti, media esatta,
export riprodotto e regressione RAW identica al ciclo precedente.
