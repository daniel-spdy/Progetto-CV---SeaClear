# Giorno 15 di Emilio — relazione, figure e contributo individuale

La relazione finale è un PDF A4 di **sei pagine**. Mantiene i contenuti scientifici della bozza approvata al Giorno 14. La figura 1 è la galleria ufficiale dei sei casi Lokrum. La figura 2 usa le curve rischio-copertura e i punti operativi già calcolati per C media. Ho verificato la leggibilità delle figure, le intestazioni delle tabelle, i numeri di pagina e la presenza di riferimenti e licenza. [Relazione finale](../../../output/pdf/seaclear-relazione.pdf) · [Bozza approvata](../../relazione-bozza.md) · [Galleria](giorno-12-lokrum/galleria.jpg) · [Figura rischio-copertura](../../figure/lokrum-rischio-copertura.png).

Le due note individuali sono impaginate nello stesso PDF A4, una per metà pagina. La nota di Daniel mantiene il suo testo. La prova della spiegazione di Emilio copre metodo, split geografico, IoU, falsi positivi e supporto annotato. La lettura sintetica ha confermato che ciascuno dei quattro interventi rientra nel tempo assegnato dalla scaletta. [Note individuali impaginate](../../../output/pdf/seaclear-note-individuali.pdf) · [Testo di Emilio](nota-individuale.md) · [Traccia orale e tempi](giorno-15-prova-orale.md).

## Rigenerare i PDF e la figura

Dal repository, usando Python 3.14 per la stessa combinazione di pacchetti della prova. Le librerie di impaginazione sono installate in `outputs/` e restano fuori dall'ambiente di inferenza.

```powershell
python -m pip install --target outputs/giorno-15-tools reportlab==5.1.3 matplotlib==3.11.2
$env:PYTHONPATH = (Resolve-Path outputs/giorno-15-tools).Path
python scripts/render_submission.py
```

Il comando usa la bozza, le due note, la galleria e i CSV ufficiali. Scrive i PDF in `output/pdf/` e la figura del rischio in `Documenti/figure/`. Nessuna inferenza o addestramento. [Sorgente di impaginazione](../../../scripts/render_submission.py) · [CSV delle curve](giorno-12-lokrum/q3-curve.csv) · [Punti operativi](giorno-12-lokrum/q3-sintesi.csv).

Il Giorno 14 è chiuso con entrambe le approvazioni. Ho verificato SHA-256, CRC e le 605 impronte interne del pacchetto di valutazione nella copia locale. Per il Giorno 15 restano la prova effettiva della demo con entrambi, l'accesso del destinatario al pacchetto di valutazione e il controllo congiunto della consegna. [Conferme Giorno 14](giorno-14-verifica-congiunta.md) · [Guida di consegna](../../consegna.md).
