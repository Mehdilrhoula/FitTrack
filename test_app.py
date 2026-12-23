import os
from tempfile import TemporaryDirectory
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from app import QApplication, Journal, Window, demo, datetime


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_replan(self):
        book = demo(datetime.now())
        self.addCleanup(book.db.close)
        window = Window(book, True)
        slot = window.plan[0][0]
        window.cells[slot].click()
        self.assertNotIn(slot, dict(window.plan))
        window.target.setValue(7)
        self.assertIn("manque", window.explain.text())
        window.close()

    def test_reopen(self):
        with TemporaryDirectory() as folder:
            filename = folder + "/fit.sqlite"
            book = Journal(filename)
            window = Window(book)
            window.target.setValue(2)
            slot = next(iter(window.cells))
            window.cells[slot].click()
            window.save()
            window.close()
            book.db.close()
            reopened = Journal(filename)
            window = Window(reopened)
            self.assertEqual(window.target.value(), 2)
            self.assertFalse(window.cells[slot].isChecked())
            window.close()
            reopened.db.close()

    def test_suggest_minimum(self):
        from PySide6.QtCore import QTimer
        book = Journal()
        self.addCleanup(book.db.close)
        w = Window(book)
        self.addCleanup(w.close)
        for (day, hour), cell in w.cells.items():
            cell.setChecked(day == w.first and hour == 7)
        w.refresh()
        self.assertEqual(len(w.plan), 1)
        self.assertTrue(all(len(opened) == 2 for opened, _ in w.solutions))
        QTimer.singleShot(0, lambda: self.app.activeModalWidget().accept())
        w.adjust_plan()
        self.assertEqual(len(w.plan), 3)
        self.assertEqual(len(w.available), 3)
        self.assertEqual(len(book.available(w.first)), 21)
        w.save()
        self.assertEqual(len(book.available(w.first)), 3)

    def test_unreachable(self):
        from routine import alternatives
        first = datetime.now().date()
        solutions = alternatives(first, [], [], 7, 3)
        self.assertEqual(len(solutions[0][1]), 3)
        self.assertEqual(len(solutions[0][0]), 3)
        self.assertFalse(alternatives(first, solutions[0][0], [], 7, 3))
