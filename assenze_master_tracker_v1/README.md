# Assenze Master Tracker

Applicazione web locale per gestire le presenze degli alunni di uno o più master, con calcolo automatico delle ore frequentate, delle assenze e del residuo rispetto al monte ore.

## Prerequisiti

- Windows 10/11
- Python 3.11 o superiore, installato con l'opzione **"Add Python to PATH"** attiva
- Un browser web moderno (Edge, Chrome, Firefox)

Verifica che Python sia disponibile aprendo PowerShell e digitando:

```
python --version
```

Deve rispondere con `Python 3.11.x` o superiore.

## Installazione

1. Doppio clic su `setup.bat`. Il comando crea un virtual environment in `.venv/` e installa Flask, SQLAlchemy e openpyxl.
2. Attendi il messaggio `Setup completato.` e chiudi la finestra.

L'installazione è da eseguire una sola volta.

## Avvio dell'applicazione

Doppio clic su `avvia.bat`. Il server parte su `http://127.0.0.1:5000` e il browser predefinito si apre automaticamente sulla home.

Per fermare l'app chiudi la finestra del terminale oppure premi `Ctrl+C`.

## Primo avvio

Alla prima esecuzione viene creato il file `data/db.sqlite` con un master di esempio (`Master Demo`), un piccolo elenco di alunni fittizi e qualche lezione compilata, così da vedere subito le funzionalità. Il master demo si può cancellare dall'interfaccia quando non serve più.

Per saltare il seed demo, avvia il server con variabile d'ambiente `SEED_DEMO=0`.

## Struttura dati

Il modello si articola su quattro entità:

- **Master**: un corso. Ha un nome, una descrizione e un monte ore totale.
- **Alunno**: partecipante di un master, identificato da nome, cognome, email e matricola.
- **Lezione**: data di una giornata di corso per un master. Ogni master ha il suo calendario di lezioni.
- **Presenza**: registrazione degli orari di un alunno per una lezione. Quattro timestamp: Ingresso mattina, Uscita mattina, Ingresso pomeriggio, Uscita pomeriggio.

### Calcolo ore e assenze

Le ore frequentate in un giorno sono la somma `(uscita_am - ingresso_am) + (uscita_pm - ingresso_pm)`. Se una delle due sessioni ha timestamp incompleti (solo entrata o solo uscita) quella mezza giornata non viene conteggiata. Se per una lezione non esiste alcuna presenza o tutti i timestamp sono nulli, il giorno è conteggiato come assenza intera.

Il report per alunno mostra: ore frequentate totali, ore mancanti al monte ore, percentuale di completamento, numero di assenze.

## Export e import

Dalla dashboard di un master puoi esportare e reimportare l'intero stato in un file `.xlsx`:

- **Export**: produce un file con fogli separati (`Master`, `Alunni`, `Lezioni`, `Presenze`, `Timesheet`). Il foglio `Timesheet` replica il formato classico a 4 righe per alunno, una colonna per data.
- **Import**: ricarica master, alunni, lezioni e presenze sovrascrivendo il master selezionato. Utile per backup/ripristino o per inizializzare un'installazione vuota.

## Dove sono i dati

- Database SQLite: `data/db.sqlite`
- Esportazioni generate dall'utente: cartella scelta al download

Per fare un backup manuale basta copiare il file `data/db.sqlite`.

## Disinstallazione

Cancella la cartella `.venv/` per rimuovere le dipendenze Python. I dati restano in `data/db.sqlite`: cancella anche `data/` se vuoi ripartire da zero.
