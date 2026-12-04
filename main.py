"""
main.py - Runs the Monopoly graph project and prints the results.

AI authorship: Claude Code assisted us in writing the plot(), save_csv()

Usage:
    python main.py                       # run v1 and v2 and compare them
    python main.py --version v2          # run one version only
    python main.py --turns 200000        # fewer simulated turns (faster)
    python main.py --no-plot             # skip the bar chart
"""

import argparse
import csv
import os
import time

from board import Board, NUM_SQUARES
from graph import BoardGraph
from simulator import Simulator

LEVELS = {"v1": 1, "v2": 2}
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "results")
BOARDWALK = 39


def pct(x):
    """Format a probability as a percentage."""
    return f"{100 * x:6.2f}%"


def label(board, square):
    """Name plus number, e.g. 'Chance (22)', so repeated names differ."""
    return f"{board.name(square)} ({square})"


def run_version(board, version, turns, seed):
    """Run every analysis for one version and print the results."""
    level = LEVELS[version]
    print("=" * 72)
    print(f" VERSION {version}: "
          + ("dice + Go To Jail" if level == 1
             else "dice + Go To Jail + Chance/Community Chest cards"))
    print("=" * 72)

    # Build the graph
    graph = BoardGraph(board, level)
    print(f"Graph: {NUM_SQUARES} vertices, {graph.num_edges()} edges")

    # Q1: long-run probabilities (graph) vs simulation
    start = time.time()
    prob, rounds = graph.long_run_probabilities()
    print(f"Long-run probabilities converged in {rounds} rounds "
          f"({time.time() - start:.2f} s)")

    start = time.time()
    sim = Simulator(board, level).run(turns, seed)
    freq = sim.frequencies()
    print(f"Simulated {turns:,} turns ({time.time() - start:.2f} s)\n")

    print(f"{'#':>2}  {'Square':<24}{'Graph':>9}{'Simulated':>11}"
          f"{'Diff (pp)':>11}")
    for i in range(NUM_SQUARES):
        diff = 100 * (freq[i] - prob[i])
        print(f"{i:>2}  {board.name(i):<24}{pct(prob[i]):>9}"
              f"{pct(freq[i]):>11}{diff:>+11.3f}")
    max_diff = max(abs(freq[i] - prob[i]) for i in prob)
    tvd = 0.5 * sum(abs(freq[i] - prob[i]) for i in prob)
    print(f"\nLargest difference: {100 * max_diff:.3f} percentage points; "
          f"total variation distance: {tvd:.4f}")

    print("\nTop 5 squares (heap):")
    for rank, (sq, p) in enumerate(BoardGraph.top_squares(prob, 5), 1):
        print(f"  {rank}. {label(board, sq):<29}{pct(p)}")

    # Q2: BFS
    dist, parent = graph.fewest_turns(0)
    print("\nFewest turns from Go (BFS):")
    for target in (10, 24, BOARDWALK):
        path = BoardGraph.route(parent, target)
        names = " -> ".join(board.name(s) for s in path)
        print(f"  {board.name(target):<24}{dist[target]} turn(s): {names}")
    unreachable = [board.name(s) for s in range(NUM_SQUARES) if s not in dist]
    print(f"  Squares that can never be the end of a turn: "
          f"{', '.join(unreachable) if unreachable else 'none'}")

    # Q3: DFS
    print("\nChance of landing on Boardwalk within the first n turns (DFS):")
    within = {}
    for n in (1, 2, 3, 4):
        within[n] = graph.chance_within(BOARDWALK, n, 0)
        print(f"  n = {n}: {pct(within[n])}")

    return {"prob": prob, "freq": freq, "dist": dist, "within": within}


def compare(board, r1, r2):
    """Print how adding the cards (v2) changes the results of v1."""
    print("=" * 72)
    print(" IMPROVEMENT: v1 -> v2 (effect of adding the cards)")
    print("=" * 72)
    changes = sorted(range(NUM_SQUARES),
                     key=lambda i: r2["prob"][i] - r1["prob"][i])
    print("Largest increases:")
    for i in reversed(changes[-6:]):
        print(f"  {label(board, i):<29}{pct(r1['prob'][i])} ->"
              f"{pct(r2['prob'][i])}")
    print("Largest decreases:")
    for i in changes[:4]:
        print(f"  {label(board, i):<29}{pct(r1['prob'][i])} ->"
              f"{pct(r2['prob'][i])}")
    print(f"\nFewest turns from Go to Boardwalk: {r1['dist'][BOARDWALK]} (v1)"
          f" -> {r2['dist'][BOARDWALK]} (v2)")
    for n in (3, 4):
        print(f"Chance of Boardwalk within {n} turns: {pct(r1['within'][n])}"
              f" (v1) -> {pct(r2['within'][n])} (v2)")


def save_csv(board, results):
    """Write every square's probabilities to results/probabilities.csv."""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "probabilities.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        header = ["square", "name"]
        for v in results:
            header += [f"{v}_graph", f"{v}_simulated"]
        writer.writerow(header)
        for i in range(NUM_SQUARES):
            row = [i, board.name(i)]
            for v in results:
                row += [f"{results[v]['prob'][i]:.6f}",
                        f"{results[v]['freq'][i]:.6f}"]
            writer.writerow(row)
    print(f"\nSaved {path}")


def plot(board, results):
    """Bar chart of the graph's long-run probabilities for each version."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed; skipping the chart.")
        return
    os.makedirs(RESULTS_DIR, exist_ok=True)
    xs = list(range(NUM_SQUARES))
    width = 0.8 / len(results)
    fig, ax = plt.subplots(figsize=(14, 5))
    for k, (version, res) in enumerate(results.items()):
        ax.bar([x + (k - (len(results) - 1) / 2) * width for x in xs],
               [100 * res["prob"][x] for x in xs], width, label=version)
    ax.axhline(100 / NUM_SQUARES, color="gray", linestyle="--", linewidth=1,
               label="1/40 = 2.5%")
    ax.set_xticks(xs)
    ax.set_xticklabels([board.name(x) for x in xs], rotation=90, fontsize=7)
    ax.set_ylabel("Long-run probability (%)")
    ax.set_title("Where do players end their turn? (graph model)")
    ax.legend()
    fig.tight_layout()
    path = os.path.join(RESULTS_DIR, "landing_probabilities.png")
    fig.savefig(path, dpi=150)
    print(f"Saved {path}")


def main():
    parser = argparse.ArgumentParser(description="Monopoly board as a graph")
    parser.add_argument("--version", choices=["v1", "v2", "both"],
                        default="both")
    parser.add_argument("--turns", type=int, default=1_000_000,
                        help="number of simulated turns")
    parser.add_argument("--seed", type=int, default=313,
                        help="random seed for reproducible results")
    parser.add_argument("--no-plot", action="store_true")
    args = parser.parse_args()

    board = Board()
    versions = ["v1", "v2"] if args.version == "both" else [args.version]
    results = {}
    for version in versions:
        results[version] = run_version(board, version, args.turns, args.seed)
        print()
    if len(results) == 2:
        compare(board, results["v1"], results["v2"])

    save_csv(board, results)
    if not args.no_plot:
        plot(board, results)


if __name__ == "__main__":
    main()
