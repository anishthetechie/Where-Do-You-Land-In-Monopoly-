"""
cards.py - A Chance or Community Chest deck stored as a queue.

"""

import random
from collections import deque


class CardDeck:
    """A deck of cards. Like the real game, a card is drawn from the top
    (front of the queue) and returned to the bottom (back of the queue)."""

    def __init__(self, effects, seed=None):
        self.cards = deque(effects)
        self.shuffle(seed)

    def shuffle(self, seed=None):
        """Shuffle the deck once, before the game starts."""
        items = list(self.cards)
        random.Random(seed).shuffle(items)
        self.cards = deque(items)

    def draw(self):
        """Take the top card and put it on the bottom. O(1)."""
        card = self.cards.popleft()
        self.cards.append(card)
        return card

    def __len__(self):
        return len(self.cards)
