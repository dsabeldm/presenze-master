from datetime import datetime
from typing import Optional


def _parse(t: Optional[str]) -> Optional[datetime]:
    if not t:
        return None
    return datetime.strptime(t, "%H:%M")


def _hours(a: datetime, b: datetime) -> float:
    """Ore tra a e b; mai negative (se invertite, torna 0)."""
    delta = (b - a).total_seconds() / 3600
    return max(0.0, delta)


def calcola_ore_sessione(att: dict, sess: dict) -> float:
    """
    Calcola ore effettive di una sessione per uno studente.

    Regole:
      - assente=True → 0h
      - ingresso o uscita mancante → 0h (implicitamente assente)
      - totale = uscita - ingresso
      - se pausa pranzo presente (entrambi usc_p e rien_p): sottrai (rien_p - usc_p)
      - risultato mai negativo
    """
    if att.get("assente"):
        return 0.0

    ingresso = _parse(att.get("ora_ingresso"))
    uscita   = _parse(att.get("ora_uscita"))

    if ingresso is None or uscita is None:
        return 0.0

    totale = _hours(ingresso, uscita)

    usc_p  = _parse(att.get("ora_uscita_pranzo"))
    rien_p = _parse(att.get("ora_rientro_pranzo"))
    if usc_p is not None and rien_p is not None:
        totale -= _hours(usc_p, rien_p)

    return max(0.0, totale)


def calcola_report_studente(sessioni: list, presenze: list,
                             monte_ore: float, soglia: float) -> dict:
    """
    sessioni: lista di dict sessione (stesso ordine di presenze)
    presenze: lista di dict attendance (stesso ordine di sessioni)
    """
    ore_fatte = sum(
        calcola_ore_sessione(att, sess)
        for att, sess in zip(presenze, sessioni)
    )
    percentuale = (ore_fatte / monte_ore * 100) if monte_ore > 0 else 0.0
    return {
        "ore_fatte": ore_fatte,
        "monte_ore": monte_ore,
        "percentuale": round(percentuale, 2),
        "promosso": percentuale >= soglia,
    }


def valida_coerenza_orari(ora_ingresso: Optional[str],
                           ora_uscita_pranzo: Optional[str],
                           ora_rientro_pranzo: Optional[str],
                           ora_uscita: Optional[str]) -> Optional[str]:
    """
    Valida coerenza temporale degli orari.
    Ritorna None se ok, stringa errore altrimenti.

    Assume che le stringhe passate siano già in formato HH:MM valido (o None/vuoto).
    """
    ing  = _parse(ora_ingresso)
    usc  = _parse(ora_uscita)
    usp  = _parse(ora_uscita_pranzo)
    rip  = _parse(ora_rientro_pranzo)

    # Pausa pranzo: entrambi o nessuno
    if (usp is None) != (rip is None):
        return ("Pausa pranzo incompleta: specifica sia uscita pranzo sia "
                "rientro pranzo, oppure lasciali entrambi vuoti.")

    # Ingresso ↔ uscita
    if (ing is None) != (usc is None):
        return "Se c'è orario di ingresso deve esserci orario di uscita (e viceversa)."

    # Ordine temporale
    if ing and usc and not (ing < usc):
        return "L'uscita deve essere successiva all'ingresso."
    if usp and rip and not (usp < rip):
        return "Il rientro pranzo deve essere successivo all'uscita pranzo."
    if ing and usp and not (ing < usp):
        return "L'uscita pranzo deve essere successiva all'ingresso."
    if rip and usc and not (rip < usc):
        return "L'uscita deve essere successiva al rientro pranzo."
    if usp and usc and not (usp < usc):
        return "L'uscita pranzo deve essere prima dell'uscita finale."

    return None
