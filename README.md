# Monte Carlo Blackjack Strategy Optimiser

A Python blackjack simulator that derives an optimal playing strategy from first principles using Monte Carlo simulation, then evaluates it against simpler strategies with proper statistical confidence intervals.

The derived strategy was built purely by simulation, with no published strategy chart as input. It matches published basic strategy on **98% of decisions** and performs within statistical error of the theoretical optimum.

**Result:** the derived strategy loses **0.69% per hand** (95% CI −0.79% to −0.59%) over 5 million hands, matching the published house edge for these rules. A bankroll analysis then shows why that small edge still makes betting a losing proposition: Kelly sizing says bet nothing, and a 50-unit bankroll is gone within 1,000 hands about one time in five.

<p align="center"><img src="images/derived_strategy.png" alt="Derived strategy grid: hard totals, soft totals and pairs against each dealer up-card, with the six cells that differ from the published chart highlighted in blue" width="420"></p>

## Results

Each strategy was played for 5,000,000 rounds using the same sequence of shuffles.

| Strategy | Mean return per hand | 95% confidence interval | Std dev |
|---|---|---|---|
| Always hit | −88.47% | −88.51% to −88.42% | 0.521 |
| Always stand | −15.74% | −15.83% to −15.65% | 0.992 |
| Mimic the dealer | −5.85% | −5.94% to −5.76% | 0.978 |
| Up-card heuristic | −3.53% | −3.62% to −3.45% | 0.985 |
| **Derived basic strategy** | **−0.69%** | **−0.79% to −0.59%** | **1.152** |

None of the confidence intervals overlap, so each step up the ladder is a statistically significant improvement:

- **Mimic the dealer** shows where the house edge comes from. Player and dealer play identically, but the player acts first and loses whenever they bust, even if the dealer would also have busted.
- **The up-card heuristic** (stand on 12+ against a dealer 2–6, otherwise hit to 17) shows that using the dealer's visible card is worth about 2.3%.
- **The derived strategy** adds doubling, splitting and soft-hand play, worth a further 2.8%. Its result is consistent with the published house edge of roughly 0.6–0.65% for these rules.

## The derived strategy

Derived with 20,000 simulated rounds per action per situation. Cells marked `*` differ from the published chart for these rules; every one of these is a near-tie, with a gap of less than 0.01 units in expected value between the two options.

`H` = hit, `S` = stand, `D` = double (otherwise hit, or stand where that scores higher), `P` = split

```
HARD     2  3  4  5  6  7  8  9 10  A
 17+     S  S  S  S  S  S  S  S  S  S
 13-16   S  S  S  S  S  H  H  H  H  H
 12      H  H  H* S  S  H  H  H  H  H
 11      D  D  D  D  D  D  D  D  D  H*
 10      D  D  D  D  D  D  D  D  H  H
  9      H  D  D  D  D  H  H  H  H  H
 5-8     H  H  H  H  H  H  H  H  H  H

SOFT     2  3  4  5  6  7  8  9 10  A
 20      S  S  S  S  S  S  S  S  S  S
 19      S  S  S  S  S* S  S  S  S  S
 18      S* D  D  D  D  S  S  H  H  H
 17      H  D  D  D  D  H  H  H  H  H
 16      H  H  D  D  D  H  H  H  H  H
 15      H  H  D  D  D  H  H  H  H  H
 14      H  H  H  D  D  H  H  H  H  H
 13      H  H  H  H* D  H  H  H  H  H

PAIRS    2  3  4  5  6  7  8  9 10  A
 A-A     P  P  P  P  P  P  P  P  P  P
 10-10   S  S  S  S  S  S  S  S  S  S
 9-9     P  P  P  P  P  S  P  P  S  S
 8-8     P  P  P  P  P  P  P  P  P  P
 7-7     P  P  P  P  P  P  H  H  H  H
 6-6     P  P  P  P  P  H  H  H  H  H
 5-5     D  D  D  D  D  D  D  D  H  H
 4-4     H  H  H  H* P  H  H  H  H  H
 3-3     P  P  P  P  P  P  H  H  H  H
 2-2     P  P  P  P  P  P  H  H  H  H
```

Increasing the number of simulations visibly improves the table: at 2,000 rounds per action it matched 96% of decisions, and at 100 rounds it made many clearly wrong choices, such as doubling hard 12. The remaining disagreements at 20,000 rounds are decisions where the two options are almost exactly equal in value.

## Bankroll and risk

`bankroll.py` asks what the derived strategy's edge means for someone with a real stake. It plays 5,000,000 hands with the derived strategy (same seed and count as `simulations.py`), records every hand's result, and uses that distribution for three questions.

**What size bet maximises growth? (Kelly criterion)** The growth-optimal fraction of the bankroll to bet is roughly edge ÷ variance. Each hand has a standard deviation of 1.152 units (variance 1.326), so the Kelly fraction is -0.52%. A negative Kelly fraction means the best bet is no bet: computed directly from the simulated outcomes, every bet size from 0 to 5% of the bankroll has negative expected log-growth.

<p align="center"><img src="images/kelly_growth.png" alt="Expected log-growth per hand against bet size, negative for every bet size above zero" width="560"></p>

**How likely is a player to go broke? (risk of ruin)** Flat-betting one unit, 20,000 Monte Carlo paths of up to 10,000 hands, resampling hand results from the simulation:

| Starting bankroll | Ruined within 1,000 hands | 5,000 hands | 10,000 hands |
|---|---|---|---|
| 20 units | 64.2% | 88.0% | 93.5% |
| 50 units | 21.3% | 67.4% | 81.8% |
| 100 units | 0.9% | 34.6% | 59.1% |

<p align="center"><img src="images/risk_of_ruin.png" alt="Chance the bankroll is gone against hands played, for 20, 50 and 100-unit bankrolls" width="560"></p>

**Why does it feel winnable?** Over short sessions, luck swamps the edge. After 100 hands a player is still ahead 47.6% of the time, and after 1,000 hands 42.5%. The expected loss only grows as large as one standard deviation of luck after about 27,672 hands. The casino, playing millions of hands, sees only the edge; a player sees mostly variance.

Limitations: hands are resampled independently, which ignores the small correlation between hands from the same shoe, and the bet is flat (no bet sizing or card counting).

## How it works

### Game engine

`game_engine.py` models the game:

- **`Shoe`** builds and shuffles a multi-deck shoe, deals cards, and reshuffles once 75% has been dealt.
- **`Hand`** holds a hand's cards and calculates its total, whether it is soft (an ace counted as 11), bust, or a blackjack.
- **`play_hand`** plays a single hand by repeatedly asking a strategy for a decision. Splitting is handled **recursively**: a split hand calls `play_hand` on each of its two new hands, so resplits work automatically. It returns a list of results, one per final hand.
- **`settle`** plays the dealer once (only if at least one player hand is still live) and scores every hand.
- **`play_round`** plays a full round from a random deal; **`play_from_position`** plays from a chosen player hand and dealer up-card.

Strategies are plain functions that take the player's hand and the dealer's up-card and return `'hit'`, `'stand'`, `'double'` or `'split'`. The engine carries out the decision and raises an error if it is illegal, so strategies can be swapped without touching the game code.

### Deriving the strategy

`derive_table.py` builds the strategy table by simulation. For every situation (a player hand against a dealer up-card), it:

1. forces each possible first action (hit, stand, double, and split for pairs)
2. plays the rest of the hand using the table built so far
3. averages the result over N rounds, and stores the average for each action

Two techniques make this work:

- **Dependency ordering.** Each entry relies on later decisions already being in the table, so sections are filled in a specific order: hard 20 down to 12 (hitting these only reaches higher hard totals), then soft hands, then hard 11 down to 5 (which can become soft by drawing an ace), then pairs. Pairs are filled twice, so that resplit decisions on the second pass use the first pass's answers.
- **Common random numbers.** Round *i* uses the same seeded shuffle for every action being compared, so the difference between two actions comes from the decision rather than from luck. This greatly reduces the number of rounds needed to separate close decisions.

### Evaluation

`simulations.py` plays each strategy for a large number of rounds and reports the mean return, standard deviation and a 95% confidence interval (mean ± 1.96 × standard deviation ÷ √N). Running totals of the results and their squares are used instead of storing every result, so memory use stays constant however large N is.

## Rules simulated

- 6-deck shoe, reshuffled after 75% penetration
- Dealer hits soft 17 (H17)
- Blackjack pays 3:2
- Doubling allowed on any first two cards, including after a split (DAS)
- Splitting up to 4 hands; split aces receive one card each and cannot be resplit
- A 21 made after a split is not a blackjack
- No surrender or insurance
- The player only makes decisions when the dealer does not have blackjack

## Project structure

| File | Purpose |
|---|---|
| `game_engine.py` | Shoe, hands, dealer play, round logic and settlement |
| `strategies.py` | Baseline strategies, the table-based strategy, and helpers for loading tables |
| `derive_table.py` | Derives the strategy table by Monte Carlo simulation |
| `simulations.py` | Compares strategies with confidence intervals |
| `bankroll.py` | Kelly sizing and risk of ruin for the derived strategy; writes `bankroll_results.json` and the charts in `images/` |
| `basic_strategy_N=*.json` | Derived strategy tables, storing the expected value of every action in every situation |

## Usage

Requires Python 3. The engine, derivation and simulations use only the standard library; `bankroll.py` also needs numpy and matplotlib.

Derive a strategy table (set `N` at the top of the file; run time scales directly with N):

```
python derive_table.py
```

Compare strategies:

```
python simulations.py
```

Bankroll and risk analysis:

```
python bankroll.py
```

## Limitations

- **Representative hands.** Each table entry is computed from one example hand (for instance, hard 16 as 10 + 6). Hands with the same total but different cards behave very slightly differently, because of which cards remain in the shoe. Published basic strategy makes the same simplification.
- **Shared seeds.** Every situation uses the same set of seeded shuffles, so any quirk in that set affects the whole table in the same way. Rerunning with a different seed is a useful check on the near-tied decisions.
- **Split limit.** Resplitting is limited by depth rather than by an exact count of hands, which is nearly equivalent in practice.
- **Chosen cards are not removed from the shoe** when playing from a fixed position, which has a negligible effect with 6 decks.

## AI disclosure

This README was written with AI assistance (Claude, by Anthropic) from the project's code and results, and reviewed by the author. The source code is the definitive description of how the project works.
