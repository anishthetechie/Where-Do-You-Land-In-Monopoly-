"""
graph.py - The Monopoly board as a weighted directed graph.

AI authorship: Claude Code assisted us in writing parts of functions like route()
                and top_squares()

Vertices are the 40 squares. An edge i -> j means a player who starts a
turn on square i can end the turn on square j; its weight is the
probability of that happening. The weights leaving each vertex sum to 1.
"""

import heapq
from collections import deque

from board import NUM_SQUARES

# Probability of each dice total with two six-sided dice:
# 2 -> 1/36, 3 -> 2/36, ..., 7 -> 6/36, ..., 12 -> 1/36
DICE = {total: (6 - abs(total - 7)) / 36 for total in range(2, 13)}


class BoardGraph:
    """Adjacency-list graph: adj[i][j] = probability of moving from i to j."""

    def __init__(self, board, level=2):
        self.board = board
        self.level = level
        self.adj = {}                         # dict of dicts
        self.build()

    def build(self):
        """Create every edge: 40 squares x 11 dice totals, then apply the
        rules with Board.resolve()."""
        for i in range(NUM_SQUARES):
            self.adj[i] = {}
            for total, p_roll in DICE.items():
                landing = (i + total) % NUM_SQUARES
                for final, p_rule in self.board.resolve(landing,
                                                        self.level).items():
                    self.adj[i][final] = (self.adj[i].get(final, 0.0)
                                          + p_roll * p_rule)

    def num_edges(self):
        """Total number of edges in the graph."""
        return sum(len(edges) for edges in self.adj.values())

    # Q1: long-run landing probabilities
    def long_run_probabilities(self, tol=1e-10, max_rounds=10_000):
        """Start with all the probability on Go. Each round, every square
        passes its probability along its outgoing edges in proportion to
        their weights. Stop when no square changes by more than `tol`.

        Returns (probabilities as a dict, number of rounds used).
        """
        prob = {i: 0.0 for i in self.adj}
        prob[0] = 1.0                         # everyone starts on Go
        for rounds in range(1, max_rounds + 1):
            new = {i: 0.0 for i in self.adj}
            for u, edges in self.adj.items():
                for v, p in edges.items():
                    new[v] += prob[u] * p
            change = max(abs(new[i] - prob[i]) for i in prob)
            prob = new
            if change < tol:
                return prob, rounds
        return prob, max_rounds

    # Q2: breadth-first search
    def fewest_turns(self, source=0):
        """BFS from `source`. Returns (dist, parent) where dist[v] is the
        fewest turns needed to reach v and parent[v] is the square before v
        on one such shortest route. Edge weights are ignored."""
        dist = {source: 0}
        parent = {source: None}
        queue = deque([source])
        while queue:
            u = queue.popleft()
            for v in sorted(self.adj[u]):     # sorted -> reproducible routes
                if v not in dist:
                    dist[v] = dist[u] + 1
                    parent[v] = u
                    queue.append(v)
        return dist, parent

    @staticmethod
    def route(parent, target):
        """Rebuild the route to `target` by following parents back."""
        if target not in parent:
            return None
        path = [target]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        return path[::-1]

    # Q3: depth-first search
    def chance_within(self, target, n, source=0):
        """Probability of ending at least one of the next `n` turns on
        `target`, starting from `source`.

        Recursive DFS over every sequence of moves of length <= n. The
        probability of a sequence is the product of its edge weights. A path
        stops as soon as it reaches the target, so no outcome is counted
        twice. Time: O(d^n), d = edges per square.
        """
        if n == 0:
            return 0.0
        total = 0.0
        for v, p in self.adj[source].items():
            if v == target:
                total += p
            else:
                total += p * self.chance_within(target, n - 1, v)
        return total

    # Ranking
    @staticmethod
    def top_squares(prob, k=5):
        """Return the k most likely squares as (square, probability),
        using a heap: O(V log k)."""
        return heapq.nlargest(k, prob.items(), key=lambda item: item[1])
