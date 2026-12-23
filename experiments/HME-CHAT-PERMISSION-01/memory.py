"""Two stores behind the same text-address and finite-vocabulary interface."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
WHEEL = ROOT / "vendor" / "holographic_memory_engine-3.1.0-py3-none-any.whl"
WHEEL_SHA = "33ebe8d9b0db576703b6a1f013f72b081e8b59f22d58df7e62093824d398fa1e"
if hashlib.sha256(WHEEL.read_bytes()).hexdigest() != WHEEL_SHA:
    raise RuntimeError("The bundled HME wheel has changed. Extract a fresh copy of the kit.")
sys.path.insert(0, str(WHEEL))
from hme_consolidation import ConsolidatingMemory  # noqa: E402

WIDTH = 64
ARMS = ("hme", "records")


def normalized(text):
    return " ".join(text.casefold().split())


def identify_project(text, names):
    matches = [name for name in names
               if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I)]
    if len(matches) != 1:
        raise ValueError("Each recall cue must identify exactly one project in the public roster.")
    return matches[0]


def unit(vector):
    norm = float(np.linalg.norm(vector))
    if not np.isfinite(norm) or norm <= 1e-12:
        raise ValueError("Empty or nonfinite address.")
    return vector / norm


def lexical_vector(text):
    """Fixed signed feature hashing of words and within-word character trigrams."""
    features = []
    for word in re.findall(r"[a-z0-9]+", normalized(text)):
        features.append("word:" + word)
        padded = "^" + word + "$"
        features.extend("tri:" + padded[i:i + 3] for i in range(len(padded) - 2))
    vector = np.zeros(WIDTH)
    for feature in features:
        bucket, sign = hashlib.sha256(feature.encode()).digest()[:2]
        vector[bucket % WIDTH] += 1 if sign % 2 else -1
    return unit(vector)


def code(value):
    packed = hashlib.sha256(("hme-chat-value-v1/" + normalized(value)).encode()).digest()[:8]
    return 2.0 * np.unpackbits(np.frombuffer(packed, dtype=np.uint8)) - 1.0


def bits(scores):
    return np.packbits(scores >= 0).tobytes()


class RecordStore:
    def __init__(self, keys, initial):
        self.keys = keys
        self.values = {row["project"]: row["value"] for row in initial}
        self.writes = len(initial)

    def write(self, project, value):
        self.values[project] = value
        self.writes += 1

    def read(self, cue):
        scores = {name: float(key @ cue) for name, key in self.keys.items()}
        # Both stores receive the same keys, project roster and query vector.
        # Sort project names so an exact tie has one defined answer.
        source = max(sorted(scores), key=scores.get)
        return self.values[source], {"record_selected": source, "cosine": scores[source]}


class HMEStore:
    """Study 07's protected update on HME's consolidated FFT field."""
    def __init__(self, keys, initial, vocabulary, editable_pair):
        self.keys = keys
        first, second = editable_pair
        self.sibling = {first: second, second: first}
        self.decoder = {bits(code(value)): value for value in vocabulary}
        if first == second or len(self.decoder) != len(vocabulary):
            raise ValueError("The editable projects and catalog codes must be distinct.")
        self.field = ConsolidatingMemory(memory_size=128, dimension=128,
                                        use_hann_window=False, decay=0.0)
        self.field.consolidate()
        ordered = np.stack([keys[row["project"]] for row in initial])
        words = np.stack([code(row["value"]) for row in initial])
        # Initialize the known associations exactly, as in the protected-neighbor study.
        for key, fitted in zip(ordered, np.linalg.solve(ordered @ ordered.T, words)):
            self._insert(key, fitted, 1.0)
        if not np.allclose(ordered @ self._block().T, words, atol=1e-9, rtol=0):
            raise ArithmeticError("HME initialization did not reproduce the accepted facts.")

    @property
    def writes(self):
        return self.field.write_count

    def _block(self):
        return self.field.moment()[WIDTH:, :WIDTH].real * self.field.weight_mass

    def _insert(self, direction, residual, gain):
        pair = np.concatenate((direction, residual))
        self.field.write(pair, gain=gain * float(pair @ pair))

    def write(self, project, value):
        key = self.keys[project]
        neighbor = self.keys[self.sibling[project]]
        cosine = float(key @ neighbor)
        if 1 - cosine**2 < 1e-10:
            raise ValueError("Two public project addresses are indistinguishable.")
        direction = (key - cosine * neighbor) / (1 - cosine**2)
        previous = self._block() @ neighbor
        for _ in range(3):
            residual = code(value) - self._block() @ key
            self._insert(direction, residual, 0.35)
        if not np.allclose(self._block() @ neighbor, previous, atol=1e-9, rtol=0):
            raise ArithmeticError("The protected clean-key response changed.")

    def read(self, cue):
        if self.field.weight_mass == 0:
            return None, {"sign_word": None}
        scores = self._block() @ cue
        word = bits(scores)
        # No list of current project values, nearest-code repair or record-store fallback.
        return self.decoder.get(word), {"sign_word": word.hex()}


def build_stores(case):
    records = case["initial"] + case["references"]
    keys = {r["project"]: lexical_vector(r["project"] + " " + case["slot"]) for r in records}
    active = [r["project"] for r in case["initial"]]
    return {"hme": HMEStore(keys, records, case["vocabulary"], active),
            "records": RecordStore(keys, records)}


def probe(store, questions):
    packet, audit = [], {}
    for question in questions:
        # The store gets only the question vector. Its address is never replaced
        # with the named project's clean key. Label the result only after reading.
        cue = lexical_vector(question)
        value, details = store.read(cue)
        name = identify_project(question, store.keys)
        clean_value, _ = store.read(store.keys[name])
        packet.append({"project": name, "value": value})
        audit[name] = {"returned": value, "clean_value": clean_value,
                       "cue_cosines": {n: float(k @ cue) for n, k in store.keys.items()},
                       **details}
    return packet, audit
