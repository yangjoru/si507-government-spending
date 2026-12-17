import unittest
from spending import SpendingDatabase, Observation, TOTAL
from ppp import PPPIndex


class PPPTests(unittest.TestCase):
    def setUp(self):
        self.db = SpendingDatabase({
            "AAA": {2024: {TOTAL: Observation(10, "EUR", "OECD"), "GF07": Observation(2, "EUR", "OECD"), "GF01": Observation(0, "EUR", "OECD")}},
            "BBB": {2024: {TOTAL: Observation(10, "JPY", "OECD")}},
        }, {"AAA": "Example A", "BBB": "Example B"}, {})
        self.ppp = PPPIndex({("AAA", 2024): 1000, ("BBB", 2024): 1000},
                            {("AAA", 2024, "EUR"): 0.5, ("BBB", 2024, "EUR"): 0.5})

    def test_converts_millions_and_divides(self):
        self.assertEqual(self.ppp.per_capita(self.db, "AAA", 2024, "GF07"), 4000)

    def test_missing_currency(self):
        self.assertIsNone(self.ppp.per_capita(self.db, "BBB", 2024, TOTAL))

    def test_missing_category_vs_zero(self):
        self.assertIsNone(self.ppp.per_capita(self.db, "AAA", 2024, "GF09"))
        self.assertEqual(self.ppp.per_capita(self.db, "AAA", 2024, "GF01"), 0)

    def test_missing_population(self):
        self.ppp.population.clear()
        self.assertIsNone(self.ppp.per_capita(self.db, "AAA", 2024, "GF07"))

    def test_ranking_omits_missing(self):
        self.assertEqual(self.ppp.ranking(self.db, 2024, TOTAL), [("AAA", 20000)])

    def test_real_inputs(self):
        db = SpendingDatabase.load()
        ppp = PPPIndex.load()
        self.assertAlmostEqual(ppp.per_capita(db, "USA", 2024, "GF07"), 8859.661317, places=4)
        self.assertAlmostEqual(ppp.per_capita(db, "DEU", 2024, "GF07"), 5625.041691, places=4)
        self.assertAlmostEqual(ppp.per_capita(db, "JPN", 2024, "GF07"), 4114.373790, places=4)
        self.assertEqual(len(ppp.ranking(db, 2024, "GF07")), 33)
        self.assertIsNone(ppp.per_capita(db, "EU27_2020", 2024, TOTAL))
