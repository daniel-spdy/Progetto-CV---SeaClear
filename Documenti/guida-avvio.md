# Guida di avvio e verifica SeaClear

Tutti i comandi vanno eseguiti dalla radice del repository.

## Ambiente locale CPU

Dalla radice del repository, con Python 3.13.14 su Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.\.venv\Scripts\python.exe scripts/check_environment.py --output outputs/verifiche/ambiente-locale.json
```

Se `.venv` esiste già, saltare la sua creazione. Non occorre attivarla:
i comandi indicano sempre il suo interprete. Anche nell'IDE selezionare
`.venv/Scripts/python.exe`. La cartella è esclusa da Git.

[requirements-cpu.txt](../requirements-cpu.txt) fissa le dipendenze del profilo
Windows CPU e l'indice ufficiale di installazione. La procedura segue le
[istruzioni PyTorch](https://pytorch.org/get-started/locally/).
In Colab mantenere la coppia PyTorch/torchvision del runtime e registrarne
separatamente le versioni.

Lo script registra interprete, piattaforma, versioni, import, esito di `pip check`
e verifica dei tensori sui dispositivi disponibili. Non installa pacchetti.
Un codice di uscita 1 indica controlli da risolvere; il rapporto viene comunque
salvato. Le verifiche locali non certificano un runtime Colab.

## Prova sintetica

Con la `.venv` pronta, dalla radice del repository:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --report outputs/verifiche/batch-sintetico.json
```

Il comando legge [configs/smoke_synthetic.json](../configs/smoke_synthetic.json),
genera i campioni in `outputs/day1-synthetic-cpu/` e verifica lettura, modello,
loss e gradienti senza aggiornare i pesi o utilizzare dati reali.
Configurazione, criteri di verifica, limiti ed evidenze salvate sono descritti
nel [registro](registro-esperimenti.md).

Per la verifica di Emilio:

```powershell
.\.venv\Scripts\python.exe scripts/check_synthetic.py --responsible "Emilio Pascadopoli" --report outputs/verifiche/batch-sintetico-emilio.json
```

`outputs/` contiene artefatti rigenerabili ed è esclusa da Git. Una nuova esecuzione
sostituisce il rapporto indicato e rigenera i file sintetici con gli stessi nomi.
Dopo la verifica, conservare le evidenze pertinenti in `Documenti/evidenze/` e
aggiungere la relativa voce al registro, con commit, configurazione, file prodotti
e istruzioni di verifica. Condividere il commit con Emilio; i campioni sintetici
si rigenerano senza trasferimenti separati.
