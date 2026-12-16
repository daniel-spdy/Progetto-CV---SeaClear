# Giorno 3 di Daniel: ripresa e configurazione A/B

Verifiche del 16 dicembre 2026, dalla base Git
`a455d0315cb7b7e927a3fa18259d9ac849f7e18c`. I sorgenti eseguiti sono nella copia
di lavoro: il commit di questo incremento va condiviso insieme agli artefatti.
Le prove di questa giornata non aggiornano il modello su immagini reali.

## Verifiche completate

- [Ricezione dei manifest](giorno-03-ricezione-manifest.json): selezione riprodotta
  byte per byte e 250 JPEG di sviluppo leggibili. Maschere future ancora assenti.
- [Ripresa sintetica](giorno-03-ripresa-sintetica.json): due epoche continue
  confrontate con una interruzione dopo la prima epoca e una ripresa in un
  processo nuovo. Coincidono esattamente pesi, Adam, loss, batch e stati casuali
  Python/NumPy/Torch/sampler. Config, manifest e checkpoint incompleti incoerenti
  vengono respinti. Quattro aggiornamenti per percorso, esclusivamente sintetici.
- [Profilo del candidato CPU](giorno-03-profilo-candidato-cpu.json): verificati
  encoder preaddestrato, congelamento di parametri e BatchNorm, aggiornamento
  del decoder su fixture, inferenza sul pilota e salvataggio/rilettura.

La ripresa verificata è a fine epoca, su CPU e con `num_workers=0`. Un'interruzione
nel mezzo di un'epoca riparte dall'ultima epoca completata; il lavoro perso va
registrato. Non è attestata la continuazione dal batch interrotto o su CUDA.
La validation e la scelta del checkpoint migliore saranno collegate al ciclo
delle baseline quando sarà disponibile il pacchetto di sviluppo.

## Modello e configurazione comune fissata da Daniel

[baseline_ab_cpu.json](../../../configs/baseline_ab_cpu.json) conserva le scelte
tecniche fissate da Daniel su sua autorizzazione. Il
[verbale tecnico](giorno-03-verifica-tecnica.md) documenta il controllo incrociato
con le consegne di Emilio, senza presumere una sua firma o nuova ricezione.

| Voce | A RAW e B Enhanced |
|---|---|
| Modello | U-Net del progetto, encoder MobileNetV3-Small |
| Encoder | `MobileNet_V3_Small_Weights.IMAGENET1K_V1`, parametri e BatchNorm congelati |
| Decoder | Inizializzazione casuale comune, seed 42 |
| Dati | 200 Bistrina, 50 Slano; manifest e maschere identici |
| Geometria | Letterbox 256 px, RGB bilineare, maschere nearest, padding ignorato |
| Normalizzazione | Media e deviazione ImageNet già usate nel pilota |
| Ottimizzazione | Adam, learning rate 0,001, batch 2, nessuno scheduler |
| Loss | Cross-Entropy + soft Dice foreground, peso 1, smoothing 1e-6, soli pixel validi |
| Budget fissato da Daniel | 20 epoche, al massimo 2.000 aggiornamenti per metodo |
| Augmentation | Nessuna per entrambi in questo profilo |
| Checkpoint | Migliore IoU aggregata Slano a soglia 0,5; parità risolta con l'epoca precedente |
| Soglia finale | Dopo la scelta dei pesi, stessa griglia 0,05–0,95 per entrambi |

Le 20 epoche sono il tetto operativo fissato prima delle corse ufficiali,
senza ricerca di iperparametri sul pilota o tuning su Slano. I batch interamente
ignorati vanno saltati e registrati con gli stessi criteri per A e B.
La ricetta White Balance + CLAHE è prevista al giorno 6: i suoi parametri sono
ancora da validare e congelare. Non avviare B con una ricetta implicita.

La fonte dei pesi e la normalizzazione sono documentate da
[torchvision](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html).
Il decoder e il preprocessing geometrico restano quelli della segmentazione:
non si applica il crop centrale da classificazione. Conservare separatamente
la [licenza del codice torchvision](https://github.com/pytorch/vision/blob/main/LICENSE)
e le [condizioni dei pesi e dei dati di origine](https://docs.pytorch.org/vision/stable/models.html).

L'inizializzazione completa, prima dei passi sintetici, è conservata in
`outputs/day3-candidate-cpu/initialization.pt`; SHA-256
`fde09de53659721d96b2925af5426a36964e02d486fbd58d5bfb6485dc548aad`.
A e B dovranno caricare questo stesso stato, non ricostruire separatamente
inizializzazioni senza verificarne l'identità. La ricevuta adiacente conserva
URL e SHA-256 completo dei pesi ImageNet scaricati.

## Tempi misurati e limiti della stima

CPU Windows di Daniel, PyTorch 2.15.0+cpu, due thread, float32, batch 2 a 256 px.
Il modello ha 2.121.186 parametri, di cui 1.194.178 addestrabili.

| Misura | Valore |
|---|---:|
| Forward/loss/backward/Adam, media di sei batch dopo due iniziali sintetici | 0,102506 s/batch |
| Caricamento reale del pilota, sei batch | 0,148542 s/batch |
| Validation pilota, caricamento e forward di otto immagini | 1,054557 s |
| Salvataggio checkpoint con Adam, media di tre prove | 0,027961 s |
| Checkpoint sintetico completo | 18.218.939 byte |
| Picco di memoria dell'intero processo | 475.164.672 byte |

Una proiezione orientativa del costo misurato porta a circa 31,75 s per epoca,
10,6 minuti per 20 epoche, 21,2 minuti per due corse. Il margine di pianificazione
di fattore 3 porta a circa 63,5 minuti. Sono stime, non tempi di A/B completati:
la validation è scalata da 8 a 50 immagini e non comprende metriche nella
geometria originale, esportazione né White Balance/CLAHE. Disponibilità oraria,
costo completo di B e misure sul pacchetto definitivo vanno ancora confermati.
Il profilo a 512 px non è stato misurato o dichiarato praticabile.

## Passaggio a Emilio e attività ancora aperte

Prima di A servono: pacchetto di sviluppo con
le cinque maschere per frame e JSON filtrato, verifica della radice dei percorsi,
quasi duplicati e overlay del giorno 4. Il nuovo pacchetto deve mantenere gli ID
congelati e documentare il proprio manifest con hash. Il lettore risolve i
percorsi rispetto alla radice del pacchetto, mentre i CSV versionati usano
la radice del repository. Nessun formato viene cambiato unilateralmente.

La policy rimane `annotated_only_exclude_cross_group_overlap_v1`. Per interpretare
A/B va riportato il riferimento «tutto rifiuto» di Slano, circa 93,79% IoU sul
supporto annotato, e l'assenza di supporto robot. Non si può dedurre la qualità
sull'intero fondale da questo solo supporto.

Configurazione fissata e controllo tecnico incrociato completato nella copia
di Daniel. La consegna è pronta per Emilio; ricezione ed eventuali sue
osservazioni saranno registrate dopo la condivisione del commit.

Il pacchetto da condividere è `outputs/consegna-emilio-day3-daniel.zip`, con
file SHA-256 adiacente. La [ricevuta](giorno-03-pacchetto-consegna.json) riporta
hash, dimensione e numero dei file verificati. Contiene inizializzazione comune,
due checkpoint sintetici della prova di ripresa, fixture, rapporti e sorgenti.
Esclude immagini reali e test. Estrarre in una cartella nuova: la struttura
interna riproduce i percorsi del repository. ZIP e SHA-256 sono ammessi nel
prossimo commit, ma la ricezione di Emilio resta da attestare.

## Comandi di verifica

Nella `.venv` di Daniel, dalla radice, con destinazioni nuove:

```powershell
.\.venv\Scripts\python.exe scripts/check_resume.py --output outputs/verifica-ripresa-day3
.\.venv\Scripts\python.exe scripts/profile_candidate.py --output outputs/verifica-candidato-day3
```

Il secondo comando richiede il pacchetto pilota già verificato in
`outputs/pilota-ricevuto/`, scarica circa 10 MB di pesi ufficiali se non sono
in cache e genera una nuova inizializzazione nella destinazione indicata.
Per il confronto A/B usare quella della consegna e il relativo hash.
Entrambi i comandi usano dati sintetici per i passi Adam; non avviano A o B.
