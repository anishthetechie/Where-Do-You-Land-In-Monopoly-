# Where Do You Land in Monopoly? The Board as a Weighted Directed Graph

CS 313E Term Project: Anish and Win

The program models the 40 squares of a Monopoly board as a weighted directed graph.
An edge i → j means a player on square i can end the turn on square j, and its weight
is the probability of that move. The program answers three questions:

1. Which squares are landed on most often in the long run?
2. What is the fewest number of turns needed to reach each square from Go, and which
   route achieves it? (breadth-first search)
3. What is the probability of landing on a given square, such as Boardwalk, within the
   first n turns? (depth-first search)

A game simulator, with card decks stored as queues, checks the results.

- **v1:** dice + Go To Jail
- **v2 (the improvement):** adds the Chance and Community Chest cards

## How to run

Requires Python 3.8+. Only the standard library is needed. `matplotlib` is optional
and used for the bar chart.

```
python main.py                    # runs v1 and v2 and compares them (about 3 seconds)
python main.py --version v2       # one version only
python main.py --turns 200000     # fewer simulated turns
python main.py --seed 42          # different random seed
python main.py --no-plot          # skip the bar chart
python -m unittest tests.py -v    # run the 17 unit tests
```

Outputs are written to `results/`:
- `probabilities.csv`: graph and simulated probability for every square
- `landing_probabilities.png`: bar chart comparing v1 and v2
- `output.txt`: saved console output from a run with the default settings

## Files

| File | Contents |
|---|---|
| `data/board.csv` | 40 squares: number, name, type, color group |
| `data/cards.csv` | 16 Chance and 16 Community Chest cards and their effects |
| `board.py` | `Board`: `load()`, `nearest(kind, pos)`, `resolve(square)` (recursive) |
| `cards.py` | `CardDeck`: deck stored in a `deque`; `draw()` takes the front card and puts it at the back |
| `graph.py` | `BoardGraph`: `build()`, `long_run_probabilities()`, `fewest_turns()` (BFS), `chance_within(target, n)` (recursive DFS), `top_squares(k)` (heap) |
| `simulator.py` | `Simulator`: `run(n_turns, seed)` plays the game and counts landings in a dictionary |
| `main.py` | Runs v1/v2 and prints all results; saves the CSV and chart |
| `tests.py` | 17 unit tests |

## Data structures and algorithms

| Data structure / algorithm | Where it is used |
|---|---|
| Graph (adjacency list: dict of dicts) | `adj[i][j]` = P(land on j next turn \| on i) |
| Dictionary | Landing counts, BFS distances and parents |
| Queue (`deque`) | Card decks; BFS frontier |
| Heap (`heapq`) | Top-k most-landed squares |
| Breadth-first search | Fewest turns from Go, and the route (via parents) |
| Depth-first search (recursive) | Chance of landing on a target within n turns |
| Recursion | `Board.resolve()` and `Simulator.settle()` for chained card moves |

## Modeling assumptions

- The program records the square where each turn ends. A player who lands on Go To Jail
  ends the turn on Jail, so Go To Jail always has probability 0.
- The doubles rules, getting out of Jail, and all money are not modeled.
- In the graph, every card draw has probability 1/16. The simulator uses real queues,
  so a card that was just drawn cannot come up again for 15 draws.


## References

1. Hasbro, *Monopoly* official game instructions (standard U.S. edition).
2. Cormen, Leiserson, Rivest and Stein, *Introduction to Algorithms*, 3rd ed., MIT Press,
   2009, Ch. 22 (BFS and DFS).
3. Ash and Bishop, "Monopoly as a Markov process," *Mathematics Magazine* 45(1), 1972.
4. Python 3 documentation: `collections.deque`, `heapq`, `random`, `unittest`.
