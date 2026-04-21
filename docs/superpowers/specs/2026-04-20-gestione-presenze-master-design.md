# Gestione Presenze Master — Design Spec

**Data:** 2026-04-20  
**Stato:** Approvato

---

## Panoramica

Applicazione desktop locale per la gestione delle presenze di studenti in corsi master. Supporta più master indipendenti (classi), tracciamento orario giornaliero con pausa pranzo, calcolo automatico delle ore effettive e report di superamento basato su una soglia configurabile.

---

## Stack tecnologico

| Componente | Tecnologia |
|---|---|
| GUI | Python + CustomTkinter |
| Database | SQLite (file `.db` locale) |
| Export/Import | openpyxl (Excel `.xlsx`) |
| Packaging | PyInstaller → singolo `.exe` |

**Prerequisiti di sviluppo (non richiesti sull'exe finale):**
```
pip install customtkinter openpyxl pyinstaller
```

---

## Modello dati

### Tabella `classes`
| Campo | Tipo | Note |
|---|---|---|
| id | INTEGER PK | |
| nome | TEXT | Nome del master |
| monte_ore | REAL | Ore totali previste (es. 400) |
| soglia_percentuale | REAL | Default 80.0 |

### Tabella `students`
| Campo | Tipo | Note |
|---|---|---|
| id | INTEGER PK | |
| class_id | INTEGER FK | → classes.id |
| nome | TEXT | |
| cognome | TEXT | |

### Tabella `sessions`
| Campo | Tipo | Note |
|---|---|---|
| id | INTEGER PK | |
| class_id | INTEGER FK | → classes.id |
| data | DATE | Giorno della sessione |
| ora_inizio | TIME | Default 09:00 |
| ora_uscita_pranzo | TIME | Default 13:00 |
| ora_rientro_pranzo | TIME | Default 14:00 |
| ora_fine | TIME | Default 18:00 |

### Tabella `attendance`
| Campo | Tipo | Note |
|---|---|---|
| id | INTEGER PK | |
| session_id | INTEGER FK | → sessions.id |
| student_id | INTEGER FK | → students.id |
| ora_ingresso | TIME | NULL = usa default sessione |
| ora_uscita_pranzo | TIME | NULL = usa default sessione |
| ora_rientro_pranzo | TIME | NULL = usa default sessione |
| ora_uscita | TIME | NULL = usa default sessione |
| assente | BOOLEAN | Se TRUE → 0 ore, ignora orari |

**Calcolo ore effettive per studente per sessione:**
```
se assente → 0
altrimenti:
  ingresso = ora_ingresso ?? sessione.ora_inizio
  uscita_pranzo = ora_uscita_pranzo ?? sessione.ora_uscita_pranzo
  rientro_pranzo = ora_rientro_pranzo ?? sessione.ora_rientro_pranzo
  uscita = ora_uscita ?? sessione.ora_fine

  ore = (uscita_pranzo - ingresso) + (uscita - rientro_pranzo)
```

**Calcolo report studente:**
```
ore_totali_fatte = somma ore effettive su tutte le sessioni
percentuale = (ore_totali_fatte / classe.monte_ore) * 100
promosso = percentuale >= classe.soglia_percentuale
```

---

## Struttura interfaccia

### Layout principale
- **Sidebar sinistra**: lista dei master (classi). Pulsanti: Nuovo master, Rinomina, Elimina.
- **Area principale**: 4 tab in base al master selezionato.
- **Header globale**: pulsanti *Esporta tutto* e *Importa* sempre visibili.

### Tab: Studenti
- Tabella con cognome e nome degli studenti del master selezionato.
- Pulsanti: Aggiungi studente, Rimuovi studente selezionato.

### Tab: Sessioni
- Lista delle date di sessione con orari default.
- Pulsanti: Aggiungi sessione (apre dialog con selezione data e orari), Rimuovi sessione.
- Gli orari di ogni sessione sono modificabili inline.

### Tab: Presenze
- Menu a tendina per selezionare la sessione.
- Griglia: una riga per studente, colonne = `Cognome | Nome | Ingresso | Uscita pranzo | Rientro pranzo | Uscita | Assente`.
- I campi orario mostrano i valori della sessione come placeholder; se modificati, salvano il valore specifico dello studente.
- Checkbox "Assente" disabilita i campi orario e azzera le ore per quella sessione.
- Salvataggio automatico alla modifica (o pulsante Salva esplicito).

### Tab: Report
- Tabella riepilogativa per studente:
  `Cognome | Nome | Ore fatte | Monte ore | % presenza | Esito`
- Esito: ✓ Promosso / ✗ Non promosso (basato sulla soglia della classe).
- Pulsante: Esporta Report Excel (genera file per la classe corrente).

---

## Export / Import Excel

### Struttura del file Excel esportato (per classe)
- **Foglio "Report"**: una riga per studente con ore fatte, %, esito.
- **Foglio "Registro"**: griglia orari dettagliata — studenti in righe, sessioni in colonne.
- **Foglio "Studenti"**: anagrafica (nome, cognome).

### Export completo (backup)
- Esporta tutte le classi in un file `.xlsx` con un foglio per ogni classe + un foglio indice.

### Import
- Rilette un file `.xlsx` nel formato di export completo.
- Crea le classi e i dati se non esistono; aggiorna se esistono già (match per nome classe + nome studente).

---

## Packaging e distribuzione

- PyInstaller genera un singolo file `.exe` con icona personalizzabile.
- Al primo avvio, il database `.db` viene creato automaticamente nella stessa cartella dell'`.exe`.
- Per spostare l'app su un altro PC: copiare `.exe` + `.db` (o solo `.exe` per installazione fresh con import dei dati).
- Non richiede Python installato sul PC di destinazione.

---

## Fuori scope

- Autenticazione / multi-utente
- Sincronizzazione cloud
- Notifiche o alert automatici
- App mobile
