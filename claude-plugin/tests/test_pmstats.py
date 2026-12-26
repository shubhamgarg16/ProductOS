import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import pmstats as s


def row(seg, per, n, d):
    return dict(segment=seg, period=per, numerator=n, denominator=d)


class Decompose(unittest.TestCase):
    def test_pure_mix(self):
        r = s.decompose([row("a", "0", 100, 1000), row("b", "0", 10, 1000),
                         row("a", "1", 50, 500), row("b", "1", 15, 1500)], "0", "1")
        self.assertAlmostEqual(r["rate_effect"], 0)
        self.assertAlmostEqual(r["mix_effect"], r["change"])

    def test_pure_rate(self):
        r = s.decompose([row("a", "0", 100, 1000), row("a", "1", 80, 1000)], "0", "1")
        self.assertAlmostEqual(r["mix_effect"], 0)
        self.assertAlmostEqual(r["rate_effect"], -0.02)

    def test_adds_up_with_new_and_lost_segments(self):
        r = s.decompose([row("a", "0", 90, 900), row("gone", "0", 30, 100),
                         row("a", "1", 70, 800), row("new", "1", 4, 400)], "0", "1")
        self.assertAlmostEqual(r["mix_effect"] + r["rate_effect"], r["change"])
        self.assertAlmostEqual(sum(x["total_effect"] for x in r["segments"]), r["change"])


class Experiment(unittest.TestCase):
    def test_known_result(self):
        r = s.experiment(10000, 1000, 10000, 1100)
        self.assertAlmostEqual(r["difference"], 0.01)
        self.assertAlmostEqual(r["p_value"], 0.0210, places=3)
        self.assertTrue(r["interval_low"] > 0 and r["split_ok"])

    def test_bad_split_stops(self):
        r = s.experiment(10000, 1000, 9000, 1100)
        self.assertFalse(r["split_ok"])
        self.assertTrue(r["reading"].startswith("STOP"))

    def test_uneven_planned_split_is_fine(self):
        self.assertTrue(s.experiment(8000, 800, 2000, 210, split=0.2)["split_ok"])

    def test_sample_size_reference(self):
        # Standard reference: 10% to 12%, 80% power, about 3,840 per arm
        self.assertAlmostEqual(s.samplesize(0.10, 0.02)["control_users"], 3839, delta=5)


class Money(unittest.TestCase):
    def test_whale(self):
        rows = [dict(user=str(i), period="p", amount=10) for i in range(99)] + [dict(user="w", period="p", amount=5000)]
        r = s.concentration(rows, top=1)["periods"][0]
        self.assertGreater(r["mean_order"], 50)
        self.assertEqual(r["trimmed_mean_order"], 10)
        self.assertEqual(r["revenue_without_top_users"], 990)

    def test_promo(self):
        self.assertAlmostEqual(s.promo(50, 0.4, 0.2)["extra_orders_needed"], 1.0)
        self.assertIsNone(s.promo(50, 0.2, 0.3)["extra_orders_needed"])


class Cohort(unittest.TestCase):
    def test_immature_users_are_left_out(self):
        rows = [dict(user="a", date="2030-01-01"), dict(user="a", date="2030-01-20"),
                dict(user="b", date="2030-01-02"), dict(user="c", date="2030-02-20")]
        r = {c["cohort"]: c for c in s.cohort(rows, 30, "2030-03-01")["cohorts"]}
        self.assertEqual(r["2030-01"]["repeat_rate"], 0.5)
        self.assertIsNone(r["2030-02"]["repeat_rate"])
        self.assertFalse(r["2030-02"]["complete"])


if __name__ == "__main__":
    unittest.main()
