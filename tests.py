"""
tests.py - Unit tests for the Monopoly graph project.

AI authorship: we wrote some tests in this file with the help of Claude Code

Run with:  python -m unittest tests.py -v
"""

import unittest

from board import Board, JAIL, GO_TO_JAIL, NUM_SQUARES
from cards import CardDeck
from graph import BoardGraph, DICE
from simulator import Simulator

BOARD = Board()
DICE_ONLY = BoardGraph(BOARD, level=0)
V1 = BoardGraph(BOARD, level=1)
V2 = BoardGraph(BOARD, level=2)


class TestBoardData(unittest.TestCase):
    def test_board_and_cards_loaded(self):
        self.assertEqual(len(BOARD.squares), 40)
        self.assertEqual(BOARD.name(39), "Boardwalk")
        self.assertEqual(len(BOARD.cards["chance"]), 16)
        self.assertEqual(len(BOARD.cards["chest"]), 16)

    def test_moving_card_counts(self):
        """10 of 16 Chance cards and 2 of 16 Community Chest cards move."""
        moving = {deck: sum(e != "NONE" for e in BOARD.cards[deck])
                  for deck in BOARD.cards}
        self.assertEqual(moving, {"chance": 10, "chest": 2})

    def test_dice_probabilities(self):
        self.assertAlmostEqual(sum(DICE.values()), 1.0)
        self.assertAlmostEqual(DICE[7], 6 / 36)
        self.assertAlmostEqual(DICE[2], 1 / 36)
        self.assertAlmostEqual(DICE[12], 1 / 36)


class TestRules(unittest.TestCase):
    def test_nearest_wraps_past_go(self):
        self.assertEqual(BOARD.nearest("railroad", 7), 15)
        self.assertEqual(BOARD.nearest("railroad", 36), 5)   # wraps past Go
        self.assertEqual(BOARD.nearest("utility", 22), 28)

    def test_go_to_jail_resolves_to_jail(self):
        self.assertEqual(BOARD.resolve(GO_TO_JAIL, 1), {JAIL: 1.0})
        self.assertEqual(BOARD.resolve(GO_TO_JAIL, 0), {GO_TO_JAIL: 1.0})

    def test_recursive_resolve_chained_cards(self):
        """Chance 36 + 'Go Back 3' lands on Community Chest 33, whose card
        is then applied: P(end on 33) = 1/16 * 14/16."""
        outcome = BOARD.resolve(36, 2)
        self.assertAlmostEqual(sum(outcome.values()), 1.0)
        self.assertAlmostEqual(outcome[33], (1 / 16) * (14 / 16))
        # Chance 36 stays with probability 6/16
        self.assertAlmostEqual(outcome[36], 6 / 16)


class TestGraph(unittest.TestCase):
    def test_edge_weights_sum_to_one(self):
        for graph in (DICE_ONLY, V1, V2):
            for i in range(NUM_SQUARES):
                self.assertAlmostEqual(sum(graph.adj[i].values()), 1.0,
                                       places=9)

    def test_edges_from_graph_diagram(self):
        """Edge weights shown in our hand-drawn graph (initial submission)."""
        self.assertAlmostEqual(V1.adj[0][7], 6 / 36)     # Go -> Chance
        self.assertAlmostEqual(V1.adj[0][10], 3 / 36)    # Go -> Jail
        self.assertAlmostEqual(V1.adj[7][10], 2 / 36)    # Chance -> Jail
        self.assertAlmostEqual(V1.adj[39][7], 5 / 36)    # Boardwalk -> Chance
        self.assertAlmostEqual(V1.adj[28][39], 2 / 36)   # Utility -> Boardwalk
        self.assertAlmostEqual(V1.adj[28][10], 1 / 36)   # roll 2 -> 30 -> Jail
        self.assertNotIn(39, V1.adj[0])                  # no shortcut in v1
        self.assertAlmostEqual(V2.adj[0][39], 1 / 96)    # v2 shortcut

    def test_dice_only_is_uniform(self):
        prob, _ = DICE_ONLY.long_run_probabilities()
        for i in range(NUM_SQUARES):
            self.assertAlmostEqual(prob[i], 1 / 40, places=8)

    def test_go_to_jail_has_probability_zero(self):
        for graph in (V1, V2):
            for i in range(NUM_SQUARES):
                self.assertNotIn(GO_TO_JAIL, graph.adj[i])
            prob, _ = graph.long_run_probabilities()
            self.assertEqual(prob[GO_TO_JAIL], 0.0)

    def test_jail_is_top_square(self):
        for graph in (V1, V2):
            prob, _ = graph.long_run_probabilities()
            top_square, _ = BoardGraph.top_squares(prob, 1)[0]
            self.assertEqual(top_square, JAIL)

    def test_bfs_boardwalk(self):
        dist1, parent1 = V1.fewest_turns(0)
        dist2, parent2 = V2.fewest_turns(0)
        self.assertEqual(dist1[39], 4)
        self.assertEqual(dist2[39], 1)
        self.assertEqual(BoardGraph.route(parent2, 39), [0, 39])
        route1 = BoardGraph.route(parent1, 39)
        self.assertEqual((route1[0], route1[-1], len(route1)), (0, 39, 5))

    def test_dfs_one_turn(self):
        """Reaching square 7 within 1 turn = rolling a 7 = 6/36 in v1."""
        self.assertAlmostEqual(V1.chance_within(7, 1, 0), 6 / 36)
        self.assertAlmostEqual(V1.chance_within(39, 1, 0), 0.0)
        self.assertAlmostEqual(V2.chance_within(39, 1, 0), 1 / 96)

    def test_dfs_two_turns_by_hand(self):
        """Check n = 2 against a direct calculation:
        P(hit in turn 1) + sum over other first moves of P(hit in turn 2)."""
        target = 10
        expected = V1.adj[0].get(target, 0.0)
        for v, p in V1.adj[0].items():
            if v != target:
                expected += p * V1.adj[v].get(target, 0.0)
        self.assertAlmostEqual(V1.chance_within(target, 2, 0), expected)


class TestCardDeck(unittest.TestCase):
    def test_deck_cycles_like_a_queue(self):
        deck = CardDeck(list(range(16)), seed=1)
        first_pass = [deck.draw() for _ in range(16)]
        second_pass = [deck.draw() for _ in range(16)]
        self.assertEqual(first_pass, second_pass)
        self.assertEqual(sorted(first_pass), list(range(16)))


class TestSimulation(unittest.TestCase):
    def test_simulation_matches_graph(self):
        """Every square within 0.2 percentage points (300,000 turns)."""
        for level, graph in ((1, V1), (2, V2)):
            prob, _ = graph.long_run_probabilities()
            freq = Simulator(BOARD, level).run(300_000, seed=7).frequencies()
            for i in range(NUM_SQUARES):
                self.assertLess(abs(freq[i] - prob[i]), 0.002,
                                msg=f"level {level}, square {i}")

    def test_simulator_never_ends_on_go_to_jail(self):
        sim = Simulator(BOARD, 2).run(50_000, seed=3)
        self.assertEqual(sim.counts[GO_TO_JAIL], 0)


if __name__ == "__main__":
    unittest.main()
