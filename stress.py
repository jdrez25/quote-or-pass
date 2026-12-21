"""Reprice a fixed quoting rule under different order streams.

The dealer always filters orders using the original 4:1 model. Only the
evaluator sees orders that missed the dealer and the true settlement.
"""
from collections import Counter
from fractions import Fraction

from solver import events, quote


def update(prior, event):
    high = prior * event.high
    return high / (high + (1 - prior) * event.low)


def histories(rounds):
    """Count latent histories by buys, sells, cash and inventory.

    The prior is part of the dealer's state. Counts of customer orders
    are bookkeeping for the evaluator and never enter the quoting rule.
    """
    if type(rounds) is not int or rounds < 0:
        raise ValueError("rounds must be a nonnegative integer")
    states = Counter({(0, 0, 0, 0, Fraction(1, 2)): 1})
    for t in range(rounds, 0, -1):
        following = Counter()
        for (buys, sells, cash, q, p), count in states.items():
            action, _ = quote(t, q, p)
            observed = {e.change: e for e in events(action)}
            for order in (-1, 0, 1):  # customer sells, stays out, buys
                fill = observed.get(-order, observed[0])
                dq = fill.change
                key = (buys + (order == 1), sells + (order == -1),
                       cash + abs(dq), q + dq, update(p, fill))
                following[key] += count
        states = following

    counts = Counter()
    for (buys, sells, cash, q, _), count in states.items():
        counts[buys, sells, cash, q] += count
    return counts


def distribution(counts, rounds, accuracy):
    """Exact terminal P&L probabilities for a given order direction accuracy."""
    accuracy = Fraction(accuracy)
    if not 0 <= accuracy <= 1:
        raise ValueError("accuracy must be between zero and one")
    right = 5 * accuracy
    wrong = 5 - right
    mass = Counter()
    for (buys, sells, cash, q), count in counts.items():
        # Idle rounds each have weight one in both regimes.
        mass[cash + 2 * q] += count * right**buys * wrong**sells
        mass[cash - 2 * q] += count * wrong**buys * right**sells
    scale = 2 * 6**rounds
    if sum(mass.values()) != scale:
        raise ValueError("history weights do not sum to one")
    return {pnl: weight / scale for pnl, weight in sorted(mass.items()) if weight}


def main():
    print("Rounds  Opening quote*   Expected ticks")
    for t in range(1, 13):
        action, value = quote(t, 0, Fraction(1, 2))
        print(f"{t:6}  {action:14}  {float(value):.6f}")
    print("*A bid and an ask tie at even odds with 2 through 9 rounds left.")
    rounds = 10
    counts = histories(rounds)
    print(f"\n{3**rounds:,} order histories, {len(counts):,} terminal summaries")
    print("Accuracy   E[P&L]    P(loss)")
    for percent in (50, 60, 70, 80, 90, 95, 100):
        dist = distribution(counts, rounds, Fraction(percent, 100))
        mean = sum(x * p for x, p in dist.items())
        loss = sum(p for x, p in dist.items() if x < 0)
        print(f"{percent:7}%  {float(mean):+8.4f}   {float(loss):7.2%}")


if __name__ == "__main__":
    main()
