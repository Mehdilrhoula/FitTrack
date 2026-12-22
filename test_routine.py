import unittest
from datetime import date, datetime, timedelta
from routine import Journal, calendar, choose, slots


class RoutineTests(unittest.TestCase):
    def setUp(self):
        self.first = date(2028, 2, 28)
        self.all = slots(self.first)
        self.book = Journal()
        self.addCleanup(self.book.db.close)

    def test_infeasible_target(self):
        plan = choose(self.all, [], 7, 3)
        self.assertEqual(len(plan), 3)
        self.assertEqual(choose([], [], 3, 1), [])

    def test_missed_day_does_not_force_catchup(self):
        past = self.first - timedelta(days=1)
        self.assertEqual(choose(self.all[:3], [(past, 7, True)], 1, 2), [])
        self.assertEqual(len(choose(self.all[:3], [(past, 7, False)], 1, 2)), 1)

    def test_learning(self):
        history = [(self.first-timedelta(days=i), 18, True) for i in range(1, 10)]
        self.assertEqual(choose(self.all, history, 1, 1)[0][0][1], 18)

    def test_replace(self):
        self.book.save(self.first, self.all, 3, 2, 30)
        self.book.save(self.first, self.all[-1:], 2, 1, 60)
        self.assertEqual(self.book.available(self.first), self.all[-1:])
        self.assertEqual(len(self.book.pending(date(2028, 4, 1))), 1)

    def test_future(self):
        with self.assertRaises(ValueError):
            self.book.log(self.first, 18, True, datetime(2028, 2, 28, 12))

    def test_leap_day(self):
        data = calendar(choose(self.all[3:4], [], 1, 1), 75)
        self.assertIn(b"DTEND:20280229T081500", data)
