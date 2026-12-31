# SeaClear — guida passo per passo per provare il progetto

**Se vuoi fare la tua prima prova personale su Colab, inizia dal punto 1 e arriva al punto 3.** Poi segui il punto 4 per rifare le tabelle in VS Code e capire cosa significano. Il punto 5 serve per ripetere anche il notebook in locale.

Nella tua copia VS Code esiste già una prova su CPU: il notebook del Giorno 14 ha rifatto 500 mappe di punteggi e 500 maschere identiche alle originali. Daniel ha poi verificato lo stesso percorso su Google Colab. I passaggi qui sotto ti permettono di rifarlo con **il tuo account Google** e tenere una prova tua. [Prova di Emilio in locale](Documenti/evidenze/emilio/giorno-14-prova-notebook.md) · [Prova di Daniel in Colab](Documenti/evidenze/daniel/giorno-11-lokrum-colab-esito.md).

| Cosa vuoi controllare | Dove lo fai | Cosa ottieni |
| --- | --- | --- |
| Far produrre al programma le maschere dei rifiuti | Colab, punti 1–3 | Cinque uscite per ciascuna delle 100 foto di Lokrum e un confronto con le risposte ufficiali. |
| Rifare il voto e capire gli errori | Terminale PowerShell di VS Code, punto 4 | IoU, Dice, precisione, richiamo, falsi allarmi e galleria. |
| Far girare anche il notebook sul tuo computer | Terminale di VS Code, punto 5 | Una nuova copia del notebook con le risposte già visibili. |

In tutte le prove si usano i **pesi già addestrati**, cioè i numeri salvati del modello. Le immagini, le impostazioni del test e i risultati ufficiali rimangono i riferimenti del confronto.

## 1. In VS Code, prepara i file da portare su Colab

1. Apri la cartella del progetto in VS Code. Nel menu **Terminale**, apri un nuovo terminale PowerShell. Esegui `Get-Location` e controlla di essere nella radice: devi vedere `README.md`, `scripts` e `notebooks`. Il nome della cartella può essere diverso fra i due computer, per esempio `Progetto CV - SeaClear`.
2. Ricomponi il pacchetto di avvio. Il repository salva lo ZIP in più pezzi e questo comando li riunisce. Se lo ZIP esiste già, lo script controlla che sia quello giusto e ti stampa il percorso.

   ```powershell
   python scripts/colab_archive_parts.py restore outputs/colab/avvio-lokrum-ABC.zip.parts.json
   ```

   Per ricomporre lo ZIP bastano i componenti inclusi in Python. Se `python` non è disponibile ma hai già l'ambiente del progetto, usa `.\.venv\Scripts\python.exe`. Non occorre creare `.venv-data` prima di questo punto: l'ambiente dati si prepara al punto 4.
3. Tieni a portata di mano questi **tre file**. Puoi usare la ricerca file di VS Code o aprire le due cartelle in Esplora file.

   | File | Dove lo usi |
   | --- | --- |
   | [`notebooks/seaclear_lokrum.ipynb`](notebooks/seaclear_lokrum.ipynb) | Lo apri in Colab. È il foglio con le istruzioni da eseguire. |
   | `outputs/colab/avvio-lokrum-ABC.zip` | Lo carichi quando lo chiede una cella. Contiene foto, pesi, codice e risposte per controllare la prova. Pesa circa **155 MB**. |
   | [`outputs/colab/avvio-lokrum-ABC.zip.sha256`](outputs/colab/avvio-lokrum-ABC.zip.sha256) | Lo carichi insieme allo ZIP. Contiene l'**impronta** con cui il notebook verifica il file. |

   Carica lo ZIP intero. I file `.part001`, `.part002` e `.parts.json` servono al comando di ricomposizione. Il pacchetto `pacchetto-lokrum-valutazione.zip` serve invece più avanti, per dare un voto alle maschere.

## 2. In Google Colab, esegui le sei celle

1. Vai su [Google Colab](https://colab.research.google.com/) e accedi con il tuo account. Da **File → Carica notebook** (**Upload notebook**), seleziona `notebooks/seaclear_lokrum.ipynb`. [Istruzioni di Google per caricare un notebook](https://research.google.com/colaboratory/faq.html).
2. Apri **Runtime → Cambia tipo di runtime** (**Change runtime type**). Scegli **CPU**, oppure **Nessun acceleratore** se l'interfaccia usa questa dicitura. Mantieni le impostazioni iniziali del notebook. `DEVICE_REQUEST` usa `cpu` e `PREVIOUS_SESSION_PATH` è vuoto per iniziare una sessione nuova. [Notebook della campagna finale](notebooks/seaclear_lokrum.ipynb).
3. Fai clic sul pulsante **▶** a sinistra della prima cella di codice. Aspetta che finisca, poi passa alla cella successiva. Le righe di solo testo sono titoli e spiegazioni. Per la prima volta conviene andare **una cella alla volta**, seguendo questa tabella.

| Cella | Cosa devi fare | Cosa dovresti vedere |
| ---: | --- | --- |
| 1. Avvio | Premi ▶ nella prima cella, che inizia con `from pathlib import Path`. | `Ambiente: Colab`. |
| 2. Pacchetto e destinazione persistente | Premi ▶. Quando Colab chiede di collegare Drive, scegli il tuo account e autorizza il notebook del progetto. Al selettore dei file, scegli **insieme lo ZIP di avvio e il suo `.zip.sha256`**. | Una campagna chiamata `p12-cpu-v1-final-v1-lokrum`, **100 RGB** e i percorsi di lavoro e salvataggio. |
| 3. Dipendenze e dispositivo | Premi ▶ e lascia che finisca di preparare le librerie nell'ambiente Colab. | Il controllo delle librerie si conclude senza errori. |
| 4. Inferenza dai soli RGB | Premi ▶ e aspetta il calcolo. | `PASSED`, `images: 100`, `optimizer_updates: 0` e `Dispositivo effettivo: cpu`. Vedi anche i tempi per A, B e C. |
| 5. Confronto con le predizioni consegnate | Premi ▶ per confrontare i nuovi risultati con quelli di riferimento. | `Confronto: PASSED`, cinque metodi, modalità `exact` o `numerical`, differenza massima e numero di pixel con classe cambiata. |
| 6. Salvataggio verificato e ripartenza | Premi ▶ e aspetta anche qui la fine. La cella copia i risultati su Drive e li rilegge per controllarli. | Un `run_id` che inizia con `lokrum-replay-`, il percorso dello ZIP e `colab_execution_verified: true`. |

La richiesta di Drive serve perché i file di lavoro di Colab stanno su un computer temporaneo. Questo notebook salva la copia da conservare in **Il mio Drive → SeaClear → outputs**. [Come funziona il collegamento a Drive](https://colab.research.google.com/notebooks/io.ipynb).

## 3. Controlla se la tua prova Colab è riuscita

Segnati il **`run_id`** dell'ultima cella, per sapere quale prova hai fatto tu. Apri Google Drive in un'altra scheda e cerca la **cartella**, il relativo **`.zip`** e il **`.zip.sha256`** accanto, tutti con lo stesso nome di sessione. Nella cartella puoi aprire `session.json`, `predictions/report.json` e `predictions/comparison.json`.

| Scritta o numero | Come leggerlo |
| --- | --- |
| `status: PASSED` | Il controllo a cui appartiene quella scritta è riuscito. L'ultimo `PASSED` con il salvataggio su Drive è quello che ti serve per documentare la prova completa. |
| `images: 100`, `comparisons: 500` | Abbiamo 100 foto per ciascuna delle cinque uscite. Quindi 500 confronti, con una mappa `.npy` di punteggi e una maschera `.png` per ogni confronto. |
| `device: cpu`, `optimizer_updates: 0` | Il calcolo è stato eseguito sulla CPU usando pesi già pronti. Il contatore degli aggiornamenti del modello è rimasto a zero. |
| `comparison_mode: exact` | Le risposte coincidono esattamente con il riferimento, come nella prova locale di Emilio. |
| `comparison_mode: numerical` | Colab può avere versioni diverse delle librerie. Il controllo accetta differenze dei punteggi fino a **0,0001** e controlla che eventuali cambi di classe siano vicini alla soglia. Guarda l'esito del controllo per sapere se rientrano nei limiti. |
| `colab_execution_verified: true` | La sessione è stata salvata come esecuzione Colab. Nelle prove locali questo campo vale `false`. |

**Esempio.** Nel Colab di Daniel la differenza massima nei punteggi è stata circa `0,0000087`. Sono cambiati 11 pixel di classe. Il controllo successivo con le annotazioni ha mostrato che quegli 11 pixel erano tutti fuori dalla parte usata per il voto. **La tua prova può dare numeri diversi.** La regola è leggere il tuo `PASSED` e conservare il tuo rapporto. Il confronto del notebook controlla che si riesca a ripetere la prova. Per capire *quanto il modello trovi bene i rifiuti*, serve il voto del punto 4. [Differenze della prova di Daniel](Documenti/evidenze/daniel/giorno-11-lokrum-colab-esito.md) · [Verifica dei pixel cambiati](Documenti/evidenze/emilio/giorno-12-lokrum/replay-colab.json).

Per mostrare la prova al professore puoi tenere aperta questa scheda Colab già eseguita, oppure scaricare il file `.ipynb` dal menu **File** e riaprirlo in VS Code. Conserva anche lo ZIP della sessione con il suo checksum se vuoi controllarlo in seguito. [Download del notebook secondo Google](https://research.google.com/colaboratory/faq.html).

### Se una cella si ferma

| Cosa vedi | Cosa controllare |
| --- | --- |
| `Caricare insieme un solo ZIP e il suo file SHA-256` oppure `SHA-256 del pacchetto non valido` | Controlla che i due nomi inizino entrambi con `avvio-lokrum-ABC.zip`. Ricomponi lo ZIP dal terminale con il comando del punto 1 e seleziona i due file insieme. |
| Errore nel montaggio o nel salvataggio su Drive | Controlla l'account scelto, il permesso concesso e lo spazio disponibile. Se il calcolo è finito ma manca la copia finale, conserva il messaggio dell'ultima cella. Puoi usare la prova in VS Code del punto 5 se Drive resta indisponibile. |
| Conflitti di librerie oppure `OpenCV risulta importato` | Parti da un runtime nuovo e ripeti dalla prima cella. La cella **Dipendenze e dispositivo** prepara le librerie nell'ordine previsto e stampa i conflitti. |
| `Scegliere una destinazione nuova` oppure output già presente | Se stai usando la stessa sessione, riparti dalla prima cella per avere un nuovo `run_id` e ripeti le celle nell'ordine. Tieni la sessione precedente come prova di ciò che è successo. |
| `FAILED`, scarto oltre la tolleranza o errore durante l'inferenza | Segnati il nome della cella, il messaggio completo dalla prima riga di errore, il dispositivo e le versioni stampate. Le soglie e il limite del confronto restano quelli fissati. |

[Problemi di Google Drive e runtime](https://research.google.com/colaboratory/faq.html) · [Sequenza completa della campagna](Documenti/consegna.md#riproduzione-dellinferenza-in-colab).

## 4. In VS Code, rifai e leggi i risultati ufficiali

In questa prova fai rifare la **correzione del compito**. Prendi le risposte originali di Daniel e le confronti con le maschere di riferimento preparate da Emilio. I due pacchetti sono disponibili in Git, il primo in parti da ricomporre e il secondo già intero. Puoi fare questo controllo anche mentre Colab non è aperto. [Istruzioni per il ricalcolo](Documenti/consegna.md#metriche-senza-addestramento).

1. Usa il terminale PowerShell dalla radice. Se `.venv-data\Scripts\python.exe` è già presente, passa al punto 2. Su una copia nuova, con Python installato, prepara l'ambiente dati. È la cartella con le librerie per aprire immagini e rifare tabelle.

   ```powershell
   python -m venv .venv-data
   .\.venv-data\Scripts\python.exe -m pip install -r requirements-data.txt
   ```

2. Ricomponi lo ZIP delle predizioni ufficiali, estrai i due pacchetti in una cartella nuova e lancia il ricalcolo. Quando copi le righe, eseguile in ordine. Il piccolo segno alla fine delle righe del valutatore è il carattere che fa proseguire il comando alla riga dopo in PowerShell.

   ```powershell
   .\.venv-data\Scripts\python.exe scripts/colab_archive_parts.py restore outputs/consegna-emilio-lokrum.zip.parts.json
   $provaSeaClear = Join-Path 'outputs' ('test-metriche-lokrum-' + (Get-Date -Format yyyyMMdd-HHmmss))
   New-Item -ItemType Directory -Path $provaSeaClear -ErrorAction Stop | Out-Null
   Expand-Archive -LiteralPath 'outputs/consegna-emilio-lokrum.zip' -DestinationPath "$provaSeaClear/risposte"
   Expand-Archive -LiteralPath 'outputs/p12-cpu-v1-final-v1-lokrum/pacchetto-lokrum-valutazione.zip' -DestinationPath "$provaSeaClear/target"
   .\.venv-data\Scripts\python.exe scripts/evaluate_final_campaign.py `
     --split test `
     --data-root "$provaSeaClear/target" `
     --predictions "$provaSeaClear/risposte" `
     --output "$provaSeaClear/risultati"
   ```

   Il valutatore verifica lo ZIP di riferimento anche nel suo percorso originale in `outputs/p12-cpu-v1-final-v1-lokrum/`. Tienilo lì dopo averlo estratto. Se il comando arriva alla fine senza errori, apri la cartella nuova `test-metriche-lokrum-.../risultati` in VS Code. Puoi usare `Invoke-Item "$provaSeaClear/risultati"` nello stesso terminale.
3. Apri i risultati in quest'ordine.

   | File | Cosa guardare |
   | --- | --- |
   | `rapporto.json` | `status: PASSED`, `images: 100`, `site: Lokrum`. Questo conferma che il calcolo ha usato il test giusto. |
   | `globali.csv` | Cerca le righe `A_RAW`, `B_ENHANCED` e `ALL_DEBRIS`. La colonna `iou` è il voto sulla sovrapposizione delle maschere. Le colonne `bio_fp_rate` e `robot_fp_rate` dicono quanti punti validi di organismi e robot vengono scambiati per rifiuti. |
   | `galleria.jpg` | Guarda `seaclear_03560` per i pesci e `seaclear_03321` per il cavo e la gamba del robot. Il **rosa** mostra i falsi allarmi. |
   | `domini.csv` e `dimensioni.csv` | Confronta telecamere e dimensioni. Controlla anche quanti punti sono stati valutati e quali tipi sono presenti. Una telecamera con soli punti di rifiuto valutati può avere un voto altissimo colorandoli tutti. |
   | `q3-sintesi.csv` e `q3-curve.csv` | Sono la prova dei punti incerti. `coverage` dice quanti punti sono stati tenuti. `risk` dice quanti dei punti tenuti sono errori. |

### Come capire il voto in un minuto

**Se confronti gli hash dei risultati:** non è necessario ottenere otto
impronte uguali su qualunque computer. I terminatori di riga dei CSV,
l'hash del sorgente nel rapporto e le ultime cifre delle tre average
precision possono differire come nelle verifiche già registrate.
Conteggi, soglie, campioni e conclusioni devono coincidere; non cambiare
parametri per ottenere un confronto favorevole.
[Differenze documentate nel ricalcolo di Daniel](Documenti/evidenze/daniel/giorno-15-ricezione-valutazione.md).

| Metodo a Lokrum | IoU | Organismi chiamati rifiuto | Parti del robot chiamate rifiuto |
| --- | ---: | ---: | ---: |
| A RAW, foto originali | 57,83% | 84,38% | 99,48% |
| B Enhanced, foto corrette | 58,20% | 100% | 100% |
| Tutto-rifiuto, regola di controllo | 58,20% | 100% | 100% |

Un falso allarme è un punto che il programma colora come rifiuto mentre il riferimento dice organismo o robot. La **IoU** considera i punti colorati bene, quelli colorati di troppo e quelli di rifiuto lasciati fuori. Nel test, B colora come rifiuto **tutti i punti che possiamo valutare**. Si vede dalla riga tutto-rifiuto, che ha i suoi stessi numeri. Il piccolo vantaggio su A va quindi letto insieme ai falsi allarmi. Questo è il risultato da mostrare al prof.

Per il confronto aggiuntivo, **C media** ottiene **57,07%**, sotto le due singole viste di C. Inoltre, mettendo da parte i punti che credevamo più incerti con le regole scelte su Slano, su Lokrum la quota di errori nei punti mantenuti è aumentata. I risultati qui sotto riportano i numeri ufficiali e l'esempio passo per passo. [CSV ufficiale](Documenti/evidenze/emilio/giorno-12-lokrum/globali.csv) · [Galleria ufficiale](Documenti/evidenze/emilio/giorno-12-lokrum/galleria.jpg) · [Spiegazione in parole semplici](SEACLEAR-IN-PAROLE-SEMPLICI.md#i-nostri-risultati-sono-buoni).

### Facoltativo — controlla anche lo ZIP del tuo Colab sul computer

Scarica da Drive lo ZIP della **tua** sessione e il `.zip.sha256` abbinato. Mettili entrambi nella cartella locale `outputs/colab/` mantenendo i nomi originali. Nello stesso terminale in cui hai fatto il punto 4, esegui questo comando e incolla il nome del file ZIP quando te lo chiede, compresa l'estensione `.zip`.

```powershell
$zipPersonaleSeaClear = Read-Host 'Nome dello ZIP scaricato da Drive'
.\.venv-data\Scripts\python.exe scripts/verify_colab_campaign.py `
  --archive "outputs/colab/$zipPersonaleSeaClear" `
  --official-predictions "$provaSeaClear/risposte" `
  --output "$provaSeaClear/verifica-colab.json"
```

Cerca `PASSED`, `independent_comparisons: 500` e `session.colab_execution_verified: true` nel nuovo JSON. Lo script ricontrolla la ricevuta e le predizioni usando il riferimento ufficiale. Per ripeterlo nella stessa cartella, scegli un nome di output diverso. [Verifica realizzata sulla sessione di Daniel](Documenti/evidenze/daniel/giorno-11-lokrum-colab-esito.md#verifica-indipendente).

## 5. Facoltativo — esegui di nuovo il notebook solo in VS Code

Su questo computer hai già l'ambiente `.venv` con il modello e Jupyter. Il comando qui sotto parte dallo stesso ZIP di avvio di Colab, controlla il suo SHA e lancia una copia del notebook in un ambiente Jupyter nuovo. Le predizioni sono salvate in una cartella della nuova prova dentro `outputs/`.

1. Prima esegui il punto 1. Poi apri **un nuovo terminale PowerShell** in VS Code, sempre dalla radice del progetto.
2. Incolla e lancia questo blocco.

   ```powershell
   $radiceSeaClear = (Get-Location).Path
   $provaLocaleSeaClear = Join-Path $radiceSeaClear ('outputs/test-lokrum-vscode-' + (Get-Date -Format yyyyMMdd-HHmmss))
   $avvioSeaClear = Join-Path $radiceSeaClear 'outputs/colab/avvio-lokrum-ABC.zip'
   $improntaSeaClear = (Get-Content -Raw -LiteralPath "$avvioSeaClear.sha256").Trim().Split()[0]
   if ((Get-FileHash -LiteralPath $avvioSeaClear -Algorithm SHA256).Hash -ine $improntaSeaClear) {
     throw 'Impronta del pacchetto diversa. Ricomponi lo ZIP dal punto 1.'
   }
   New-Item -ItemType Directory -Path $provaLocaleSeaClear -ErrorAction Stop | Out-Null
   $env:SEACLEAR_DEVICE = 'cpu'
   $env:SEACLEAR_PREVIOUS_SESSION = ''
   $env:SEACLEAR_INFERENCE_WORKSPACE = Join-Path $provaLocaleSeaClear 'workspace'
   $env:SEACLEAR_PERSISTENT_ROOT = Join-Path $provaLocaleSeaClear 'persistent'
   Expand-Archive -LiteralPath $avvioSeaClear -DestinationPath $env:SEACLEAR_INFERENCE_WORKSPACE
   $copiaNotebookSeaClear = Join-Path $provaLocaleSeaClear 'notebook-eseguito.ipynb'
   Copy-Item -LiteralPath 'notebooks/seaclear_lokrum.ipynb' -Destination $copiaNotebookSeaClear
   .\.venv\Scripts\jupyter-execute.exe --kernel_name=python3 --timeout=900 --inplace $copiaNotebookSeaClear
   ```
3. Apri in VS Code `outputs/test-lokrum-vscode-.../notebook-eseguito.ipynb`. Le risposte sono visibili sotto le sei celle. Dentro `persistent/` trovi anche la sessione salvata. Qui `Ambiente: locale` e `colab_execution_verified: false` sono corretti. Se usi lo stesso ambiente CPU già collaudato, cerca `Confronto: PASSED`, modalità `exact` e **zero pixel con classe cambiata**. [Cosa aveva verificato la prova locale del Giorno 14](Documenti/evidenze/emilio/giorno-14-prova-notebook.md#prova-del-18-dicembre-2026).

## Hai finito quando puoi mostrare queste cose

- [ ] Il **tuo notebook Colab** ha completato tutte le celle. Hai annotato il `run_id` e trovi ZIP e SHA sul tuo Drive.
- [ ] Hai ottenuto le tabelle da VS Code. Sai aprire `globali.csv` e spiegare la riga tutto-rifiuto.
- [ ] Sai trovare nella galleria i pesci e le parti del robot chiamati rifiuto.
- [ ] Per la demo, hai già aperto la prova eseguita, la sezione «Valutazione e risultati» della relazione e la galleria. La presentazione richiede circa tre minuti. Upload e calcolo si possono fare prima.

[Scaletta della demo](Documenti/demo.md) · [Relazione finale](output/pdf/relazione-seaclear.pdf).
