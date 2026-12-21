import unittest
from rerank import aggregate, run, selections


class TestRerank(unittest.TestCase):
    def test_tasks_get_equal_weight(self):
        self.assertEqual(aggregate([(1, True), (2, False), (2, False)]), 50)

    def test_small_pool_and_tie(self):
        self.assertEqual(selections([5], [1])["checker"], [1])
        r = selections([8, 5, 5], [3, 2, 1])
        self.assertEqual(r["tie_break"], [1, 3])
        self.assertEqual(r["rank_sum"], [1, 2])

    def test_invalid(self):
        for counts, order in [([2, 2], [1, 1]), ([1, 2], [1, 2]), ([], [])]:
            with self.assertRaises(ValueError):
                selections(counts, order)

    def test_archive(self):
        scores = run()
        expected = {"published": (24, 15.139), "votes": (22, 13.889),
                    "ceiling": (29, 18.889), "v21_checker": (7, 4.167),
                    "v1_checker": (8, 4.444), "v21_rank_sum": (14, 8.194),
                    "v1_rank_sum": (16, 10.278)}
        for key, (count, pct) in expected.items():
            self.assertEqual(scores[key][0], count)
            self.assertAlmostEqual(scores[key][1], pct, places=3)
        for key in ["v1_tie_break", "v21_tie_break"]:
            self.assertEqual(scores[key], scores["votes"])


if __name__ == "__main__":
    unittest.main()
