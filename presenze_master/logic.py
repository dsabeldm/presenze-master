from datetime import datetime
from typing import Optional


def _parse(t: Optional[str]) -> Optional[datetime]:
    if t is None:
        return None
    return datetime.strptime(t, "%H:%M")


def _hours(a: datetime, b: datetime) -> float:
    return (b - a).total_seconds() / 3600


def calcola_ore_sessione(att: dict, sess: dict) -> float:
    """
    att: record attendance (assente, ora_ingresso, ora_uscita_pranzo,
                            ora_rientro_pranzo, ora_uscita)
    sess: record session  (ora_inizio, ora_uscita_pranzo, ora_rientro_pranzo, ora_fine)

    Conta solo i segmenti (mattina/pomeriggio) per cui esistono dati espliciti.
    Se nessun dato → usa orari completi della sessione come default.
    """
    if att["assente"]:
        return 0.0

    has_morning   = att["ora_ingresso"] is not None or att["ora_uscita_pranzo"] is not None
    has_afternoon = att["ora_rientro_pranzo"] is not None or att["ora_uscita"] is not None

    if not has_morning and not has_afternoon:
        # Nessun dato esplicito → usa orari completi sessione
        ingresso    = _parse(sess["ora_inizio"])
        usc_pranzo  = _parse(sess["ora_uscita_pranzo"])
        rien_pranzo = _parse(sess["ora_rientro_pranzo"])
        uscita      = _parse(sess["ora_fine"])
        return _hours(ingresso, usc_pranzo) + _hours(rien_pranzo, uscita)

    ore = 0.0
    if has_morning:
        ingresso   = _parse(att["ora_ingresso"])     or _parse(sess["ora_inizio"])
        usc_pranzo = _parse(att["ora_uscita_pranzo"]) or _parse(sess["ora_uscita_pranzo"])
        ore += _hours(ingresso, usc_pranzo)

    if has_afternoon:
        rien_pranzo = _parse(att["ora_rientro_pranzo"]) or _parse(sess["ora_rientro_pranzo"])
        uscita      = _parse(att["ora_uscita"])          or _parse(sess["ora_fine"])
        ore += _hours(rien_pranzo, uscita)

    return ore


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
