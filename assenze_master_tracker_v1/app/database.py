"""Inizializzazione del database e seed demo opzionale."""
from datetime import date, time, timedelta

from .models import db, Master, Alunno, Lezione, Presenza


def init_db(seed_demo: bool = True) -> None:
    """Crea le tabelle se non esistono. Se il DB è vuoto e seed_demo=True,
    popola un master di esempio con alunni, lezioni e alcune presenze."""
    db.create_all()

    if seed_demo and Master.query.count() == 0:
        _seed_demo()


def _seed_demo() -> None:
    """Crea un master demo con alcuni alunni, lezioni e presenze fittizie."""
    master = Master(
        nome="Master Demo",
        descrizione="Master di esempio per esplorare le funzionalità dell'applicazione.",
        monte_ore=400.0,
    )
    db.session.add(master)
    db.session.flush()  # per avere master.id

    alunni_demo = [
        ("Mario", "Rossi", "mario.rossi@example.it", "M001"),
        ("Luca", "Bianchi", "luca.bianchi@example.it", "M002"),
        ("Giulia", "Verdi", "giulia.verdi@example.it", "M003"),
        ("Sara", "Neri", "sara.neri@example.it", "M004"),
        ("Paolo", "Gallo", "paolo.gallo@example.it", "M005"),
    ]
    alunni_obj = []
    for nome, cognome, email, matricola in alunni_demo:
        a = Alunno(
            master_id=master.id,
            nome=nome,
            cognome=cognome,
            email=email,
            matricola=matricola,
        )
        db.session.add(a)
        alunni_obj.append(a)

    # 6 lezioni settimanali: ogni martedì a partire da oggi
    oggi = date.today()
    # allineo al martedì più vicino in passato per stabilità del demo
    offset = (oggi.weekday() - 1) % 7  # 1 = martedì
    primo_martedi = oggi - timedelta(days=offset)

    lezioni_obj = []
    for i in range(6):
        l = Lezione(
            master_id=master.id,
            data=primo_martedi + timedelta(weeks=i),
            ora_inizio=time(8, 30),
            ora_fine=time(17, 30),
        )
        db.session.add(l)
        lezioni_obj.append(l)

    db.session.flush()

    # Creo presenze per le prime 3 lezioni: orari standard con qualche variazione
    standard = (time(8, 30), time(13, 0), time(14, 0), time(17, 30))
    for i, lez in enumerate(lezioni_obj[:3]):
        for j, al in enumerate(alunni_obj):
            if i == 2 and j == 1:
                # Luca Bianchi assente alla terza lezione
                continue
            if i == 1 and j == 3:
                # Sara Neri esce prima alla seconda lezione
                p = Presenza(
                    alunno_id=al.id,
                    lezione_id=lez.id,
                    ingresso_am=standard[0],
                    uscita_am=standard[1],
                    ingresso_pm=standard[2],
                    uscita_pm=time(16, 0),
                    note="Uscita anticipata",
                )
            else:
                p = Presenza(
                    alunno_id=al.id,
                    lezione_id=lez.id,
                    ingresso_am=standard[0],
                    uscita_am=standard[1],
                    ingresso_pm=standard[2],
                    uscita_pm=standard[3],
                )
            db.session.add(p)

    db.session.commit()
