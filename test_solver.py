import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import product
from random import Random

from solver import ACTIONS, Plan, backup, envelope, events, legal, policy, quote
from stress import distribution, histories, update


class TestQuotes(unittest.TestCase):
    def test_no_fill_updates(self):
        for action, expected in zip(ACTIONS, (F(1, 2), F(5, 7), F(2, 7), F(1, 2))):
            outcomes = list(events(action))
            self.assertEqual(sum(e.low for e in outcomes), 6)
            self.assertEqual(sum(e.high for e in outcomes), 6)
            idle = next(e for e in outcomes if not e.change)
            self.assertEqual(update(F(1, 2), idle), expected)

    def test_exact_ties(self):
        self.assertEqual(quote(1, 0, F(3, 7)), ("pass", 0))
        self.assertEqual(quote(1, 0, F(4, 7)), ("bid", 0))
        self.assertEqual(quote(2, 0, F(1, 2)), ("bid", F(1, 8)))
        self.assertEqual(quote(1, 0, F(4, 7) - F(1, 10**30)), ("pass", 0))

    def test_opening_changes_at_ten(self):
        for t in range(1, 13):
            scores = {a: max(plan.low + plan.high for plan in backup(a, 0, t))
                      for a in ACTIONS}
            winners = {a for a in scores if scores[a] == max(scores.values())}
            if t == 1:
                expected = {"pass"}
            elif t < 10:
                expected = {"bid", "ask"}
            else:
                expected = {"both"}
            self.assertEqual(winners, expected)

    def test_symmetry_and_position_limit(self):
        for t in range(1, 13):
            for q in range(-2, 3):
                pieces = policy(t, q)
                mirror = policy(t, -q)
                self.assertEqual([(p.low, p.high) for _, p in pieces],
                                 [(p.high, p.low) for _, p in reversed(mirror)])
                for _, plan in pieces:
                    self.assertTrue(legal(plan.action, q))
                for (a, first), (b, second) in zip(pieces, pieces[1:]):
                    self.assertLess(a, b)
                    self.assertLess(first.slope, second.slope)
                    self.assertEqual(first.value(b), second.value(b))

    def test_hull_against_direct_maximum(self):
        rng = Random(203)
        for _ in range(50):
            lines = [Plan(rng.randrange(-6, 7), rng.randrange(-6, 7), "pass")
                     for _ in range(20)]
            hull = envelope(lines)
            for i in range(51):
                p = F(i, 50)
                winner = next(line for left, line in reversed(hull) if left <= p)
                self.assertEqual(winner.value(p), max(line.value(p) for line in lines))

    def test_input_errors_even_with_warm_cache(self):
        policy(1, 0)
        for t, q in ((-1, 0), (True, 0), (1, 0.0), (1, 3)):
            with self.assertRaises(ValueError):
                policy(t, q)
        with self.assertRaises(ValueError):
            quote(2, 0, F(-1, 10))


def replay(tape):
    """Filter one raw order tape directly in odds space."""
    q = cash = 0
    odds = F(1)
    for i, order in enumerate(tape):
        action, _ = quote(len(tape) - i, q, odds / (1 + odds))
        if action in ("bid", "both") and order == "sell":
            q += 1
            cash += 1
            odds /= 4
        elif action in ("ask", "both") and order == "buy":
            q -= 1
            cash += 1
            odds *= 4
        elif action == "bid":
            odds *= F(5, 2)
        elif action == "ask":
            odds *= F(2, 5)
    return cash, q


class TestStress(unittest.TestCase):
    def test_short_tape_by_hand(self):
        self.assertEqual(distribution(histories(2), 2, F(4, 5)),
                         {-1: F(7, 18), 0: F(29, 72), 2: F(1, 9), 3: F(7, 72)})

    def test_enumerate_unobserved_orders(self):
        t = 5
        counts = Counter()
        for tape in product(("buy", "sell", "idle"), repeat=t):
            cash, q = replay(tape)
            counts[tape.count("buy"), tape.count("sell"), cash, q] += 1
        self.assertEqual(histories(t), counts)

    def test_forward_distribution_equals_backward_value(self):
        for t in range(13):
            counts = histories(t)
            self.assertEqual(sum(counts.values()), 3**t)
            dist = distribution(counts, t, F(4, 5))
            self.assertEqual(sum(dist.values()), 1)
            self.assertEqual(sum(p * x for x, p in dist.items()), quote(t, 0, F(1, 2))[1])

    def test_loss_risk_when_orders_are_more_informed(self):
        # Reweight the same histories. The dealer still assumes 80% accuracy.
        counts = histories(10)
        for accuracy, loss_pct in [(F(4, 5), 15.21), (F(19, 20), 59.99)]:
            dist = distribution(counts, 10, accuracy)
            loss = sum(p for x, p in dist.items() if x < 0)
            self.assertAlmostEqual(float(100 * loss), loss_pct, places=2)
            self.assertGreater(sum(x * p for x, p in dist.items()), 0)

    def test_perfectly_informed_orders(self):
        # Once every buy signals high and every sell signals low, a fill loses a tick.
        dist = distribution(histories(10), 10, 1)
        self.assertLessEqual(max(dist), 0)
        self.assertLess(sum(p * x for x, p in dist.items()), 0)


if __name__ == "__main__":
    unittest.main()
