"""
Bankroll analysis: what the derived strategy's edge means for a real stake.

1. Plays N hands with the derived strategy on the existing engine and records
   the result of every hand (in units of the initial bet).
2. Kelly criterion: the growth-optimal bet is roughly edge / variance of a hand.
   Also computes the expected log-growth of the bankroll for a range of bet
   sizes, straight from the simulated outcome distribution.
3. Risk of ruin: flat-betting one unit from bankrolls of 20, 50 and 100 units,
   estimates the chance of losing the whole bankroll within a given number of
   hands, by resampling the simulated hand results (Monte Carlo paths).

Needs numpy and matplotlib (the engine itself is standard library only).
Run: python bankroll.py
"""

import json
import math
import os
import random
import time

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import game_engine as bj
import strategies as strats

N_HANDS = 5_000_000          # hands simulated with the engine (same seed and count as simulations.py)
SEED = 6969                  # same seed as simulations.py
BANKROLLS = [20, 50, 100]    # starting bankrolls, in units of the flat bet
HORIZON = 10_000             # hands per path
PATHS = 20_000               # Monte Carlo paths per bankroll
PATH_SEED = 2026

PAPER, INK, BLUE, MUTE = '#F6F4EE', '#16181B', '#1C47B8', '#57544E'


def simulate_hands(n=N_HANDS, seed=SEED):
    """Result of every hand, in units of the initial bet."""
    random.seed(seed)
    shoe = bj.Shoe(6)
    strategy = strats.table_strategy(strats.load_table('basic_strategy_N=20000.json'))
    return np.array([bj.play_round(shoe, strategy) for _ in range(n)], dtype=float)


def log_growth(outcomes, fractions):
    """Expected log-growth per hand when betting a fraction f of the bankroll.
    A hand can lose more than the bet (doubles, splits), so f is capped where
    the worst hand would wipe out the bankroll."""
    worst = outcomes.min()
    g = []
    for f in fractions:
        if 1 + f * worst <= 0:
            g.append(np.nan)
        else:
            g.append(np.mean(np.log1p(f * outcomes)))
    return np.array(g)


def ruin_curves(outcomes, bankrolls, horizon=HORIZON, paths=PATHS, seed=PATH_SEED, chunk=2_000):
    """P(bankroll hits zero by hand t) for each bankroll, flat 1-unit bets,
    resampling hands independently from the simulated distribution."""
    rng = np.random.default_rng(seed)
    ruined_at = {b: np.full(paths, horizon + 1) for b in bankrolls}
    for start in range(0, paths, chunk):
        stop = min(start + chunk, paths)
        draws = rng.choice(outcomes, size=(stop - start, horizon))
        wealth = np.cumsum(draws, axis=1)
        running_min = np.minimum.accumulate(wealth, axis=1)
        for b in bankrolls:
            hit = running_min <= -b
            first = np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, horizon + 1)
            ruined_at[b][start:stop] = first
    t = np.arange(1, horizon + 1)
    return t, {b: np.searchsorted(np.sort(ruined_at[b]), t, side='right') / paths for b in bankrolls}


def style(ax):
    ax.set_facecolor(PAPER)
    for s in ax.spines.values():
        s.set_color(INK)
        s.set_linewidth(0.8)
    ax.tick_params(colors=INK, labelsize=9)
    ax.grid(color='#CBC6BA', linewidth=0.6)
    ax.set_axisbelow(True)


def main():
    os.makedirs('images', exist_ok=True)

    start = time.time()
    outcomes = simulate_hands()
    mu = outcomes.mean()
    var = outcomes.var(ddof=1)
    sd = math.sqrt(var)
    se = sd / math.sqrt(len(outcomes))
    print(f'{len(outcomes):,} hands in {time.time() - start:.0f}s')
    print(f'Edge per hand: {mu * 100:.2f}% (95% CI {(mu - 1.96 * se) * 100:.2f}% to {(mu + 1.96 * se) * 100:.2f}%)')
    print(f'Std dev per hand: {sd:.3f} units, variance {var:.3f}')

    # Kelly
    kelly = mu / var
    fractions = np.linspace(0, 0.05, 101)
    g = log_growth(outcomes, fractions)
    print(f'Kelly fraction (edge / variance): {kelly * 100:.2f}% of bankroll -> bet nothing')

    # Risk of ruin
    t, curves = ruin_curves(outcomes, BANKROLLS)
    checkpoints = [100, 1_000, 5_000, 10_000]
    ruin_table = {b: {n: float(curves[b][n - 1]) for n in checkpoints} for b in BANKROLLS}
    for b in BANKROLLS:
        print(f'Bankroll {b:>3} units: ' + ', '.join(f'{n:,} hands {ruin_table[b][n] * 100:.1f}%' for n in checkpoints))

    # Expected loss and chance of being ahead after n hands (normal approximation)
    ahead = {n: 0.5 * math.erfc(-(mu * n) / (sd * math.sqrt(n)) / math.sqrt(2)) for n in checkpoints}
    for n in checkpoints:
        print(f'After {n:,} hands: expected {mu * n:+.1f} units, P(ahead) {ahead[n] * 100:.1f}%')

    # Hands until the edge outweighs the luck (mean loss = one standard deviation)
    crossover = (sd / mu) ** 2
    print(f'Expected loss equals one standard deviation of luck after {crossover:,.0f} hands')

    results = {
        'hands_simulated': len(outcomes),
        'edge_per_hand': mu,
        'edge_ci95': [mu - 1.96 * se, mu + 1.96 * se],
        'sd_per_hand': sd,
        'variance_per_hand': var,
        'kelly_fraction': kelly,
        'risk_of_ruin_flat_1_unit': {str(b): {str(n): p for n, p in v.items()} for b, v in ruin_table.items()},
        'p_ahead_after_n_hands': {str(n): p for n, p in ahead.items()},
        'hands_until_loss_equals_one_sd': crossover,
        'paths': PATHS,
        'horizon': HORIZON,
    }
    with open('bankroll_results.json', 'w') as f:
        json.dump(results, f, indent=1)

    # Figure 1: risk of ruin
    fig, ax = plt.subplots(figsize=(7, 4.2), facecolor=PAPER)
    style(ax)
    for b, colour, ls in zip(BANKROLLS, [BLUE, INK, MUTE], ['-', '-', '--']):
        ax.plot(t, curves[b] * 100, color=colour, linestyle=ls, linewidth=1.8, label=f'{b}-unit bankroll')
    ax.set_xlabel('Hands played (flat 1-unit bets)', color=INK)
    ax.set_ylabel('Chance the bankroll is gone (%)', color=INK)
    ax.set_title('Risk of ruin with the derived strategy (edge −0.69% per hand)', color=INK, fontsize=11)
    ax.set_xlim(0, HORIZON)
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, labelcolor=INK)
    fig.tight_layout()
    fig.savefig('images/risk_of_ruin.png', dpi=160, facecolor=PAPER)

    # Figure 2: Kelly growth
    fig, ax = plt.subplots(figsize=(7, 4.2), facecolor=PAPER)
    style(ax)
    ax.plot(fractions * 100, g * 1e4, color=BLUE, linewidth=1.8)
    ax.axhline(0, color=INK, linewidth=0.8)
    ax.set_xlabel('Bet size (% of bankroll per hand)', color=INK)
    ax.set_ylabel('Expected log-growth per hand (basis points)', color=INK)
    ax.set_title('Kelly: every bet size shrinks the bankroll, so the best bet is zero', color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig('images/kelly_growth.png', dpi=160, facecolor=PAPER)
    print('Saved images/risk_of_ruin.png, images/kelly_growth.png and bankroll_results.json')


if __name__ == '__main__':
    main()
