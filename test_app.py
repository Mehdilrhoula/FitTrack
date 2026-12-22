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
