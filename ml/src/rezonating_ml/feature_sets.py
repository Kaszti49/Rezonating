"""The shared feature sets a ``pack.json`` can name in ``features``, by name (D-021, D-028).

Each set is one function ``f(window, fs_hz) -> (n_features,) float32`` with its feature names and the largest
window it takes. The pipeline, the Lab's Bench and the training code look a set up here, so a pack switching from
``footstep_v1`` to ``footstep_v2`` needs no change anywhere else.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from . import features as _v1
from . import features_v2 as _v2

__all__ = ["FEATURE_SETS", "FeatureSet", "get_feature_set"]


@dataclass(frozen=True)
class FeatureSet:
    name: str
    fn: Callable[[np.ndarray, float], np.ndarray]
    names: tuple[str, ...]
    max_window: int  # longest window in samples (the DFT length)
    decision: str

    @property
    def n_features(self) -> int:
        return len(self.names)


FEATURE_SETS: dict[str, FeatureSet] = {
    "footstep_v1": FeatureSet("footstep_v1", _v1.footstep_v1, _v1.FEATURE_NAMES, _v1.N_FFT, "D-021"),
    "footstep_v2": FeatureSet("footstep_v2", _v2.footstep_v2, _v2.FEATURE_NAMES, _v2.N_FFT, "D-028"),
}


def get_feature_set(name: object) -> FeatureSet | None:
    """The set called ``name``, or None for an unknown name (or no name)."""
    return FEATURE_SETS.get(name) if isinstance(name, str) else None
