# Giorno 4 di Emilio — pacchetto di sviluppo e controlli P12

Il 16 dicembre 2026 ho preparato i dati di sviluppo congelati in `p12-cpu-v1` e verificato il pacchetto estratto con il preflight di Daniel. Il controllo è passato su 200 immagini di Bistrina e 50 di Slano, con l'inizializzazione comune A/B verificata e zero passi di ottimizzazione. La verifica congiunta si completa quando la corsa A RAW reale ha log e checkpoint.

## Ricezione del lavoro di Daniel

Nella copia di Emilio sono stati verificati SHA-256, CRC e ricevute dei pacchetti di Daniel, con 45 file del giorno 3 e 179 del giorno 4. L'inizializzazione presente in entrambi gli archivi coincide byte per byte con quella fissata al giorno 3. La prova RAW sintetica è stata ripetuta su CPU nella copia di Emilio e ha confermato normalizzazione, geometria, ripresa esatta e inferenza riproducibile. Rimangono applicate la configurazione A/B fissata e la separazione geografica. [Verifica tecnica del giorno 3](../daniel/giorno-03-verifica-tecnica.md) · [Consegna di Daniel del giorno 4](../daniel/giorno-04-preparazione-raw.md).

## Maschere, geometria e overlay

| Controllo | Bistrina, train | Slano, validation |
|---|---:|---:|
| JPEG originali verificati | 200 | 50 |
| Annotazioni COCO conservate | 1.102 | 266 |
| PNG binari nella geometria originale | 1.000 | 250 |
| Pixel validi originali | 40.711.018 | 9.009.753 |
| Pixel validi per il modello a 256 px | 723.835 | 160.274 |
| Pixel di conflitto esclusi | 195.507 | 10.508 |

Per ogni frame ci sono cinque PNG `target`, `valid`, `bio`, `robot` e `conflict`, a un canale con valori 0 e 1, allineati al JPEG da 1920 × 1080. Il salvataggio e la rilettura preservano tutti i pixel rasterizzati. Il preflight verifica dimensioni, valori ammessi, validità, conflitti, geometria e supporto dopo il letterbox. Tutte le 250 immagini conservano pixel validi, con padding escluso. I conteggi coincidono con la prova in memoria del giorno 3. La validation di Slano ha zero pixel validi `robot`, quindi lì il relativo tasso di falsi positivi resta indefinito. Il COCO trasportato contiene solo gli ID di sviluppo.

Il [registro P12](giorno-04-registro-overlay.csv) copre **40 ID distinti**, 20 del pilota e 20 del campione congelato. I 20 nuovi, quattro per combinazione sito/telecamera, sono stati ispezionati con Codex confrontando RGB, gruppi rasterizzati e validità. Tra i casi annotati ci sono il cavo del ROV `seaclear_05168` come negativo, organismi senza rifiuti in `seaclear_05117`, cordame annotato come rifiuto, oggetti al bordo e sovrapposizioni escluse. Le note registrano anche fondo non annotato e casi con poco contrasto.

- Bistrina · [Bluerobotics HD](giorno-04-tavola-01.jpg) · [Paralenz Vaquita Gen 2](giorno-04-tavola-02.jpg) · [SIP-E323CV](giorno-04-tavola-03.jpg).
- Slano · [Bluerobotics HD](giorno-04-tavola-04.jpg) · [Paralenz Vaquita](giorno-04-tavola-05.jpg).
- Pilota · [Le cinque tavole del giorno 2](giorno-02-pilota-e-maschere.md#campione-e-controllo-visivo).

Le tavole sono derivate dal SeaClear Marine Debris Detection & Segmentation Dataset, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, 2024, con ridimensionamento, sovrapposizione delle maschere e impaginazione. [Fonte del dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Licenza CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Contaminazioni fra split

Controllate tutte le 61.075 coppie fra i 350 frame congelati, di cui 35.000 fra split. L'identità usa SHA-256 su JPEG e pixel RGB decodificati. Il primo filtro cerca Hamming fino a 16 su dHash a 128 bit, oppure errore medio RGB fino a 4/255 su miniature 32 × 32. Per i candidati fra split il secondo controllo misura la correlazione dei gradienti su immagini 96 × 96, con traslazione entro 4 pixel e soglia 0,70 in almeno tre dei quattro quadranti interni. Un'uguaglianza esatta, un errore RGB entro soglia o la corrispondenza strutturale richiedono revisione prima di A. Una copia JPEG di un frame di Bistrina ricompressa a qualità 65 e resa più scura del 12% è stata correttamente segnalata nella prova di controllo.

Zero copie esatte. Dei 129 candidati iniziali fra split, 128 erano Bistrina–Lokrum e uno Bistrina–Slano. Nessuno è stato corroborato. La correlazione strutturale massima è stata 0,163. Le somiglianze interne ai singoli split sono compatibili con frame vicini della stessa acquisizione e restano nello stesso insieme. Questi controlli coprono il campione congelato e sono sensibili soprattutto a copie e variazioni leggere. Il filtro automatico ha calcolato le impronte dei JPEG di Lokrum senza mostrare le immagini, usare annotazioni del test o produrre suoi derivati. [Protocollo sperimentale](../../protocollo-sperimentale.md) · [Rapporto dei controlli](giorno-04-verifica-sviluppo.json).

## Passaggio a Daniel

Lo ZIP locale è `outputs/giorno-04-sviluppo/pacchetto-sviluppo-p12-cpu-v1.zip` (63.269.984 byte). Contiene direttamente `manifest.csv`, `receipt.json`, `ATTRIBUZIONE.txt`, la tassonomia e `data/`. Comprende 1.504 file con hash nella ricevuta, più la ricevuta stessa. La copia estratta è stata verificata con CRC e SHA-256 e sottoposta al preflight reale. Una seconda preparazione ha riprodotto byte per byte lo ZIP, i rapporti di generazione e le anteprime. Le sole maschere di sviluppo sono state materializzate anche alle destinazioni canoniche indicate nel manifest congelato, sotto `outputs/maschere-p12-cpu-v1/`. [Checksum dello ZIP](giorno-04-pacchetto-sviluppo.zip.sha256).

Chi riceve lo ZIP confronta il suo SHA-256 con quello pubblicato qui, lo estrae in una cartella nuova e lancia il preflight dalla radice con l'inizializzazione comune di Daniel disponibile. Per rigenerarlo dai JPEG e dal COCO già estratti, usare lo [script del giorno 4](../../../scripts/prepare_day4_development.py) con `requirements-data.txt`.

```powershell
# Preflight del pacchetto estratto, senza training
.\.venv\Scripts\python.exe scripts/run_baseline.py --data-root outputs/sviluppo-ricevuto

# Preparazione da sorgente in una nuova cartella
.\.venv-data\Scripts\python.exe scripts/prepare_day4_development.py --output outputs/giorno-04-rigenerazione
```

Il preflight atteso restituisce `PASSED`, `synthetic: false`, `initialization_verified: true`, 200 train, 50 validation e `optimizer_updates: 0`. Al momento dell'avvio concordato di A, il comando con `--train` usa il percorso estratto, una nuova directory di corsa e questo file come `--readiness-evidence`. Per chiudere insieme il giorno 4 servono il preflight nella copia di chi esegue A, l'identificativo della corsa e il primo log di epoca completata con i checkpoint. Il budget resta a 2 corse consumate su 6.
