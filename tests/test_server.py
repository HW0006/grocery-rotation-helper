import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import server


class Tests(unittest.TestCase):
    def setUp(self):
        # Use a temporary plan so tests never touch a real one
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(setattr, server, "DATA", server.DATA)
        server.DATA = Path(tmp.name) / "new" / "plan.json"

    def test_demo_numbers(self):
        self.assertIn("Total: $50.00 of $60.00", server.get_order())
        over = server.get_order(fees_and_tip=12)
        self.assertIn("Over by $2.00. Remove: 1 of the Lentil Soup. New total: $58.00", over)
        server.update_item("basket a", "avocado", price=2)
        self.assertIn("New total: $59.50", server.get_order(fees_and_tip=12))

    def test_rotation_with_three_baskets(self):
        plan = {"first_order": "2027-01-01", "every_days": 7, "baskets": {"A": {}, "B": {}, "C": {}}}
        for today, want in [(date(2026, 12, 1), (date(2027, 1, 1), "A")), (date(2027, 1, 2), (date(2027, 1, 8), "B")),
                            (date(2027, 1, 15), (date(2027, 1, 15), "C")), (date(2027, 1, 16), (date(2027, 1, 22), "A"))]:
            self.assertEqual(server.next_order(plan, today), want)

    def test_start_empty_and_build_own_plan(self):
        server.reset_plan("empty")
        self.assertIn("empty", server.get_order())
        server.add_item("Weekly", "Rice & Beans", 3, qty=2)
        server.update_settings(store="Corner Shop", budget=5, search_url="https://example.com/s?q={item}")
        server.set_remove_first("weekly", ["rice"])
        text = server.get_order()
        self.assertIn("[Rice & Beans](https://example.com/s?q=Rice+%26+Beans) $6.00", text)
        self.assertIn("Remove: 1 of the Rice & Beans. New total: $3.00", text)
        server.remove_item("Weekly", "rice")
        self.assertEqual(server.load()["baskets"], {})

    def test_bad_input(self):
        for call in (lambda: server.add_item("Basket A", "X", -1), lambda: server.update_item("Basket A", "o", price=1),
                     lambda: server.get_order("Nope"), lambda: server.update_settings(every_days=0),
                     lambda: server.update_settings(search_url="http://example.com")):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
