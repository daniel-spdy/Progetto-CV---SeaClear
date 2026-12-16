# Scheda dati SeaClear P12

**Obiettivo.** Segmentare i rifiuti nelle immagini subacquee e verificare quanto il confronto RAW/Enhanced cambia in un sito geografico tenuto fuori. La metrica primaria è l'IoU aggregata sui pixel validi di Lokrum.

**Fonte e licenza.** *SeaClear Marine Debris Detection & Segmentation Dataset*, Đuraš, Ilioudi, Wolf, Palunko e De Schutter, rilascio v1, CC BY 4.0. Il catalogo conta 8.610 immagini RGB e 40 categorie con annotazioni poligonali COCO. La copia locale è identificata dall'hash di `dataset.json`. [Rilascio 4TU](https://doi.org/10.4121/4f1dff25-e157-4399-a5d4-478055461689.v1) · [Descrizione scientifica](https://doi.org/10.1038/s41597-024-03759-2) · [Licenza](https://creativecommons.org/licenses/by/4.0/) · [Inventario e provenienza](evidenze/emilio/giorno-01-dati-e-contratto.md).

**Campione congelato.** Profilo CPU `p12-cpu-v1`, seed 42. Quote proporzionali ai JPEG locali disponibili per telecamera, dopo l'esclusione dei 20 ID del pilota dallo sviluppo.

| Sito | Uso | Frame | Telecamere nel campione |
|---|---|---:|---|
| Bistrina | Addestramento | 200 | Bluerobotics HD 82 · Paralenz Vaquita Gen 2 85 · SIP-E323CV 33 |
| Slano | Selezione di checkpoint e soglia | 50 | Bluerobotics HD 36 · Paralenz Vaquita 14 |
| Lokrum | Valutazione finale | 100 | Bluerobotics HD 57 · Paralenz Vaquita Gen 2 7 · SIP-E323CV 36 |

Il gruppo conservativo è il sito. I frame vicini possono condividere la stessa acquisizione. Le telecamere descrivono i domini osservati. Sviluppo e test hanno manifest separati. [Sviluppo](../manifests/p12-cpu-v1-sviluppo.csv) · [Test riservato](../manifests/p12-cpu-v1-test.csv) · [SHA-256](../manifests/p12-cpu-v1.sha256).

**Target e geometria.** Il mapping assegna 29 categorie a `debris`, 7 a `bio` e 4 a `robot`. Il target binario è l'unione dei poligoni `debris`. `bio` e `robot` sono negativi osservabili. Le zone senza annotazioni, i conflitti rifiuto/negativi e il padding sono ignorati. I PNG 0/1 seguono la geometria dei frame 1920 × 1080. Il modello usa letterbox a 256 px e le probabilità vengono riportate alla risoluzione originale prima della soglia. [Tassonomia](evidenze/emilio/giorno-01-tassonomia.json) · [Protocollo](protocollo-sperimentale.md).

**Controlli e rappresentatività.** Generati 1.250 PNG e conservate 1.368 annotazioni di sviluppo. Verificati 40 overlay, inclusi cavi e organismi. Il controllo automatico delle copie sui 350 frame congelati non ha corroborato candidati fra split. A Slano solo l'8,69% dei pixel è valido. Il 93,79% di questi pixel è rifiuto e il supporto `robot` è zero. Questo sbilanciamento va considerato insieme a IoU e falsi positivi sui negativi annotati. [Controlli dei dati](evidenze/emilio/giorno-04-sviluppo-e-consegna.md) · [Risultati di Slano](evidenze/emilio/giorno-05-verifica-RAW.md).
