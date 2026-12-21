import unittest
from analyse import DATA, analyse, compare, leaderboard, per_game, read_table


class Audit(unittest.TestCase):
    def setUp(self):
        self.games = read_table(DATA, "games.csv")
        self.times = read_table(DATA, "runtime.csv")
        self.data = analyse()

    def test_different_winners(self):
        r = self.data["arc2"]
        self.assertEqual((r["n"], r["repeat_pairs"]), (13, 5))
        self.assertEqual((r["top_public"]["variant"], r["top_private"]["variant"]), ("1 Nov", "31 Oct"))
        self.assertEqual(r["private_gap"], 5.42)
        self.assertEqual(r["largest_absolute_public_change"], 6.39)

    def test_counts_include_failed_attempts(self):
        f, s = self.data["arc3"]["flash"], self.data["arc3"]["swift"]
        self.assertEqual((f["levels"], s["levels"]), (24, 10))
        self.assertEqual((f["tokens"], s["tokens"]), (1752456, 1881032))
        self.assertAlmostEqual(s["tokens_per_clear"], 188103.2)
        self.assertGreater(s["tokens_per_second"], f["tokens_per_second"])
        self.assertLess(s["clears_per_min"], f["clears_per_min"])

    def test_omissions(self):
        g = self.data["arc3"]["games"]
        self.assertEqual((g["flash_wins"], g["ties"], g["swift_wins"]), (8, 2, 0))
        self.assertEqual((g["min_gap_after_one_omission"], g["max_gap_after_one_omission"]), (10, 14))

    def test_no_duplicate_games(self):
        with self.assertRaises(ValueError):
            per_game(self.games + self.games[:1])

    def test_unmatched_budgets(self):
        self.times[0]["configured_sec"] = "2000"
        with self.assertRaises(ValueError):
            compare(self.games, self.times)

    def test_missing_reference(self):
        with self.assertRaises(ValueError):
            leaderboard([dict(variant="x", run="repeat")])

    def test_no_clears(self):
        for g in self.games:
            g["swift_levels"] = "0"
        self.times[1]["failed_tokens"] = "1881032"
        self.assertIsNone(compare(self.games, self.times)["swift"]["tokens_per_clear"])
