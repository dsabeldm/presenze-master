# Manuale Utente — Gestione Presenze Master

## Avvio dell'applicazione

### Versione distribuibile (consigliata)
Fai doppio clic su `dist/PresenzeMaster.exe`.

Al primo avvio viene creato automaticamente il file `presenze_master.db` nella stessa cartella dell'eseguibile. Questo file contiene tutti i tuoi dati — **non eliminarlo**.

### Versione sviluppo (da codice sorgente)
Dalla cartella `presenze-master/`:
```
python -m presenze_master.main
```

---

## Struttura dell'interfaccia

```
┌─────────────────────────────────────────────────────┐
│  Gestione Presenze Master    [Esporta tutto] [Importa]│
├──────────────┬──────────────────────────────────────┤
│   MASTER     │  Studenti | Sessioni | Presenze | Report│
│  ─────────   │                                      │
│  Master AI   │  (contenuto del tab selezionato)     │
│  Master UX   │                                      │
│  ─────────   │                                      │
│  [+ Nuovo]   │                                      │
│  [Rinomina]  │                                      │
│  [Elimina]   │                                      │
└──────────────┴──────────────────────────────────────┘
```

- **Sidebar sinistra**: lista dei master. Clicca su un nome per selezionarlo.
- **Area principale**: 4 tab per gestire i dati del master selezionato.
- **Header**: pulsanti per backup globale (tutti i master).

---

## Gestione dei master

### Creare un nuovo master
1. Clicca **+ Nuovo** nella sidebar
2. Compila:
   - **Nome master** — es. "Master AI 2026"
   - **Monte ore totali** — ore complessive del corso (es. 400)
   - **Soglia %** — percentuale minima per superare il master (default 80)
3. Clicca **Salva**

### Modificare nome/ore/soglia
1. Seleziona il master dalla sidebar
2. Clicca **Rinomina**
3. Modifica i campi e salva

### Eliminare un master
1. Seleziona il master
2. Clicca **Elimina** — attenzione: vengono eliminati anche tutti gli studenti, le sessioni e le presenze associate

---

## Tab Studenti

Gestione degli iscritti al master selezionato.

### Aggiungere uno studente
1. Clicca **+ Aggiungi studente**
2. Inserisci cognome, nome e (opzionale) matricola
3. Clicca **Aggiungi**

### Rimuovere uno studente
1. Clicca sulla riga dello studente per selezionarlo (si evidenzia in blu)
2. Clicca **Rimuovi selezionato**
3. Conferma — vengono eliminate anche tutte le presenze associate

La colonna **Matricola** è opzionale e viene inclusa nell'export Excel.

---

## Tab Sessioni

Gestione delle giornate del corso.

### Aggiungere una sessione
1. Clicca **+ Aggiungi sessione**
2. Compila:
   - **Data** — formato `AAAA-MM-GG`, es. `2026-01-10`
   - **Ora inizio** — default `09:00`
   - **Uscita pranzo** — default `13:00`
   - **Rientro pranzo** — default `14:00`
   - **Ora fine** — default `18:00`
3. Clicca **Salva**

### Modificare gli orari di una sessione
1. Seleziona la sessione dalla lista
2. Clicca **Modifica**
3. Aggiorna i campi e salva

### Rimuovere una sessione
1. Seleziona la sessione
2. Clicca **Rimuovi** — vengono eliminate anche le presenze di quella giornata

---

## Tab Presenze

Registrazione delle presenze giornaliere.

### Aprire una giornata
Seleziona la data dal menu a tendina in alto. Viene mostrata la griglia con tutti gli studenti.

### Compilare la griglia

Le colonne sono **Cognome**, **Nome**, **Matricola**, **Ingresso**, **Usc. pranzo**, **Rien. pranzo**, **Uscita**, **Assente**. Clicca su Cognome, Nome o Matricola per ordinare la lista.

Per ogni studente, i 4 campi orario mostrano i valori default della sessione come testo segnaposto (grigio). Modifica solo i valori che differiscono dal default:

| Situazione | Cosa fare |
|---|---|
| Presente con orari standard | Lascia i campi com'erano (pre-riempiti dal default) |
| Arrivato in ritardo / uscito prima | Modifica il campo corrispondente |
| Pausa pranzo diversa | Modifica uscita/rientro pranzo |
| Assente tutta la giornata | Spunta **Assente** — i campi si disabilitano automaticamente |

**Regole di calcolo:**
- Le ore vengono calcolate come `(uscita − ingresso) − (rientro pranzo − uscita pranzo)`
- Se ingresso o uscita sono vuoti → 0 ore per quella sessione (equivale ad assente)
- Se **Assente** è spuntato → 0 ore indipendentemente dagli orari

**Formato orari:** usa sempre `HH:MM` (es. `09:30`). Formati non validi vengono rifiutati al salvataggio con un messaggio di errore.

> **Modifiche non salvate:** se cambi sessione senza aver salvato, l'app chiede conferma prima di scartare le modifiche.

### Salvare le presenze
Clicca **Salva** per confermare tutte le modifiche della giornata corrente.

---

## Tab Report

Riepilogo automatico per tutti gli studenti del master.

| Colonna | Significato |
|---|---|
| Ore fatte | Totale ore effettivamente presenti |
| Monte ore | Ore totali del corso |
| % presenza | Ore fatte / Monte ore × 100 |
| Esito | ✓ Promosso se % ≥ soglia, ✗ Non promosso altrimenti |

Clicca **Aggiorna** per ricalcolare dopo aver salvato nuove presenze.

### Esportare il report in Excel
1. Clicca **Esporta Report Excel**
2. Scegli dove salvare il file `.xlsx`

Il file contiene più fogli:
- **Report** — tabella riepilogativa con esito per studente
- **Registro** — griglia dettagliata con tutti gli orari
- **Studenti** — anagrafica
- **Sessioni** — elenco giornate con orari

---

## Backup e spostamento dati

### Esportare un backup completo (tutti i master)
1. Clicca **Esporta tutto** in alto a destra
2. Salva il file `.xlsx` — contiene tutti i master, tutti gli studenti e tutte le presenze

### Importare un backup
1. Clicca **Importa**
2. Seleziona il file `.xlsx` esportato in precedenza
3. I dati vengono aggiunti/aggiornati nel database corrente

### Spostare l'app su un altro PC
Copia entrambi i file nella stessa cartella sul nuovo PC:
- `PresenzeMaster.exe`
- `presenze_master.db`

In alternativa: copia solo `PresenzeMaster.exe`, avviala (crea un db vuoto), poi usa **Importa** per ripristinare i dati dal backup `.xlsx`.

---

## Ricompilare l'eseguibile

Se modifichi il codice sorgente e vuoi aggiornare il `.exe`:
```
build.bat
```
oppure:
```
pyinstaller presenze_master.spec --clean
```

Il nuovo `PresenzeMaster.exe` viene generato nella cartella `dist/`.
