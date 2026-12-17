"""Unittest-style tests also discoverable and runnable by pytest."""
import unittest
import tempfile
import csv
from pathlib import Path
from spending import SpendingDatabase, Observation, CategoryTree, FUNCTIONS, TOTAL, AGGREGATES

class TestContracts(unittest.TestCase):
    def setUp(self):
        def o(amount): return Observation(amount,"EUR","OECD","A")
        self.db = SpendingDatabase({
            "AAA": {2024:{TOTAL:o(200),"GF07":o(40),"GF0701":o(12),"GF0702":o(28),
                          "GF09":o(20),"GF0901":o(20)},
                    2022:{TOTAL:o(100),"GF07":o(10)}},
            "BBB": {2024:{TOTAL:o(400),"GF07":o(120),"GF09":o(0)}},
            "CCC": {2024:{TOTAL:o(100),"GF07":o(30)}},
            "DDD": {2024:{TOTAL:o(0),"GF07":o(10)}},
            "EU27_2020": {2024:{TOTAL:o(100),"GF07":o(90)}}
        }, {"AAA":"A","BBB":"B","CCC":"C","DDD":"D","EU27_2020":"EU"},
        {"GF0701":"Medical products","GF0702":"Outpatient","GF0901":"Primary education"})

    def test_denominator_is_reported_total_not_sum(self):
        self.assertEqual(self.db.share("AAA",2024,"GF07"),20)
    def test_breakdown_excludes_parent_total_and_children(self):
        self.assertEqual([k for k,_ in self.db.breakdown("AAA",2024)],list(FUNCTIONS))
    def test_missing_is_not_zero(self):
        self.assertIsNone(self.db.share("AAA",2024,"GF05"))
        self.assertEqual(self.db.share("BBB",2024,"GF09"),0)
    def test_zero_denominator(self):
        self.assertIsNone(self.db.share("DDD",2024,"GF07"))
    def test_country_ranking_ties_missing_and_aggregate(self):
        self.assertEqual(self.db.ranking(2024,"GF07"),[("BBB",30),("CCC",30),("AAA",20)])
    def test_subtree_does_not_include_sibling_function(self):
        self.assertEqual([k for k,_,_ in self.db.subcategories("AAA",2024,"GF07")],
                         ["GF0701","GF0702"])
        self.assertEqual([v for _,_,v in self.db.subcategories("AAA",2024,"GF07")],[30,70])
    def test_country_without_level_two(self):
        self.assertEqual(self.db.subcategories("BBB",2024,"GF07"),[])
    def test_trend_preserves_gap(self):
        self.assertEqual(self.db.trends("AAA","GF07",2022,2024),[(2022,10),(2023,None),(2024,20)])
    def test_comparison_returns_missing_selection(self):
        self.assertEqual(self.db.comparison(["AAA","XXX"],2024,"GF07"),[("AAA",20),("XXX",None)])
    def test_tree_total_traverses_all_functions(self):
        self.assertIn("GF0701",self.db.tree.descendants(TOTAL))
        self.assertEqual(len(self.db.tree.descendants(TOTAL)),13)

class TestRealData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = SpendingDatabase.load()
    def test_source_counts_and_fallback(self):
        self.assertEqual(self.db.audit["rows"],{"OECD":67666,"Eurostat":71079})
        self.assertEqual(len(self.db.countries()),39)
        self.assertEqual(self.db.source("BGR",2024),"Eurostat")
        self.assertEqual(self.db.source("USA",2024),"OECD")
        self.assertEqual(self.db.source("DEU",2024),"OECD")
    def test_source_integrity(self):
        for years in self.db.index.values():
            for records in years.values():
                self.assertEqual(len({(x.source,x.currency) for x in records.values()}),1)
                self.assertTrue({TOTAL,*FUNCTIONS} <= records.keys())
                self.assertGreater(records[TOTAL].amount,0)
    def test_actual_us_health(self):
        self.assertAlmostEqual(self.db.share("USA",2024,"GF07"),25.73,places=2)
    def test_us_level_two_unavailable(self):
        self.assertEqual(self.db.subcategories("USA",2024,"GF09"),[])
        self.assertGreater(len(self.db.subcategories("DEU",2024,"GF09")),0)
    def test_level_one_sum_reconciles_with_total(self):
        for c,years in self.db.index.items():
            for y in years:
                self.assertAlmostEqual(sum(v for _,v in self.db.breakdown(c,y)),100,delta=0.02)
    def test_index_matches_flat_search(self):
        flat = self.db.observations()
        for c,y,k in [("USA",2024,"GF07"),("JPN",2005,"GF09"),("BGR",2024,"GF10"),("USA",2024,"GF0701")]:
            expected = next((o for a,b,f,o in flat if (a,b,f)==(c,y,k)),None)
            self.assertEqual(self.db.get(c,y,k),expected)
    def test_aggregates_not_ranked(self):
        self.assertFalse(AGGREGATES & {c for c,_ in self.db.ranking(2024,"GF09")})
if __name__ == "__main__":
    unittest.main()
