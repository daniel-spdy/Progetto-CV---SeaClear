# Giorno 13 — conferma congiunta di conclusioni e limiti

Il 17 dicembre 2026 Daniel ha rivisto il contributo di Emilio consegnato
nel commit `657e298926f374609b0728c63423da874b4c7846` e ha confermato
esplicitamente nella conversazione: «sisi confermo anche io».

La [nota di Emilio](../emilio/giorno-13-errori-e-limiti.md) dichiara
coerenti figure, tabelle e conclusioni con il ricontrollo di Daniel e
presenta il testo dei limiti per la conferma congiunta. La
[nota di Daniel](giorno-13-interpretazione-finale.md) completa la
discussione di correzione, costo, media e incertezza.

Le conclusioni condivise sono:

- B supera A di 0,3738 punti percentuali di IoU su Lokrum, coincidendo
  con il riferimento tutto-rifiuto sul supporto valido. Il vantaggio di
  richiamo si accompagna al 100% di falsi positivi su organismi e robot.
- La media C ha IoU inferiore alle due viste singole. I tre tagli Q3
  fissati su Slano aumentano il rischio sui pixel mantenuti di Lokrum;
  l'AURC dell'entropia resta leggermente migliore del casuale lungo
  l'intera curva.
- Confronti per telecamera e dimensione devono riportare denominatori
  e composizione del supporto. Il test copre soltanto il 3,01% dei pixel
  originali con annotazioni valide e un singolo sito tenuto fuori, senza
  repliche di addestramento o gruppi interni indipendenti confermati.
- I tempi riguardano il dispositivo e la pipeline misurati. Il replay
  Colab conferma la portabilità; gli 11 pixel diversi sono ignorati e
  non alterano le metriche ufficiali.

Il [ricontrollo successivo](giorno-14/verifica.json) conferma gli otto
artefatti finali, i file congelati e i denominatori per telecamera e tipo
di frame discussi da Emilio. Le osservazioni qualitative e i riferimenti
alle categorie COCO rimangono documentati nella sua nota e nella galleria.

La verifica congiunta del giorno 13 è chiusa. Nessun parametro o metodo
viene modificato. La firma della checklist di riproducibilità, la relazione
completa e la prova incrociata del notebook restano attività successive.
