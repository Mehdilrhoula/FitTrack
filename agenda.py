"""Lecture limitée des intervalles occupés, sans importer les intitulés."""
from datetime import datetime, timedelta, timezone
import re

from PySide6.QtWidgets import QDialog, QLabel, QListWidget, QPushButton, QSpinBox, QVBoxLayout
from local_writer import Writer
from routine import DAYS, choose


def stamp(key, value):
    if key.endswith(";VALUE=DATE"):
        return datetime.strptime(value, "%Y%m%d")
    if ";" in key and not key.endswith(";VALUE=DATE-TIME"):
        raise ValueError("Fuseau nommé ou paramètre non pris en charge.")
    dt = datetime.strptime(value.removesuffix("Z"), "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        dt = dt.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
    return dt


def intervals(data):
    if len(data) > 2_000_000:
        raise ValueError("L’agenda dépasse 2 Mo.")
    lines = re.sub(r"\r?\n[ \t]", "", data.decode("utf-8-sig")).splitlines()
    blocks, ignored, current = [], 0, None
    for line in lines:
        key, _, value = line.partition(":")
        key = key.upper()
        if line.upper() == "BEGIN:VEVENT":
            if current is not None:
                raise ValueError("Structure d’agenda invalide.")
            current = {}
        elif current is not None and line.upper() == "END:VEVENT":
            fields, current = current, None
            if fields.get("STATUS") == "CANCELLED" or fields.get("TRANSP") == "TRANSPARENT":
                continue
            try:
                if set(fields) & {"RRULE", "RDATE", "RECURRENCE-ID", "EXDATE"}:
                    raise ValueError
                start = stamp(*fields["DTSTART"])
                end = stamp(*fields["DTEND"])
                if end <= start:
                    raise ValueError
                blocks.append((start, end))
            except (KeyError, ValueError, OSError, OverflowError):
                ignored += 1
        elif current is not None:
            name = key.partition(";")[0]
            if name in ("DTSTART", "DTEND"):
                current[name] = key, value
            elif name in ("RRULE", "RDATE", "RECURRENCE-ID", "EXDATE", "STATUS", "TRANSP"):
                current[name] = value.upper()
    if current is not None or not blocks:
        raise ValueError("Aucun intervalle exploitable ou agenda incomplet. Vérifiez les disponibilités manuellement.")
    return blocks, ignored


def conflicts(available, blocks, duration, buffer):
    result = set()
    for day, hour in available:
        start = datetime.combine(day, datetime.min.time()).replace(hour=hour)
        left = start - timedelta(minutes=buffer)
        right = start + timedelta(minutes=duration+buffer)
        if any(a < right and b > left for a, b in blocks):
            result.add((day, hour))
    return result


class Agenda(QDialog):
    def __init__(self, data, window):
        super().__init__(window)
        self.blocks, ignored = intervals(data)
        self.dashboard = window
        self.setWindowTitle("FitTrack · Conflits d’agenda")
        self.resize(790, 660)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        title = QLabel("Adapter ma semaine à mes rendez-vous")
        title.setObjectName("title")
        layout.addWidget(title)
        warning = QLabel(f"{len(self.blocks)} intervalles lus   ·   {ignored} événements non pris en charge"
                         "   ·   Vérifiez les récurrences et fuseaux nommés.")
        warning.setWordWrap(True)
        warning.setObjectName("warning" if ignored else "status")
        layout.addWidget(warning)
        self.buffer = QSpinBox()
        self.buffer.setRange(0, 120)
        self.buffer.setSuffix(" min de marge avant et après chaque séance")
        layout.addWidget(self.buffer)
        self.status = QLabel()
        self.status.setObjectName("score")
        layout.addWidget(self.status)
        self.list = QListWidget()
        layout.addWidget(self.list)
        self.writer = Writer()
        layout.addWidget(self.writer)
        self.apply = QPushButton("Marquer les conflits indisponibles dans l’aperçu")
        self.apply.setObjectName("accent")
        self.apply.clicked.connect(self.accept)
        layout.addWidget(self.apply)
        layout.addWidget(QLabel("Les rendez-vous restent privés. Seules les disponibilités sont enregistrables."))
        self.buffer.valueChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        w = self.dashboard
        self.blocked = conflicts(w.available, self.blocks, w.duration.value(), self.buffer.value())
        selected = choose(set(w.available)-self.blocked, w.book.history(w.first),
                          w.target.value(), w.gap.value())
        self.apply.setEnabled(bool(self.blocked))
        self.status.setText(f"{len(self.blocked)} créneaux bloqués    ·    "
                            f"{len(selected)} / {w.target.value()} séances possibles")
        self.list.clear()
        for day, hour in sorted(self.blocked | set(dict(selected))):
            state = "Conflit" if (day, hour) in self.blocked else "Séance proposée"
            self.list.addItem(f"{DAYS[day.weekday()]}  {day:%d/%m}      {hour:02} h      ·      {state}")
        if len(selected) < w.target.value():
            self.writer.prepare("Demander à un partenaire de sport de proposer un autre créneau.",
                                "Bonjour, pouvons-nous trouver un autre horaire pour notre séance ?")
        else:
            self.writer.prepare("Demander confirmation des horaires à un partenaire de sport.",
                                "Bonjour, peux-tu confirmer tes disponibilités pour nos prochaines séances ?")
