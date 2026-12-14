# Progetto CV - SeaClear

## Pianificazione P12

- [Piano operativo per Emilio e Daniel](Documenti/piano-operativo.md)
- [Protocollo sperimentale e scelta CPU o Colab](Documenti/protocollo-sperimentale.md)
- [Struttura tecnica e riproducibilità](Documenti/struttura-e-riproducibilita.md)
- [Specifica scientifica del progetto](Documenti/SeaClear.md)

## Controllo dell'ambiente locale

Ambiente verificato il 14 dicembre 2026: Windows, Python 3.13.14 e pip 26.1.2,
PyTorch 2.15.0+cpu, torchvision 0.29.2+cpu, NumPy 2.5.4 e Pillow 13.0.0.
Import e operazione su tensore CPU superati; `pip check` non segnala conflitti.
CUDA non è disponibile in questa installazione CPU; questo controllo non
stabilisce la presenza di altre GPU utilizzabili con altri runtime.

Per ricreare l'ambiente dalla radice del repository, con Python 3.13.14:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-cpu.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/check_environment.py --output Documenti/evidenze/giorno-01-ambiente-venv.json
```

Se `.venv` esiste già, saltare la sua creazione. Non occorre attivarla:
i comandi indicano sempre il suo interprete. Anche nell'IDE selezionare
`.venv/Scripts/python.exe`. La cartella è esclusa da Git.

Il file [requirements-cpu.txt](requirements-cpu.txt) conserva tutte le versioni
installate, comprese le dipendenze indirette, e usa l'indice ufficiale CPU.
La procedura segue le [istruzioni ufficiali PyTorch](https://pytorch.org/get-started/locally/).
Questo è il profilo locale Windows CPU: in Colab mantenere la coppia
PyTorch/torchvision del runtime e registrarne separatamente le versioni.

Il controllo usa la libreria standard e pip, non installa pacchetti e registra Python,
percorso dell'interprete, piattaforma, commit di partenza, versioni e import di
NumPy, Pillow, PyTorch e torchvision, versione di pip ed esito di `pip check`.
Se PyTorch è disponibile, prova un tensore
su CPU e, se disponibile, su CUDA. Un codice di uscita 1 indica dipendenze o
controlli CPU o conflitti da risolvere; il rapporto viene comunque salvato. Una nuova esecuzione
sostituisce il rapporto indicato: usare un altro percorso per confrontare ambienti.

Il controllo finale nella `.venv`, incluso `pip check`, è salvato in
[Documenti/evidenze/giorno-01-ambiente-venv.json](Documenti/evidenze/giorno-01-ambiente-venv.json).
La prova non certifica il segmentatore, il batch sintetico o un runtime Colab.
Il commit nel rapporto identifica la base Git: lo script e le evidenze di questo
incremento devono accompagnarlo nel commit di consegna.
