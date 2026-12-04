"""
board.py - The Monopoly board and its movement rules.

AI authorship: Claude Code assisted us in writing the load() function

Rule levels used throughout the project:
    0 = dice only (no special rules; used as a sanity check)
    1 = v1: dice + the Go To Jail square
    2 = v2: v1 + Chance and Community Chest cards
"""

import csv
import os

NUM_SQUARES = 40
JAIL = 10
GO_TO_JAIL = 30

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class Board:
    """The 40 squares of the board plus the Chance and Community Chest cards."""

    def __init__(self, data_dir=DATA_DIR):
        self.squares = []                     # list of 40 dicts
        self.cards = {"chance": [], "chest": []}  # deck name -> list of effects
        self.card_text = {"chance": [], "chest": []}
        self.load(data_dir)

    # Loading data
    def load(self, data_dir):
        """Read board.csv and cards.csv into lists."""
        with open(os.path.join(data_dir, "board.csv"), newline="",
                  encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.squares.append({"index": int(row["index"]),
                                     "name": row["name"],
                                     "type": row["type"],
                                     "group": row["group"]})
        if len(self.squares) != NUM_SQUARES:
            raise ValueError("board.csv must contain exactly 40 squares")

        with open(os.path.join(data_dir, "cards.csv"), newline="",
                  encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.cards[row["deck"]].append(row["effect"])
                self.card_text[row["deck"]].append(row["text"])

    # Small helpers
    def name(self, square):
        """Return the name of a square, e.g. 39 -> 'Boardwalk'."""
        return self.squares[square]["name"]

    def kind(self, square):
        """Return the type of a square, e.g. 'chance', 'property'."""
        return self.squares[square]["type"]

    def nearest(self, kind, pos):
        """Return the next square of the given type strictly ahead of pos,
        wrapping around past Go if necessary."""
        for step in range(1, NUM_SQUARES + 1):
            square = (pos + step) % NUM_SQUARES
            if self.kind(square) == kind:
                return square
        raise ValueError(f"no square of type {kind!r} on the board")

    def apply_effect(self, effect, pos):
        """Return the square a card effect moves the player to."""
        if effect == "NONE":
            return pos
        if effect == "JAIL":
            return JAIL
        action, _, arg = effect.partition(":")
        if action == "ADVANCE":
            return int(arg)
        if action == "BACK":
            return (pos - int(arg)) % NUM_SQUARES
        if action == "NEAREST":
            return self.nearest(arg, pos)
        raise ValueError(f"unknown card effect {effect!r}")


    # Rules (shared by the graph and, step by step, by the simulator)
    def resolve(self, square, level=2):
        """Return {final square: probability} for a player who has just
        landed on `square`.

        This method is recursive: if a card moves the player onto another
        special square (e.g. Chance 36 -> 'Go Back 3' -> Community Chest 33),
        resolve() calls itself on the new square.
        """
        if level >= 1 and square == GO_TO_JAIL:
            return {JAIL: 1.0}

        kind = self.kind(square)
        if level >= 2 and kind in ("chance", "chest"):
            deck = self.cards[kind]
            share = 1.0 / len(deck)           # each card is equally likely
            result = {}
            for effect in deck:
                new_square = self.apply_effect(effect, square)
                if new_square == square:      # card does not move the player
                    outcomes = {square: 1.0}
                else:                         # recursive case
                    outcomes = self.resolve(new_square, level)
                for final, prob in outcomes.items():
                    result[final] = result.get(final, 0.0) + share * prob
            return result

        return {square: 1.0}                  # base case: an ordinary square
