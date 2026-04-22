from presenze_master.logic import calcola_ore_sessione, calcola_report_studente


def test_ore_presenza_completa():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 8.0


def test_ore_ingresso_posticipato():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": "10:00", "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 7.0


def test_ore_uscita_anticipata():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": "17:00"}
    assert calcola_ore_sessione(att, sess) == 7.0


def test_ore_solo_mattina():
    """Student uscito a pranzo e non tornato: ora_uscita_pranzo esplicita + rien/uscita vuoti."""
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": "13:00",
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 4.0


def test_ore_solo_pomeriggio():
    """Student entrato dopo pranzo: ora_rientro_pranzo esplicita + ingresso/usc vuoti."""
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": "14:00", "ora_uscita": "18:00"}
    assert calcola_ore_sessione(att, sess) == 4.0


def test_ore_mai_negative():
    """Orari invertiti non devono dare ore negative."""
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 0, "ora_ingresso": "15:00", "ora_uscita_pranzo": "10:00",
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 0.0


def test_ore_assente():
    sess = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
            "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    att = {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, sess) == 0.0


def test_report_studente_promosso():
    # 3 sessioni da 8 ore ciascuna = 24 ore su 24 monte ore → 100% → promosso
    sessioni = [
        {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    ] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None}
    ] * 3
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 24.0
    assert result["percentuale"] == 100.0
    assert result["promosso"] is True


def test_report_studente_non_promosso():
    # 1 sessione fatta su 3 necessarie = 8/24 = 33% < 80%
    sessioni = [
        {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}
    ] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
    ]
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 8.0
    assert round(result["percentuale"], 1) == 33.3
    assert result["promosso"] is False
