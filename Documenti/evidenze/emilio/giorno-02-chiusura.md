# Chiusura del giorno 2

Verifica tecnica congiunta chiusa il 16 dicembre 2026. Daniel ha eseguito il pilota `daniel-day2-pilot-002` con sei aggiornamenti CPU sui 12 campioni di Bistrina e ha esportato le predizioni sugli otto campioni di Slano. Emilio ha ricevuto gli archivi nel commit `a0ff708`, ricalcolato le metriche e riesaminato gli otto pannelli con assistenza di Codex. [Consegna di Daniel](../daniel/giorno-02-consegna-emilio.md).

## Ricezione e ricalcolo

Ho verificato SHA-256 e CRC dei tre ZIP e tutti gli hash delle ricevute. I 125 file del pacchetto dati già estratto coincidono con l'originale. I due risultati di Daniel contengono 59 file verificati per la corsa CPU e 51 per il profilo Colab T4. Entrambi fanno riferimento allo stesso manifest di Emilio e allo stesso checkpoint sorgente. Ho usato gli indici e le mappe di probabilità degli archivi per rieseguire la valutazione nella copia di Emilio. Le metriche globali e per immagine coincidono con quelle archiviate nelle rispettive consegne. [Verifica della ricezione](giorno-02-verifica-congiunta.json) · [Metriche ricalcolate su Slano](giorno-02-metriche-slano.json).

| Misura a soglia 0,5 | Risultato sugli 8 campioni Slano |
|---|---:|
| Pixel annotati validi | 736.437 |
| Veri positivi / falsi positivi | 0 / 0 |
| Falsi negativi / veri negativi | 687.746 / 48.691 |
| IoU / Dice / recall | 0 / 0 / 0 |
| Precision | Indefinita, zero pixel predetti positivi |
| Falsi positivi su bio | 0 / 48.691 pixel validi |
| Falsi positivi su robot | Indefiniti, zero pixel robot validi |

Tutte le probabilità CPU sono comprese tra 0,475897 e 0,499363. Alla soglia concordata, le otto maschere sono vuote su CPU e T4. Lo scarto massimo fra le probabilità è circa 8,94 × 10⁻⁸. Il pannello mostra il frame annotato, la maschera di riferimento e la predizione vuota per `seaclear_00002`. Gli otto pannelli ricalcolati sono in `outputs/giorno-02-chiusura/valutazione-cpu/`. [Pannello del checkpoint](giorno-02-pannello-checkpoint.jpg).

Il pilota usa pesi iniziali casuali, encoder congelato e sei aggiornamenti. L'IoU zero descrive questa prova, alla soglia 0,5, sui soli pixel annotati non ambigui. Il 93,4% di questi pixel è rifiuto. Una predizione costante «tutto rifiuto» raggiungerebbe perciò il 93,4% di IoU sullo stesso supporto. Per il confronto A/B serviranno il protocollo definitivo e il relativo campione di validazione. [Regole e supporto del pilota](giorno-02-pilota-e-maschere.md#regole-adottate-per-il-pilota).

Il pannello deriva dal SeaClear Marine Debris Detection & Segmentation Dataset, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, 2024, CC BY 4.0. Modifiche apportate mediante ridimensionamento, sovrapposizione delle maschere e impaginazione. [Fonte del dataset](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1).

## Risorse e scelta preliminare

| Misura | CPU di Daniel | Colab Tesla T4 |
|---|---:|---:|
| Profilo | 256 px, batch 2 | 256 px, batch 2 |
| Training, caricamento e checkpoint | 1,541 s per sei aggiornamenti | — |
| Forward, loss e backward | — | 0,0453 s per batch misurato |
| Caricamento | Incluso nel totale | 0,2173 s medi per batch |
| Inferenza ed esportazione su Slano | 1,321 s | 1,152 s |
| Memoria di picco | 464.433.152 byte del processo | 54.048.768 byte di tensori allocati su GPU |

Per la chiusura del giorno 2 ho registrato come opzione preliminare il recupero P12 su **CPU a 256 px, encoder congelato e campione 200/50/100**. Il pilota dimostra che gli aggiornamenti a 256 px funzionano in CPU. La prova T4 misura forward, loss e backward a 256 px, con zero passi Adam. Al giorno 3 si confermerà il profilo A/B confrontando misure rappresentative, compresi caricamento e salvataggio, con il tempo disponibile. Il budget resta a **2 corse su 6**, con 4 disponibili. La prova di ripresa rimane al giorno 3. [Profilo T4 di Daniel](../daniel/giorno-02-colab-t4.json) · [Protocollo di calcolo](../../protocollo-sperimentale.md#cpu-locale-e-google-colab).

## Riproduzione delle metriche

Verificare gli SHA-256 con [la ricevuta della consegna](giorno-02-verifica-congiunta.json). Partendo dalla radice del repository e dal pacchetto pilota originale già estratto in `outputs/giorno-02-pilota/pacchetto/`, usare cartelle nuove per l'estrazione e la valutazione.

```powershell
Expand-Archive -LiteralPath 'outputs/consegna-emilio-day2-pilot-002.zip' -DestinationPath 'outputs/verifica-day2-input-cpu'
Expand-Archive -LiteralPath 'outputs/colab/day2-colab-profile-20261214T215628Z-b0432d47.zip' -DestinationPath 'outputs/verifica-day2-input-gpu'
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/giorno-02-pilota/pacchetto --predictions-index outputs/verifica-day2-input-cpu/index.csv --output outputs/verifica-day2-metriche-cpu --size 256 --threshold 0.5
.\.venv-data\Scripts\python.exe scripts/evaluate_pilot.py --root outputs/giorno-02-pilota/pacchetto --predictions-index outputs/verifica-day2-input-gpu/profile/index.csv --output outputs/verifica-day2-metriche-gpu --size 256 --threshold 0.5
```

Il ricalcolo usa NumPy, Pillow e pycocotools nell'ambiente dati di Emilio e legge direttamente le probabilità consegnate.
