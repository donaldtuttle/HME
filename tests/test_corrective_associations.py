"""Exercise the opt-in FFT field through its public association interface."""
import numpy as np
import pytest

from hme_associations import CorrectiveAssociations
from hme_consolidation import ConsolidatingMemory


def delta_update(weights, key, value):
    """Independent dense Widrow–Hoff oracle in output-by-input orientation."""
    key = key / np.linalg.norm(key)
    for _ in range(3):
        error = value - weights @ key
        weights += 0.35 * np.outer(error, key)


def test_revisions_match_dense_delta_including_effects_on_other_keys():
    rng = np.random.default_rng(14019)
    width = 64
    memory = CorrectiveAssociations(width=width)
    weights = np.zeros((width, width))
    keys = rng.normal(size=(5, width))
    keys[1] = keys[0] + 0.4 * keys[1]
    probe_rows = np.vstack([keys, keys + 0.1 * rng.normal(size=keys.shape)])
    normalized_probes = probe_rows / np.linalg.norm(probe_rows, axis=1, keepdims=True)
    np.testing.assert_array_equal(memory.predict(keys[0]), np.zeros(width))
    for writes, index in enumerate([0, 1, 2, 3, 0, 4, 1, 0], 1):
        value = rng.choice([-1., 1.], size=width)
        memory.write(keys[index], value)
        delta_update(weights, keys[index], value)
        assert memory.write_count == 3 * writes
        actual = np.stack([memory.predict(probe) for probe in probe_rows])
        np.testing.assert_allclose(actual, normalized_probes @ weights.T, atol=1e-11, rtol=1e-12)


def test_zero_payload_and_revision_toward_zero():
    memory = CorrectiveAssociations(width=1)
    memory.write([7.], [0.])
    np.testing.assert_array_equal(memory.predict([2.]), [0.])
    memory.write([7.], [2.])
    expected = 2 * (1 - .65 ** 3)
    np.testing.assert_allclose(memory.predict([-4.]), [-expected])
    memory.write([7.], [0.])
    np.testing.assert_allclose(memory.predict([1.]), [expected * .65 ** 3])
    assert memory.write_count == 9


@pytest.mark.parametrize("key,value", [
    ([0., 0.], [1., 1.]),
    ([np.inf, 1.], [1., 1.]),
    ([1., 1.], [np.nan, 1.]),
    ([1. + 1.j, 0.], [1., 0.]),
    ([1., 0.], [1.j, 0.]),
    ([1., 0., 0.], [1., 0.]),
    ([1., 0.], [[1., 0.]]),
])
def test_invalid_write_preserves_existing_state(key, value):
    memory = CorrectiveAssociations(width=2)
    memory.write([1., 0.], [0.5, -1.])
    before = memory.predict([1., 0.])
    with pytest.raises((TypeError, ValueError)):
        memory.write(key, value)
    assert memory.write_count == 3
    np.testing.assert_array_equal(memory.predict([1., 0.]), before)


def test_three_physical_writes_commit_together(tmp_path, monkeypatch):
    memory = CorrectiveAssociations(width=4)
    memory.write([1., 0., 0., 0.], [1., -1., 0., 1.])
    original = tmp_path / "original.hme"
    memory.save(original)
    physical_write = ConsolidatingMemory.write
    calls = []

    def fail_on_second(field, data, *, gain):
        physical_write(field, data, gain=gain)
        calls.append(gain)
        if len(calls) == 2:
            raise FloatingPointError("injected after second physical write")

    with monkeypatch.context() as m:
        m.setattr(ConsolidatingMemory, "write", fail_on_second)
        with pytest.raises(FloatingPointError, match="second physical write"):
            memory.write([1., 1., 1., 1.], [2., 3., 4., 5.])
    assert len(calls) == 2
    after = tmp_path / "after.hme"
    memory.save(after)
    assert after.read_bytes() == original.read_bytes()
    memory.write([1., 1., 1., 1.], [2., 3., 4., 5.])
    assert memory.write_count == 6


def test_load_compatible_field_and_continue_across_checkpoint(tmp_path):
    # Seed a physical field using the original additive API, with no adapter calls.
    base = ConsolidatingMemory(dimension=8, memory_size=12, use_hann_window=False, decay=0.)
    base.consolidate()
    key = np.array([1., 2., -1., .5])
    key /= np.linalg.norm(key)
    value = np.array([1., -1., 1., -1.])
    joined = np.concatenate((key, value))
    base.write(joined, gain=float(joined @ joined))
    assert base.write_count == 1
    seed = tmp_path / "seed.hme"
    base.save(seed)
    memory = CorrectiveAssociations.load(seed)
    weights = np.outer(value, key)
    np.testing.assert_allclose(memory.predict(key), value, atol=1e-12)
    assert memory.write_count == 1
    memory.write(key, -value)
    delta_update(weights, key, -value)
    saved = tmp_path / "revised.hme"
    memory.save(saved)
    assert ConsolidatingMemory.load(saved).write_count == 4
    restored = CorrectiveAssociations.load(saved)
    new_key = np.array([0., 1., 1., -1.])
    new_value = np.array([1., 2., 3., 4.])
    for m in (memory, restored):
        m.write(new_key, new_value)
        assert m.write_count == 7
    delta_update(weights, new_key, new_value)
    for probe in (new_key, key):
        np.testing.assert_array_equal(restored.predict(probe), memory.predict(probe))
        np.testing.assert_allclose(restored.predict(probe), weights @ (probe / np.linalg.norm(probe)),
                                   atol=1e-12, rtol=1e-12)


@pytest.mark.parametrize("dimension,hann,decay", [(5, False, 0.), (4, True, 0.), (4, False, .1)])
def test_incompatible_checkpoint_rejected(tmp_path, dimension, hann, decay):
    field = ConsolidatingMemory(dimension=dimension, memory_size=8,
                                use_hann_window=hann, decay=decay)
    field.consolidate()
    path = tmp_path / "incompatible.hme"
    field.save(path)
    with pytest.raises(ValueError):
        CorrectiveAssociations.load(path)
