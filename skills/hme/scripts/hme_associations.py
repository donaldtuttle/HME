"""Opt-in numeric key/value associations on HME's consolidated FFT field."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike, NDArray

from hme_consolidation import ConsolidatingMemory


class CorrectiveAssociations:
    """Store real key/value pairs with exactly three delta updates per write.

    Keys are directions; the key and value each occupy half the aligned patch
    dimension. Predictions are continuous scores. Like ConsolidatingMemory,
    an instance is for single-threaded use.
    """

    def __init__(self, width: int = 64) -> None:
        if isinstance(width, bool) or not isinstance(width, (int, np.integer)):
            raise TypeError("width must be a positive integer")
        if width < 1:
            raise ValueError("width must be positive")
        dimension = 2 * int(width)
        self._memory = ConsolidatingMemory(
            memory_size=max(4, dimension), dimension=dimension, use_hann_window=False, decay=0.0,
        )
        self._memory.consolidate()

    @property
    def write_count(self) -> int:
        """Number of physical field writes, including writes restored from disk."""
        return self._memory.write_count

    def _vector(self, data: ArrayLike, name: str) -> NDArray[np.float64]:
        array = np.asarray(data)
        width = self._memory.dimension // 2
        if array.shape != (width,) or array.dtype.kind not in "fiu":
            raise ValueError(f"{name} must be a real numeric vector of length {width}")
        vector = np.asarray(array, dtype=np.float64)
        if not np.isfinite(vector).all():
            raise ValueError(f"{name} must be finite")
        return vector

    def _key(self, data: ArrayLike) -> NDArray[np.float64]:
        key = self._vector(data, "key")
        scale = np.abs(key).max()
        if scale == 0:
            raise ValueError("key must be nonzero")
        scaled = key / scale
        return scaled / np.linalg.norm(scaled)

    @staticmethod
    def _read(memory: ConsolidatingMemory, key: NDArray[np.float64]) -> NDArray[np.float64]:
        if memory.weight_mass == 0:
            return np.zeros_like(key)
        # The public moment is mass-normalized. The lower-left block contains
        # value × key products for our real [key, value] layout.
        cross = memory.moment()[key.size:, :key.size].real
        return (cross @ key) * memory.weight_mass

    def predict(self, key: ArrayLike) -> NDArray[np.float64]:
        """Read value scores for a key without updating the field."""
        return self._read(self._memory, self._key(key))

    def write(self, key: ArrayLike, value: ArrayLike) -> None:
        """Correct this key's prediction three times at a gain of 0.35."""
        key = self._key(key)
        target = self._vector(value, "value")
        # The three physical writes form one public operation. A rejected
        # later write must leave the caller's previous checkpoint intact.
        staged = deepcopy(self._memory)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            for _ in range(3):
                residual = target - self._read(staged, key)
                pair = np.concatenate((key, residual))
                # HME normalizes its input. Undo the squared normalization so
                # the cross block receives 0.35 * outer(residual, key).
                staged.write(pair, gain=0.35 * float(pair @ pair))
        self._memory = staged

    def save(self, path: str | Path) -> Path:
        """Save using the existing consolidated field checkpoint format."""
        return self._memory.save(path)

    @classmethod
    def load(cls, path: str | Path) -> CorrectiveAssociations:
        """Open a native checkpoint as a real, equal-width key/value field.

        The format records geometry and preprocessing. The caller identifies
        the stored layout as [key, value]; generic fields have no layout tag.
        """
        memory = ConsolidatingMemory.load(path)
        config = memory._config()
        if memory.dimension % 2 or config.use_hann_window or config.field_decay != 0:
            raise ValueError("expected an even-dimensional field with no Hann window or decay")
        instance = cls.__new__(cls)
        instance._memory = memory
        return instance
