from datetime import datetime
from typing import Optional


def _parse(t: Optional[str]) -> Optional[datetime]:
    if t is None:
        return None
    return datetime.strptime(t, "%H:%M")


def _hours(a: datetime, b: datetime) -> float:
    """Ore tra a e b; mai negative (se invertite, torna 0)."""
    delta = (b - a).total_seconds() / 3600
    return max(0.0, delta)


def calcola_ore_sessione(att: dict, sess: dict) -> float:
    """
    att: record attendance (assente, ora_ingresso, ora_uscita_pranzo,
                            ora_rientro_pranzo, ora_uscita)
    sess: record session  (ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine)

    Regole:
      - assente → 0h
      - ora_uscita_pranzo esplicita + rien_pranzo/uscita vuoti → SOLO mattina
        (student uscito a pranzo, non tornato)
      - ora_rientro_pranzo esplicita + ingresso/usc_pranzo vuoti → SOLO pomeriggio
        (student entrato dopo pranzo)
      - altrimenti → giornata completa, valori vuoti usano default sessione
    """
    if att["assente"]:
        return 0.0

    only_morning = (
        att["ora_uscita_pranzo"] is not None
        and att["ora_rientro_pranzo"] is None
        and att["ora_uscita"] is None
    )
    only_afternoon = (
        att["ora_rientro_pranzo"] is not None
        and att["ora_ingresso"] is None
        and att["ora_uscita_pranzo"] is None
    )

    ingresso    = _parse(att["ora_ingresso"])      or _parse(sess["ora_inizio"])
    usc_pranzo  = _parse(att["ora_uscita_pranzo"])  or _parse(sess["ora_uscita_pranzo"])
    rien_pranzo = _parse(att["ora_rientro_pranzo"]) or _parse(sess["ora_rientro_pranzo"])
    uscita      = _parse(att["ora_uscita"])         or _parse(sess["ora_fine"])

    if only_morning:
        return _hours(ingresso, usc_pranzo)
    if only_afternoon:
        return _hours(rien_pranzo, uscita)
    return _hours(ingresso, usc_pranzo) + _hours(rien_pranzo, uscita)


def calcola_report_studente(sessioni: list, presenze: list,
                             monte_ore: float, soglia: float) -> dict:
    """
    sessioni: lista di dict sessione (stesso ordine di presenze)
    presenze: lista di dict attendance (stesso ordine di sessioni)
              se uno studente è assente senza record, passa dict con assente=1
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
