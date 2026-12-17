# Bozza di congelamento — da concordare con Emilio

Questa bozza storica raccoglie quanto già consegnato. Il perimetro è ora
approvato nella [revisione di Daniel](giorno-10-revisione-e-blocco.md);
il riferimento corrente è `configs/final_protocol.json`.
La bozza seguente conserva lo stato precedente all'approvazione e non
autorizza l'apertura di Lokrum.

La configurazione comune rimane `configs/baseline_ab_cpu.json`: seed 42,
256 pixel, batch 2, encoder MobileNetV3-small congelato, U-Net, CE e Dice,
20 epoche e 2.000 aggiornamenti per corsa. Profilo ufficiale CPU locale.
Le consegne originali conservano configurazione effettiva, versioni e tempi.

| Migliore | Epoca | SHA-256 |
|---|---:|---|
| A RAW | 6 | `030fde1d65e6c88e997f7b53ea6867df6139d16b87c28cc1a567b829c7ed3aa2` |
| B Enhanced | 1 | `110bc01a87b75ef54007127cac436a8f88ddb829c2d50d1687dd1a3896afaf54` |
| C condiviso | 7 | `ac7a97b612d31233bd6f641a3fb6a00f40defe4a432f7b4c8d0d7a2dad785fc5` |

Le soglie su Slano sono A 0,45; B 0,45; C RAW 0,50; C Enhanced 0,30;
C media 0,45. La media usa probabilità float32 prima della riproiezione.
Ricetta WB/CLAHE in `configs/enhancement_wb_clahe.json`; specifica C in
`configs/shared_views_cpu.json`. Il profilo di inferenza di sviluppo
`configs/inference_development.json` vincola pesi, ricetta e sorgenti.

Manifest canonico di sviluppo `manifests/p12-cpu-v1-sviluppo.csv`, SHA-256
`22a82eef89d34bebdeef6ac33a5ee016f66af41dd8bd851b11ba08a5a56c5051`.
Training Bistrina 200, validation Slano 50. Supporto annotato, conflitti tra
gruppi esclusi; mantenere geometria e convenzioni delle metriche di Emilio.
Il foreground copre circa il 93,79% del supporto Slano: considerare anche
il riferimento tutto-rifiuto e i falsi positivi sugli organismi.

Da completare insieme prima del verbale definitivo:

- Revisione di C e scelta esplicita dei metodi finali da parte di Emilio e Daniel.
- Decisione su eventuali fusione adattiva e incertezza: non approvate da questa bozza.
- Integrare nel verbale le prove Colab già verificate: primo avvio e ripresa su Tesla T4, con entrambi gli archivi disponibili.
- Impronte dei file finali, commit di consegna e regole operative definitive.
- Controllo incrociato delle metriche, soglie e fasce di dimensione.

Budget attuale 5/6. Nessun addestramento o accesso a Lokrum in questo incremento.
Il cambio di dispositivo per una prova di inferenza non modifica il profilo
di addestramento storico; i tempi Colab dovranno essere riportati separatamente.
