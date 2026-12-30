import unittest
from monitor import evaluate


def quote(t, price=5):
    return dict(route="A/BTC", timestamp=t, price=price)


class TestMonitor(unittest.TestCase):
    def status(self, *times):
        return evaluate([quote(t) for t in times], 100)["feeds"]["A/BTC"]

    def test_missing(self):
        self.assertEqual(self.status(), "missing")

    def test_exact_expiry(self):
        self.assertEqual(self.status(40), "stale")

    def test_boundary(self):
        self.assertEqual(self.status(41), "fresh")

    def test_future(self):
        self.assertEqual(self.status(101), "future")

    def test_duplicate(self):
        self.assertEqual(evaluate([quote(99)] * 2, 100)["fresh"], 1)

    def test_old_packet(self):
        self.assertEqual(self.status(99, 1), "fresh")

    def test_new_packet(self):
        self.assertEqual(self.status(1, 99), "fresh")

    def test_invalid_prices(self):
        for price in [0, -1, float("nan"), True, "1"]:
            with self.assertRaises(ValueError):
                evaluate([quote(99, price)], 100)

    def test_invalid_clock(self):
        with self.assertRaises(ValueError):
            evaluate([quote(False)], 100)

    def test_zero_ttl(self):
        with self.assertRaises(ValueError):
            evaluate([], 100, 0)
