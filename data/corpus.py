"""Reproduce the help search experiment with Python 3.12+ and saved vectors."""
import csv
import hashlib
import json
import math
import re
import struct
import unicodedata
from pathlib import Path

HOME = Path(__file__).resolve().parent
LANGUAGES = ("en", "fa", "ar")
IDS = tuple(f"{k}{s}" for k in range(1,9) for s in "AB")


def inputs():
    meta = json.loads((HOME / "Inputs.json").read_text(encoding="utf8"))
    for k, v in meta["fixed"].items():
        if hashlib.sha256((HOME / k).read_bytes()).hexdigest() != v:
            raise ValueError("Changed test input: " + k)
    return meta


def read_texts():
    inputs()
    def read(name):
        with (HOME / name).open(encoding="utf8", newline="") as f:
            return list(csv.DictReader(f, delimiter="\t"))
    t, q = read("Topics.tsv"), read("Questions.tsv")
    assert len(t) == 16 and len(q) == 64
    return {l: {(r["id"], int(r.get("version", "-1"))): r[l] for r in t + q}
            for l in LANGUAGES}


def string_keys(texts):
    return sorted({s for book in texts.values() for s in book.values()})


def load_vectors(texts, folder=HOME):
    order = string_keys(texts)
    meta = json.loads((folder / "Runtime.json").read_text(encoding="utf8"))
    blob = (folder / "vectors.bin").read_bytes()
    assert hashlib.sha256(blob).hexdigest() == meta["vectors_sha256"]
    assert hashlib.sha256("\n".join(order).encode()).hexdigest() == meta["order_sha256"]
    vectors = dict(zip(order, struct.iter_unpack("<384d", blob), strict=True))
    assert all(abs(math.hypot(*v)-1) < 1e-10 for v in vectors.values())
    return vectors


def grams(s):
    t = unicodedata.normalize("NFC", s).casefold()
    seq = "  " + " ".join(re.findall(r"[^\W_]+", t)) + "  "
    return {seq[k:k+3] for k in range(len(seq)-2)}


def matrix(book, vec, method):
    keys = sorted(book)
    assert len(keys) == 80 and len(set(book.values())) == 80
    if method == "model":
        def measure(a, b):
            return round(math.fsum(x*y for x, y in zip(vec[a], vec[b])), 8)
    else:
        assert method == "text"
        tokens = {s: grams(s) for s in book.values()}
        def measure(a, b):
            x, y = tokens[a], tokens[b]
            return round(len(x & y)/len(x | y), 8)
    lookup = {}
    for j, a in enumerate(keys):
        for b in keys[j:]:
            lookup[a,b] = lookup[b,a] = measure(book[a], book[b])
    return lookup
