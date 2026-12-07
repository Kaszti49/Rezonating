"""footstep_v2 (D-028): known answers on synthetic signals, and the shared test vectors."""

from __future__ import annotations

import math

import numpy as np
import pytest

from rezonating_ml import features_v2 as F
from rezonating_ml.vectors import default_vector_dir

FS_HZ = 1000.0
N = 500


def test_names_and_bins_at_1000_hz():
    assert F.N_FEATURES == 41 and F.FEATURE_NAMES[0] == "band_0_5_frac" and F.FEATURE_NAMES[39] == "band_195_200_frac"
    bins = F.band_bins(FS_HZ)
    assert len(bins) == 40 and bins[0] == (0, 6) and bins[1] == (6, 11) and bins[-1] == (200, 205)
    assert all(b[0] == a[1] for a, b in zip(bins, bins[1:], strict=False))  # contiguous, no gaps or overlaps


def test_impulse_has_a_flat_spectrum():
    x = np.zeros(N, dtype=np.float32)
    x[123] = -2.5
    out = F.footstep_v2(x, FS_HZ)
    assert np.allclose(out[:40], 1 / 40, rtol=1e-6)
    assert out[40] == pytest.approx(math.log(40 * 2.5), rel=1e-6)


def test_sine_lands_in_its_band():
    t = np.arange(N) / FS_HZ
    out = F.footstep_v2((0.8 * np.sin(2 * np.pi * 52.5 * t)).astype(np.float32), FS_HZ)
    assert int(np.argmax(out[:40])) == 10  # 50-55 Hz
    assert out[:40].sum() == pytest.approx(1.0, abs=1e-5)


def test_zeros_give_zero_fractions_and_log_eps():
    out = F.footstep_v2(np.zeros(N, dtype=np.float32), FS_HZ)
    assert np.all(out[:40] == 0) and out[40] == pytest.approx(math.log(F.EPS), rel=1e-6)


def test_gain_moves_only_the_log_sum():
    rng = np.random.default_rng(5)
    x = rng.normal(size=N).astype(np.float32)
    a, b = F.footstep_v2(x, FS_HZ), F.footstep_v2(2 * x, FS_HZ)
    assert np.allclose(a[:40], b[:40], rtol=1e-5, atol=1e-7)
    assert b[40] - a[40] == pytest.approx(math.log(2.0), abs=1e-5)


@pytest.mark.parametrize("bad", [np.zeros(1), np.zeros(F.N_FFT + 1), np.zeros((2, 3)), np.array([1.0, np.nan])])
def test_bad_windows_are_refused(bad):
    with pytest.raises(ValueError):
        F.footstep_v2(bad.astype(np.float32), FS_HZ)


def test_shared_vectors_match():
    assert F.check_feature_vectors(default_vector_dir()) == []
