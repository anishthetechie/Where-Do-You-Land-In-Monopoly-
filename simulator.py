"""
simulator.py - Plays Monopoly turns with random dice and real card decks.

AI authorship: this file was written by Claude (Anthropic AI) and reviewed
by the team, as required by the CS 313E AI policy.

The simulator gives an independent check of the graph's long-run
probabilities. Unlike the graph, it uses real decks (queues), so a card
that was just drawn cannot come up again for 15 more draws.
"""

import random

from board import NUM_SQUARES, JAIL, GO_TO_JAIL
from cards import CardDeck


class Simulator:
    """Monte Carlo simulation of one player moving around the board."""

    def __init__(self, board, level=2):
        self.board = board
        self.level = level
        self.reset()

    def reset(self, seed=None):
        """Start a new game: player on Go, freshly shuffled decks."""
        self.rng = random.Random(seed)
        self.decks = {"chance": CardDeck(self.board.cards["chance"], seed),
                      "chest": CardDeck(self.board.cards["chest"],
                                        None if seed is None else seed + 1)}
        self.position = 0
        self.turns = 0
        self.counts = {i: 0 for i in range(NUM_SQUARES)}   # square -> count

    def settle(self, square):
        """Apply the rules to the square the player just landed on and
        return where the turn ends. Recursive for chained card moves."""
        if self.level >= 1 and square == GO_TO_JAIL:
            return JAIL
        kind = self.board.kind(square)
        if self.level >= 2 and kind in ("chance", "chest"):
            effect = self.decks[kind].draw()
            new_square = self.board.apply_effect(effect, square)
            if new_square != square:
                return self.settle(new_square)
        return square

    def take_turn(self):
        """Roll two dice, move, apply the rules, and record the result."""
        roll = self.rng.randint(1, 6) + self.rng.randint(1, 6)
        landing = (self.position + roll) % NUM_SQUARES
        self.position = self.settle(landing)
        self.counts[self.position] += 1
        self.turns += 1

    def run(self, n_turns, seed=None):
        """Start a new game and play n_turns turns. The seed makes the
        dice and shuffles reproducible. Returns self so calls can be
        chained."""
        self.reset(seed)
        for _ in range(n_turns):
            self.take_turn()
        return self

    def frequencies(self):
        """Fraction of turns that ended on each square."""
        if self.turns == 0:
            return {i: 0.0 for i in self.counts}
        return {i: c / self.turns for i, c in self.counts.items()}
