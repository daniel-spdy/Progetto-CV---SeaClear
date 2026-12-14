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

[requirements-cpu.txt](../../requirements-cpu.txt) fissa le dipendenze del profilo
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

Il comando legge [configs/smoke_synthetic.json](../../configs/smoke_synthetic.json),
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
Dopo la verifica, conservare le evidenze pertinenti nella propria cartella
`Documenti/evidenze/daniel/` o `Documenti/evidenze/emilio/` e
aggiungere la relativa voce al registro, con commit, configurazione, file prodotti
e istruzioni di verifica. Condividere il commit con Emilio; i campioni sintetici
si rigenerano senza trasferimenti separati.

## Google Colab: ambiente e prova sintetica

1. Committare e pubblicare su GitHub l'incremento che contiene il notebook e gli
   script aggiornati. Copiare l'hash completo con `git rev-parse HEAD`.
2. Aprire [Colab](https://colab.research.google.com/), scegliere File → Carica
   notebook e caricare [seaclear_colab.ipynb](../../notebooks/seaclear_colab.ipynb).
   In alternativa aprirlo da GitHub dopo il push.
3. Da Runtime → Cambia tipo di runtime scegliere CPU o GPU. In C01 inserire in
   `CODE_REF` l'hash completo del commit appena pubblicato e indicare il proprio
   nome in `RESPONSIBLE`. Il repository deve essere accessibile dal runtime;
   non inserire credenziali nell'URL o nel notebook.
4. Lasciare `DEVICE_REQUEST="auto"` per usare CUDA quando disponibile, altrimenti
   CPU. `DEVICE_REQUEST="cuda"` richiede invece una GPU utilizzabile e fallisce
   esplicitamente se manca. I rapporti registrano anche il dispositivo reale di
   modello, input e output, nome GPU e memoria quando disponibili.
5. Lasciare `USE_DRIVE=True` in Colab e configurare `DRIVE_SUBDIR` per una cartella
   persistente accessibile anche a Emilio. Autorizzare il montaggio richiesto dal
   servizio ed eseguire C01–C06 in ordine. Con `USE_DRIVE=False`, scaricare ZIP e
   file SHA-256 dalla C06 e verificarne la presenza sul computer prima di chiudere
   il runtime. La cartella `/content` non costituisce un salvataggio persistente.
6. Conservare cartella o ZIP della sessione: `session.json`, `environment.json`,
   `synthetic.json`, configurazione effettiva, log, snapshot del codice e fixture.
   Con Drive viene salvata anche una ricevuta con gli hash dei file copiati, poi
   riletti per verificarne l'integrità. Verificare che Emilio acceda alla cartella.
7. Aggiungere l'esito effettivo al [registro](registro-esperimenti.md) e conservare
   i rapporti nella propria cartella `Documenti/evidenze/daniel/` o
   `Documenti/evidenze/emilio/`, con nomi che distinguano
   sessione e dispositivo. Spuntare Colab nel piano solo dopo una vera esecuzione
   nel servizio e il salvataggio delle evidenze.

Il notebook richiama gli stessi script usati in locale; non installa dipendenze
del profilo Windows CPU. La cella C03b installa le sole integrazioni dichiarate in
[requirements-colab.txt](../../requirements-colab.txt), attualmente `jedi==0.20.2`,
conservando PyTorch/torchvision preinstallati. Salva `runtime-install.json` e il
log dell'installazione; C04 registra anche le versioni di IPython, Jedi e Parso
nel campo `runtime_utilities`. La versione di Jedi è fissata in base al rapporto
originale della seconda prova Colab; le dipendenze indirette effettive vengono
registrate con ciascuna sessione.
Il file Colab non va installato nella `.venv` CPU per queste prove.
Se gli import
falliscono, esaminare `environment.log`; installare solo le utilità mancanti in
una cella dedicata, conservando la coppia PyTorch/torchvision del runtime. Conflitti
preesistenti di `pip check` vengono conservati e segnalati separatamente: prima
delle corse reali vanno esaminati. I risultati con queste note non equivalgono a
un ambiente senza conflitti.

La prova non esegue aggiornamenti dei pesi e non scarica pesi preaddestrati. C05
salva la configurazione effettiva e sincronizza i tempi CUDA. Su CPU il determinismo
è rigoroso; su CUDA è abilitato `warn_only=True` per il backward bilineare, con
avvisi in `synthetic.log`. Questa impostazione è esplicita nel rapporto e non
garantisce identità numerica fra esecuzioni o hardware. Riferimenti:
[determinismo PyTorch](https://docs.pytorch.org/docs/stable/generated/torch.use_deterministic_algorithms.html)
e [risorse e persistenza Colab](https://research.google.com/colaboratory/faq.html).

Dopo un riavvio rieseguire da C01 usando lo stesso commit. Ogni esecuzione genera
un nuovo ID; per verificare la copia precedente, impostare `PREVIOUS_RUN_ID` nella
C07 e rileggerne gli hash. Questa rilettura verifica i file salvati, non la ripresa
di un training: checkpoint e ripresa saranno implementati al giorno 3.

### Verifica locale del notebook

Non richiede Jupyter: compila le celle Python, ne esegue il percorso locale,
controlla copia e rilettura dei file e confronta la loss CPU con il riferimento.

```powershell
.\.venv\Scripts\python.exe scripts/check_colab_notebook.py
```

Rapporto e log vengono salvati in `outputs/verifiche/`. L'esecuzione locale non
certifica Colab, il montaggio Drive o il percorso CUDA. I risultati di questa
preparazione sono nel registro, non nel README.
