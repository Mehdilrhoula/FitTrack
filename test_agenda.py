from datetime import datetime, timedelta
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QTimer
from agenda import conflicts, intervals
from app import QApplication, QFileDialog, Journal, Window


def example(start, end):
    return f"BEGIN:VEVENT\nDTSTART{start}\nDTEND{end}\nEND:VEVENT\n".encode()


class CalendarTests(unittest.TestCase):
    def test_overlap(self):
        day = datetime(2028, 2, 29).date()
        blocks, skipped = intervals(example(":20280229T074500", ":20280229T080000"))
        self.assertEqual(skipped, 0)
        self.assertFalse(conflicts([(day, 7)], blocks, 45, 0))
        self.assertTrue(conflicts([(day, 7)], blocks, 45, 1))

    def test_all_day_and_unsupported(self):
        data = example(";VALUE=DATE:20280229", ";VALUE=DATE:20280301")
        data += example(";TZID=Europe/Paris:20280229T120000", ":20280229T130000")
        data += example(":20280229T100000", ":20280229T120000\nRRULE:FREQ=DAILY")
        data += example(":20280229T100000", ":20280229T120000\nSTATUS:CANCELLED")
        blocks, skipped = intervals(data)
        self.assertEqual((len(blocks), skipped), (1, 2))
        day = datetime(2028, 2, 29).date()
        slots = [(day, 7), (day + timedelta(days=1), 7)]
        self.assertEqual(conflicts(slots, blocks, 45, 0), {slots[0]})

    def test_ics_preview(self):
        app = QApplication.instance() or QApplication([])
        book = Journal()
        self.addCleanup(book.db.close)
        window = Window(book)
        self.addCleanup(window.close)
        day = window.first
        with TemporaryDirectory() as folder:
            path = Path(folder) / "agenda.ics"
            path.write_bytes(example(f":{day:%Y%m%d}T070000", f":{day:%Y%m%d}T080000"))
            with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
                QTimer.singleShot(0, lambda: app.activeModalWidget().apply.click())
                window.import_calendar()
        self.assertNotIn((day, 7), window.available)
        self.assertIn((day, 7), book.available(day))
        window.save()
        self.assertNotIn((day, 7), book.available(day))

    def test_invalid(self):
        for data in [b"BEGIN:VEVENT", b"no events", b"x"*2000001]:
            with self.assertRaises(ValueError):
                intervals(data)
