"""Modelli SQLAlchemy per Assenze Master Tracker.

Entità:
    Master    -> un corso, con monte ore e descrizione
    Alunno    -> partecipante di un master (n per master)
    Lezione   -> data lezione di un master (n per master)
    Presenza  -> timestamp ingresso/uscita di un alunno per una lezione
"""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Master(db.Model):
    __tablename__ = "master"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    descrizione = db.Column(db.Text, nullable=True, default="")
    monte_ore = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    alunni = db.relationship(
        "Alunno",
        backref="master",
        cascade="all, delete-orphan",
        order_by="Alunno.cognome, Alunno.nome",
    )
    lezioni = db.relationship(
        "Lezione",
        backref="master",
        cascade="all, delete-orphan",
        order_by="Lezione.data",
    )

    def __repr__(self) -> str:
        return f"<Master {self.id} {self.nome!r}>"


class Alunno(db.Model):
    __tablename__ = "alunno"

    id = db.Column(db.Integer, primary_key=True)
    master_id = db.Column(db.Integer, db.ForeignKey("master.id"), nullable=False, index=True)
    nome = db.Column(db.String(100), nullable=False)
    cognome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(200), nullable=True)
    matricola = db.Column(db.String(50), nullable=True)

    presenze = db.relationship(
        "Presenza",
        backref="alunno",
        cascade="all, delete-orphan",
    )

    @property
    def nome_completo(self) -> str:
        return f"{self.cognome} {self.nome}".strip()


class Lezione(db.Model):
    __tablename__ = "lezione"

    id = db.Column(db.Integer, primary_key=True)
    master_id = db.Column(db.Integer, db.ForeignKey("master.id"), nullable=False, index=True)
    data = db.Column(db.Date, nullable=False)
    ora_inizio = db.Column(db.Time, nullable=True)  # orario previsto (informativo)
    ora_fine = db.Column(db.Time, nullable=True)
    note = db.Column(db.Text, nullable=True, default="")

    presenze = db.relationship(
        "Presenza",
        backref="lezione",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        db.UniqueConstraint("master_id", "data", name="uq_lezione_master_data"),
    )


class Presenza(db.Model):
    __tablename__ = "presenza"

    id = db.Column(db.Integer, primary_key=True)
    alunno_id = db.Column(db.Integer, db.ForeignKey("alunno.id"), nullable=False, index=True)
    lezione_id = db.Column(db.Integer, db.ForeignKey("lezione.id"), nullable=False, index=True)

    ingresso_am = db.Column(db.Time, nullable=True)
    uscita_am = db.Column(db.Time, nullable=True)
    ingresso_pm = db.Column(db.Time, nullable=True)
    uscita_pm = db.Column(db.Time, nullable=True)
    note = db.Column(db.Text, nullable=True, default="")

    __table_args__ = (
        db.UniqueConstraint("alunno_id", "lezione_id", name="uq_presenza_alunno_lezione"),
    )
