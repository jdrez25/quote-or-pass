# Quote or pass?

I lose 1/12 of a tick on average if I post a bid at even odds and the game ends there. Give me one more round and I’d take that bet. Why?

I can post a bid, an ask, both or neither. If I only post a bid and nobody sells, the probability of a high settlement rises from 50% to about 71%. With a round left, I can use that information.

With zero inventory and a 50% prior, **pass with one round left, quote one side with two through nine, and quote both with ten through twelve**. At nine rounds, quoting both costs 0.0123 ticks relative to quoting one side. At ten it gains 0.0141 ticks.

![Opening quote by prior for an initially flat dealer. With ten rounds left the dealer quotes both sides between roughly 48.06% and 51.94%.](opening.svg)

[Exact solver](solver.py) · [Independent reference](test_reference.py) · [Order-flow stress test](stress.py)

## Try it

Run with Python 3.10 or newer. The solver, figure and interactive walkthrough use the standard library.

```sh
python build.py
python stress.py
python -m unittest discover -v
```

Open `dist/play.html` offline. Set two rounds and 50%. Choose **Bid**, then **No fill**. The best next quote is another bid. Click **Undo** and try **Bid filled** instead. Now the best move is to sell. The walkthrough rounds the numbers for display.

## Why a missed fill matters

Settlement is fixed at either −2 or +2 ticks. Quotes are always one unit at −1 (bid) or +1 (ask). Inventory must stay between −2 and +2. The dealer observes fills only. Given settlement, customer actions are independent between rounds.

| Settlement | Customer sells | Customer buys | Idle |
| --- | ---: | ---: | ---: |
| −2 | 4/6 | 1/6 | 1/6 |
| +2 | 1/6 | 4/6 | 1/6 |

Consider a bid at even odds. It loses one tick on a fill at low settlement and gains three at high settlement. Its expected payoff in isolation is **−1/12** tick. With one further round, the dealer can condition the next quote on the outcome.

| Observation | Probability | Updated P(+2) | Best next quote | Expected gain next round |
| --- | ---: | ---: | --- | ---: |
| Bid filled | 5/12 | 1/5 | Ask | 4/15 |
| No fill | 7/12 | 5/7 | Bid | 1/6 |

The two-round value is $-1/12+(5/12)(4/15)+(7/12)(1/6)=1/8$ tick. Passing leaves the prior unchanged and earns zero. Quoting both sides also reveals whether a buyer arrived, but the extra exposure brings the value down to 1/18 tick. A longer horizon gives the dealer more chances to use that information.

## Solving for every prior

For a fixed contingent plan, let $L$ and $H$ be the expected payoffs conditional on low and high settlement. At prior $p$ its value is $(1-p)L+pH$. Taking the maximum over plans gives a convex, piecewise linear function. This is the two-state case of [finite-horizon POMDP value iteration](https://www.pomdp.org/tutorial/pomdp-solving.html).

I used one property of this model to avoid trying every combination of future quotes in `backup`. Each observation changes the posterior monotonically with the prior. For an observation with conditional counts $l,h$, a child policy switches at posterior $b$ when the parent prior reaches

$$
p = \frac{bl}{bl + (1-b)h}.
$$

Map the switches back to the parent, sort them and update only the payoff terms that change. Between adjacent switches the best continuation for every observation stays fixed. At twelve rounds, a two-sided opening quote with zero inventory has **212 × 212 × 228 = 10,247,232** combinations of child pieces. The sweep yields **310** candidate lines for that action before the final maximization. I counted candidate plans. I didn’t time the two approaches.

For $K$ input pieces across a state's feasible actions and observations, sorting and hull construction take $O(K \log K)$ arithmetic operations and $O(K)$ temporary space. Integer bit lengths grow with the horizon. The solver scales conditional values by $6^t$ and uses rational intersections. At a switch it selects the line on the right. At even odds this breaks the one-sided tie in favor of a bid.

## When the order model is wrong

The dealer assumes 80% of active customers trade in the direction of settlement. Keep the policy and its belief updates fixed, change that fraction in the order generator, and keep the idle probability at 1/6. The evaluator tracks customer orders even when the dealer cannot see them.

| Actual directional accuracy | Mean P&L, ticks | Probability of loss |
| ---: | ---: | ---: |
| 70% | +4.2241 | 5.78% |
| 80% | +3.0795 | 15.21% |
| 90% | +1.2989 | 38.60% |
| 95% | +0.2298 | 59.99% |
| 100% | −0.9190 | 91.67% |

I grouped all 59,049 ten-round customer histories into 356 terminal summaries. At 95% the mean is still positive even though most paths lose money. At 100% every fill loses a tick.

This is a synthetic decision problem. Prices never move, the customer ignores the dealer's inventory, and there are no fees, queue positions or competing dealers. The objective is expected terminal cash plus inventory times settlement. The results describe this model only.

## Checks

- [The reference calculation](test_reference.py) solves each prior separately, accumulating cash and settling inventory at the end. It checks the selected action and value at every switch, endpoint and interval midpoint across 60 horizon–inventory pairs, **9,838 comparisons** in total.
- [The remaining tests](test_solver.py) cover exact ties, symmetry, inventory limits and a direct enumeration of short order histories. Forward terminal means agree exactly with backward values through twelve rounds under the assumed model.
- `python figure.py` regenerates the opening chart from the policy. The chart groups horizons with identical opening decisions.
- After building the HTML, `node --test test_model.mjs` checks the JavaScript implementation against the bundled decision table at 60,060 grid points and at the start and midpoint of every policy interval. It also checks cash, inventory limits and posterior probabilities. This optional check uses Node.js 22 or newer.
