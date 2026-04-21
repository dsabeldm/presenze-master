"""Calcolo ore frequentate, assenze e riepiloghi per master/alunno."""
from datetime import datetime, time, timedelta
from typing import Iterable

from ..models import Master, Alunno, Lezione, Presenza


def _delta_ore(t_in: time | None, t_out: time | None) -> float:
    """Ore tra due time, 0 se uno dei due è None o se il delta è negativo."""
    if not t_in or not t_out:
        return 0.0
    base = datetime(2000, 1, 1)
    dt_in = datetime.combine(base.date(), t_in)
    dt_out = datetime.combine(base.date(), t_out)
    delta = dt_out - dt_in
    if delta < timedelta(0):
        return 0.0
    return delta.total_seconds() / 3600.0


def ore_giornaliere(p: Presenza | None) -> float:
    """Ore frequentate in una giornata sommando i due slot AM + PM.

    Una sessione con solo uno dei due timestamp non contribuisce.
    """
    if p is None:
        return 0.0
    return _delta_ore(p.ingresso_am, p.uscita_am) + _delta_ore(p.ingresso_pm, p.uscita_pm)


def presenza_vuota(p: Presenza | None) -> bool:
    """True se la presenza è da considerarsi assenza intera."""
    if p is None:
        return True
    return all(v is None for v in (p.ingresso_am, p.uscita_am, p.ingresso_pm, p.uscita_pm))


def riepilogo_alunno(alunno: Alunno, master: Master) -> dict:
    """Riepilogo per un singolo alunno: ore, assenze, residuo monte ore."""
    # Mappo lezioni del master per id
    lezioni: list[Lezione] = master.lezioni
    presenze_by_lez = {p.lezione_id: p for p in alunno.presenze}

    ore_totali = 0.0
    assenze = 0
    dettaglio: list[dict] = []

    for lez in lezioni:
        p = presenze_by_lez.get(lez.id)
        ore = ore_giornaliere(p)
        assente = presenza_vuota(p)
        if assente:
            assenze += 1
        ore_totali += ore
        dettaglio.append({
            "lezione": lez,
            "presenza": p,
            "ore": ore,
            "assente": assente,
        })

    monte = float(master.monte_ore or 0.0)
    ore_mancanti = max(monte - ore_totali, 0.0)
    perc = (ore_totali / monte * 100.0) if monte > 0 else 0.0

    return {
        "alunno": alunno,
        "ore_totali": ore_totali,
        "ore_mancanti": ore_mancanti,
        "percentuale": perc,
        "assenze": assenze,
        "lezioni_totali": len(lezioni),
        "dettaglio": dettaglio,
    }


def riepilogo_master(master: Master) -> list[dict]:
    """Lista di riepiloghi per tutti gli alunni del master."""
    return [riepilogo_alunno(a, master) for a in master.alunni]
