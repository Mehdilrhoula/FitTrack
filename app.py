"""FitTrack • planification locale pour les emplois du temps variables."""
from datetime import datetime, timedelta
from pathlib import Path
import sys

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDateEdit, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
from agenda import Agenda
from routine import DAYS, HOURS, Journal, alternatives, calendar, choose, slots


def label(text, role=""):
    widget = QLabel(text)
    widget.setObjectName(role)
    return widget


def button(text, action, role=""):
    widget = QPushButton(text)
    widget.setObjectName(role)
    widget.clicked.connect(action)
    return widget


def number(low, high, value):
    widget = QSpinBox()
    widget.setRange(low, high)
    widget.setValue(value)
    return widget


def row(*items):
    layout = QHBoxLayout()
    for item in items:
        layout.addWidget(item)
    return layout


def demo(now):
    book = Journal()
    for i in range(1, 25):
        book.log(now.date()-timedelta(days=i), HOURS[i % 3], i % 3 == 2 or i % 4 == 0, now)
    first = now.date()+timedelta(days=1)
    book.save(first, [s for i,s in enumerate(slots(first)) if i not in (0, 5, 6, 8, 10, 13, 17)], 3, 2, 45)
    return book


class Options(QDialog):
    def __init__(self, solutions, target, parent):
        super().__init__(parent)
        self.setWindowTitle("FitTrack · Alternatives")
        self.resize(580, 390)
        self.solutions = solutions
        layout = QVBoxLayout(self)
        layout.addWidget(label("Quels créneaux pouvez-vous libérer ?", "title"))
        self.picker = QComboBox()
        layout.addWidget(self.picker)
        self.picker.addItems(["   +   ".join(f"{DAYS[d.weekday()]} {d:%d/%m} à {h} h"
                                             for d, h in opened) for opened, _ in solutions])
        maximum = len(solutions[0][1])
        layout.addWidget(label(f"Maximum compatible    {maximum} / {target} séances", "score"))
        self.preview = label("")
        layout.addWidget(self.preview)
        layout.addWidget(label("Espacement conservé. Vérifiez vos disponibilités avant de valider."))
        layout.addLayout(row(button("Annuler", self.reject),
                             button("Appliquer à l’aperçu", self.accept, "accent")))
        self.picker.currentIndexChanged.connect(self.render)
        self.render()

    def render(self):
        opened, plan = self.solutions[self.picker.currentIndex()]
        lines = [f"{DAYS[d.weekday()]} {d:%d/%m}     {h:02} h" +
                 ("     ·     à libérer" if (d, h) in opened else "     ·     disponible")
                 for (d, h), _ in plan]
        self.preview.setText("\n\n".join(lines))


class Window(QWidget):
    def __init__(self, book, preview=False):
        super().__init__()
        self.book = book
        self.setWindowTitle("FitTrack")
        self.setStyleSheet(Path(__file__).with_name("style.qss").read_text(encoding="utf8"))
        self.resize(1060, 735)
        today = datetime.now().date()
        self.first = today + timedelta(days=1)
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 22, 30, 22)
        root.setSpacing(15)
        heading = row(label("FitTrack", "brand"), label("DÉMO   /   Historique fictif" if preview else "Journal local"))
        heading.addStretch()
        heading.addWidget(button("Vérifier mon agenda", self.import_calendar))
        heading.addWidget(button("Exporter .ics", self.export))
        heading.addWidget(button("Enregistrer la semaine", self.save, "accent"))
        root.addLayout(heading)
        root.addWidget(label("Mes sept prochains jours", "title"))
        target, gap, duration = self.book.preferences()
        self.target = number(1, 7, target)
        self.gap = number(1, 3, gap)
        self.duration = number(5, 180, duration)
        root.addLayout(row(label("Séances visées"), self.target, label("Écart minimum en jours"),
                           self.gap, label("Durée en minutes"), self.duration))
        root.addWidget(label("Cliquez pour modifier vos disponibilités. Le vert indique les propositions retenues."))
        grid = QGridLayout()
        grid.setSpacing(9)
        self.cells = {}
        available = self.book.available(self.first)
        for i, (day, hour) in enumerate(slots(self.first)):
            col, line = divmod(i, 3)
            if not line:
                grid.addWidget(label(f"     {DAYS[day.weekday()]}  {day:%d/%m}", "day"), 0, col)
            cell = QPushButton()
            cell.setCheckable(True)
            cell.setChecked((day,hour) in available)
            cell.setAccessibleName(f"{day:%d/%m} à {hour} h")
            cell.clicked.connect(self.refresh)
            self.cells[day,hour] = cell
            grid.addWidget(cell, line+1, col)
        root.addLayout(grid)
        card = QFrame()
        card.setObjectName("card")
        details = QVBoxLayout(card)
        details.setContentsMargins(22, 17, 22, 17)
        self.result = label("", "score")
        self.explain = label("", "info")
        self.explain.setWordWrap(True)
        self.adjust = button("Voir les alternatives", self.adjust_plan)
        details.addLayout(row(self.result, self.adjust))
        details.addWidget(self.explain)
        root.addWidget(card)
        root.addWidget(label("Journal de régularité", "title"))
        self.summary = label("", "history")
        root.addWidget(self.summary)
        self.day = QDateEdit(QDate.currentDate().addDays(-1))
        self.day.setCalendarPopup(True)
        self.day.setDisplayFormat("dd/MM/yyyy")
        self.day.setMaximumDate(QDate.currentDate())
        self.hour = QComboBox()
        self.hour.addItems([f"{h:02} h" for h in HOURS])
        root.addLayout(row(self.day, self.hour, button("Séance réalisée", lambda: self.record(True), "accent"),
                           button("Séance manquée", lambda: self.record(False))))
        self.status = label("", "status")
        root.addWidget(self.status)
        for widget in [self.target, self.gap, self.duration]:
            widget.valueChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        history = self.book.history(self.first)
        self.available = [s for s, cell in self.cells.items() if cell.isChecked()]
        self.plan = choose(self.available, history, self.target.value(), self.gap.value())
        chosen = dict(self.plan)
        for slot, cell in self.cells.items():
            state = "chosen" if slot in chosen else "open" if cell.isChecked() else "closed"
            cell.setObjectName(state)
            cell.setText(f"{slot[1]:02} h   " + {"chosen":"✓", "open":"Libre", "closed":"Indispo"}[state])
            cell.style().unpolish(cell)
            cell.style().polish(cell)
        count = len(chosen)
        self.result.setText(f"{count} / {self.target.value()} séances    ·    {count*self.duration.value()} minutes")
        self.solutions = alternatives(self.first, self.available, history,
                                      self.target.value(), self.gap.value())
        self.adjust.setVisible(bool(self.solutions))
        if count < self.target.value() and not self.solutions:
            text = "Il manque des séances. Même avec tous les jours libres, cet espacement limite la semaine à " + str(count) + " séance(s)."
        elif count < self.target.value():
            text = f"Il manque {self.target.value()-count} créneau(x) compatible(s). Libérez une autre journée ou ajustez votre objectif."
        elif not history:
            text = "Sans historique, les premiers créneaux compatibles sont retenus."
        else:
            text = "Sélection selon les séances réalisées, leur ancienneté et le jour de semaine. Les créneaux récents pèsent davantage."
        self.explain.setText(text)
        parts = []
        for hour in HOURS:
            logged = [done for _, at, done in history if hour == at]
            parts.append(f"{hour:02} h     {sum(logged)} / {len(logged)}")
        self.summary.setText("Séances réalisées / renseignées      " + "          •          ".join(parts))
        pending = self.book.pending(self.first)
        self.status.setText(f"Dernière séance à renseigner : {pending[0][0]} à {pending[0][1]} h"
                            if pending else "Aperçu recalculé. Enregistrez pour conserver ces disponibilités.")

    def adjust_plan(self):
        dialog = Options(self.solutions, self.target.value(), self)
        if dialog.exec():
            opened, _ = self.solutions[dialog.picker.currentIndex()]
            for slot in opened:
                self.cells[slot].setChecked(True)
            self.refresh()

    def record(self, done):
        day = self.day.date().toPython()
        hour = HOURS[self.hour.currentIndex()]
        if any(d == day for d, _, _ in self.book.history(self.first)):
            if QMessageBox.question(self, "Journal", "Remplacer le bilan de ce jour ?") != QMessageBox.Yes:
                return
        try:
            self.book.log(day, hour, done, datetime.now())
            self.refresh()
        except ValueError as error:
            QMessageBox.warning(self, "Journal", str(error))

    def save(self):
        self.book.save(self.first, self.available, self.target.value(), self.gap.value(), self.duration.value())
        self.status.setText("Semaine enregistrée sur cet ordinateur.")

    def import_calendar(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Lire un agenda", "", "Agenda (*.ics)")
        if not filename:
            return
        try:
            with Path(filename).open("rb") as stream:
                dialog = Agenda(stream.read(2_000_001), self)
            if dialog.exec():
                for slot in dialog.blocked:
                    self.cells[slot].setChecked(False)
                self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Agenda", str(error))

    def export(self):
        if not self.plan:
            self.status.setText("Aucune séance à exporter.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l’aperçu", "FitTrack.ics", "Agenda (*.ics)")
        if path:
            try:
                Path(path).write_bytes(calendar(self.plan, self.duration.value()))
                self.status.setText("Fichier créé. Importez-le dans votre agenda.")
            except OSError as error:
                QMessageBox.warning(self, "Export", str(error))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    preview = "--demo" in sys.argv
    journal = demo(datetime.now()) if preview else Journal(Path.home() / "FitTrack.sqlite")
    window = Window(journal, preview)
    window.show()
    app.exec()
    journal.db.close()
