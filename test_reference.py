"""Cross-check the policy against a separate, single-prior decision tree."""
import unittest
from fractions import Fraction
from functools import cache
from math import gcd

from solver import policy, quote


def continuation(t, q, low, high):
    # Two histories with proportional weights have the same posterior.
    factor = gcd(low, high)
    return factor * best(t, q, low // factor, high // factor)


@cache
def best(t, q, low, high):
    """Total payoff across (low + high) * 6**t equally weighted paths."""
    if t == 0:
        return 2 * q * (high - low)
    return max(payoffs(t, q, low, high).values())


def payoffs(t, q, low, high):
    """Count cash on fills and settle the whole position at the last step."""
    remaining = t - 1
    paths = 6**remaining
    idle = best(remaining, q, low, high)
    values = {"pass": 6 * idle}
    if q < 2:
        buy = (4 * low + high) * paths + continuation(remaining, q + 1, 4 * low, high)
        # Without an ask, a customer buy looks the same as an idle round.
        values["bid"] = buy + continuation(remaining, q, 2 * low, 5 * high)
    if q > -2:
        sell = (low + 4 * high) * paths + continuation(remaining, q - 1, low, 4 * high)
        values["ask"] = sell + continuation(remaining, q, 5 * low, 2 * high)
    if -2 < q < 2:
        values["both"] = buy + sell + idle
    return values


class ReferenceTest(unittest.TestCase):
    def test_all_policy_intervals(self):
        """Check each switch, both extremes, and the interior of every piece."""
        for t in range(1, 13):
            for q in range(-2, 3):
                edges = [start for start, _ in policy(t, q)] + [Fraction(1)]
                midpoints = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
                for p in edges + midpoints:
                    low, high = p.denominator - p.numerator, p.numerator
                    values = payoffs(t, q, low, high)
                    optimum = max(values.values())
                    # quote() excludes the position held at the start.
                    expected = Fraction(optimum, p.denominator * 6**t) - q * (4 * p - 2)
                    action, value = quote(t, q, p)
                    with self.subTest(t=t, q=q, p=p):
                        self.assertEqual(value, expected)
                        self.assertEqual(values.get(action), optimum)
                best.cache_clear()


if __name__ == "__main__":
    unittest.main()
