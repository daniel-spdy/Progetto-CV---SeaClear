# Chiusura tecnica congiunta del giorno 6

Daniel ha riprodotto nella propria copia la calibrazione delle fasce di Bistrina e le tabelle A di Emilio. Nella copia di Emilio sono stati verificati SHA-256, CRC e i 27 hash interni dello ZIP Enhanced, poi è stato ripetuto l'audit CPU sui 200 frame di Bistrina e sui 50 di Slano. [Controllo di Daniel](../daniel/giorno-06-allineamento-emilio.md) · [Ricevuta Enhanced](../daniel/giorno-06-enhancement-consegna.json) · [Riscontro di Emilio](giorno-06-verifica-congiunta.json).

La ricetta congela White Balance Gray World con guadagni tra 0,8 e 1,25, seguito da CLAHE sulla luminanza del Lab OpenCV, con limite 2 e griglia 8 × 8. La correzione avviene sull'RGB originale prima di letterbox e normalizzazione. Su tutti i 250 frame, target, validità, maschere bio/robot, ID, geometria e padding coincidono con RAW. Il controllo esatto del WB su `[60,120,180]` restituisce `[75,120,144]`. Il batch verificato dal modello conserva pesi e buffer. [Ricetta congelata](../../../configs/enhancement_wb_clahe.json) · [Audit di Daniel](../daniel/giorno-06-enhancement.md).

La revisione incrociata ha confermato i due casi di attenzione sul clipping. In `seaclear_05157` il WB taglia il 3,747% dei pixel e i riflessi diventano rosati. In `seaclear_03964` il WB taglia il 2,295% dei pixel e il sacco assume toni più caldi. In alcuni frame di Slano il contrasto rende più evidente anche la grana. Le soglie servono a individuare casi per la revisione visiva. I due casi originali sono nella tavola `audit/tavola-segnalazioni.jpg` della consegna. [Controlli e revisione visiva](../daniel/giorno-06-enhancement.json).

Il registro della corsa B conferma 100 aggiornamenti, 200 ID distinti e IoU preliminare 0,932450 a soglia 0,50 per la prima epoca. Questa è la stessa corsa proseguita fino a 20 epoche. Il valutatore di Emilio ha riprodotto su B tutte le righe per telecamera, gruppo e dimensione della consegna finale. La verifica del giorno 6 è completa con correzione documentata e codice di valutazione già usato sulle predizioni reali di B. Il budget cumulativo è 4/6 e la revisione ha consumato zero corse. [Prima epoca](../daniel/giorno-06-B-prima-epoca.md) · [Verifica B a Slano](giorno-07-errori-AB.md).

## Riproduzione dell'audit

Partire dal pacchetto di sviluppo originale estratto, dall'inizializzazione comune e dall'ambiente CPU del progetto. Usare nuove destinazioni dentro `outputs/`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-enhancement.txt
.\.venv\Scripts\python.exe scripts/check_enhancement.py --output outputs/giorno-06-enhancement-ricalcolo
```

Il rapporto automatico riporta `AUTOMATED_CHECKS_PASSED_VISUAL_REVIEW_PENDING`. La revisione visiva è documentata qui e nelle annotazioni di Daniel.
