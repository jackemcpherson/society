"""Seeded random number generation utilities.

This module provides a seeded RNG for reproducible game execution.
"""

import random
from typing import Any, TypeVar

T = TypeVar("T")


class SeededRandom:
    """Wrapper around Python's random module with explicit seeding.

    Provides reproducible randomness when a seed is specified.

    Attributes:
        seed: The random seed used, if any.
        rng: The random.Random instance.
    """

    def __init__(self, seed: int | None = None) -> None:
        """Initialize the seeded random number generator.

        Args:
            seed: Optional seed for reproducibility. If None, uses system randomness.
        """
        self.seed = seed
        self.rng = random.Random(seed)

    def randint(self, a: int, b: int) -> int:
        """Return a random integer N such that a <= N <= b.

        Args:
            a: Lower bound (inclusive).
            b: Upper bound (inclusive).

        Returns:
            Random integer in range [a, b].
        """
        return self.rng.randint(a, b)

    def choice(self, seq: list[T]) -> T:
        """Choose a random element from a non-empty sequence.

        Args:
            seq: A non-empty sequence.

        Returns:
            A random element from the sequence.

        Raises:
            IndexError: If the sequence is empty.
        """
        return self.rng.choice(seq)

    def shuffle(self, seq: list[Any]) -> None:
        """Shuffle the sequence in place.

        Args:
            seq: The sequence to shuffle.
        """
        self.rng.shuffle(seq)

    def random(self) -> float:
        """Return a random float in [0.0, 1.0).

        Returns:
            Random float in range [0.0, 1.0).
        """
        return self.rng.random()

    def sample(self, population: list[T], k: int) -> list[T]:
        """Return a k length list of unique elements from population.

        Args:
            population: The population to sample from.
            k: Number of elements to sample.

        Returns:
            List of k unique random elements.

        Raises:
            ValueError: If k > len(population).
        """
        return self.rng.sample(population, k)
