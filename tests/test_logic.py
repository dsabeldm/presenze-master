from presenze_master.logic import (
    calcola_ore_sessione, calcola_report_studente, valida_coerenza_orari
)


SESS = {"ora_inizio": "09:00", "ora_uscita_pranzo": "13:00",
        "ora_rientro_pranzo": "14:00", "ora_fine": "18:00"}


def test_ore_presenza_completa():
    att = {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": "13:00",
           "ora_rientro_pranzo": "14:00", "ora_uscita": "18:00"}
    assert calcola_ore_sessione(att, SESS) == 8.0


def test_ore_ingresso_posticipato():
    att = {"assente": 0, "ora_ingresso": "10:00", "ora_uscita_pranzo": "13:00",
           "ora_rientro_pranzo": "14:00", "ora_uscita": "18:00"}
    assert calcola_ore_sessione(att, SESS) == 7.0


def test_ore_uscita_anticipata():
    att = {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": "13:00",
           "ora_rientro_pranzo": "14:00", "ora_uscita": "17:00"}
    assert calcola_ore_sessione(att, SESS) == 7.0


def test_ore_solo_mattina_senza_pausa():
    """pino: entrato 09:00, uscito 13:00, nessuna pausa pranzo."""
    att = {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": "13:00"}
    assert calcola_ore_sessione(att, SESS) == 4.0


def test_ore_solo_pomeriggio_senza_pausa():
    att = {"assente": 0, "ora_ingresso": "14:00", "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": "18:00"}
    assert calcola_ore_sessione(att, SESS) == 4.0


def test_ore_senza_orari_e_implicito_assente():
    att = {"assente": 0, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, SESS) == 0.0


def test_ore_mai_negative():
    att = {"assente": 0, "ora_ingresso": "15:00", "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": "10:00"}
    assert calcola_ore_sessione(att, SESS) == 0.0


def test_ore_assente():
    att = {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
           "ora_rientro_pranzo": None, "ora_uscita": None}
    assert calcola_ore_sessione(att, SESS) == 0.0


def test_report_studente_promosso():
    sessioni = [SESS] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_uscita": "18:00"}
    ] * 3
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 24.0
    assert result["percentuale"] == 100.0
    assert result["promosso"] is True


def test_report_studente_non_promosso():
    sessioni = [SESS] * 3
    presenze = [
        {"assente": 0, "ora_ingresso": "09:00", "ora_uscita_pranzo": "13:00",
         "ora_rientro_pranzo": "14:00", "ora_uscita": "18:00"},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
        {"assente": 1, "ora_ingresso": None, "ora_uscita_pranzo": None,
         "ora_rientro_pranzo": None, "ora_uscita": None},
    ]
    result = calcola_report_studente(sessioni, presenze, monte_ore=24, soglia=80.0)
    assert result["ore_fatte"] == 8.0
    assert round(result["percentuale"], 1) == 33.3
    assert result["promosso"] is False


# ---- Validazione coerenza orari ----

def test_valida_ok_giornata_piena():
    assert valida_coerenza_orari("09:00", "13:00", "14:00", "18:00") is None


def test_valida_ok_senza_pausa():
    assert valida_coerenza_orari("09:00", None, None, "13:00") is None


def test_valida_ok_tutto_vuoto():
    assert valida_coerenza_orari(None, None, None, None) is None


def test_valida_pausa_incompleta():
    assert valida_coerenza_orari("09:00", "13:00", None, "18:00") is not None
    assert valida_coerenza_orari("09:00", None, "14:00", "18:00") is not None


def test_valida_ingresso_senza_uscita():
    assert valida_coerenza_orari("09:00", None, None, None) is not None


def test_valida_uscita_senza_ingresso():
    assert valida_coerenza_orari(None, None, None, "18:00") is not None


def test_valida_ordine_sbagliato():
    assert valida_coerenza_orari("18:00", None, None, "09:00") is not None
    assert valida_coerenza_orari("09:00", "14:00", "13:00", "18:00") is not None
    assert valida_coerenza_orari("13:00", "10:00", None, "18:00") is not None
