"""Offline tests: artifact extraction, chunking, candidate pairs, findings."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contramap import artifacts, chunk, crosscheck  # noqa: E402
from contramap.findings import Finding, rank  # noqa: E402

SAMPLE = '''
"""Module doc."""

def foo(a, b):
    """Adds two numbers."""
    return a + b

class C:
    def foo(self, x):
        """Different foo."""
        return x * 2

def big():
    """big."""
''' + "\n".join(f"    x{i} = {i}" for i in range(400)) + "\n    return 0\n"


def _write(text):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "m.py")
    open(p, "w").write(text)
    return p


def test_extract_captures_intent_and_body():
    arts = artifacts.extract_file(_write(SAMPLE))
    kinds = {a.kind for a in arts}
    assert {"module", "function", "method", "class"} <= kinds
    foo = next(a for a in arts if a.qualname == "foo")
    assert foo.docstring == "Adds two numbers."
    assert "return a + b" in foo.body
    assert foo.signature.startswith("foo(")


def test_module_artifact_has_outline():
    arts = artifacts.extract_file(_write(SAMPLE))
    mod = next(a for a in arts if a.kind == "module")
    assert "foo" in mod.body and "C" in mod.body


def test_chunking_windows_oversized_body():
    arts = artifacts.extract_file(_write(SAMPLE))
    big = next(a for a in arts if a.qualname == "big")
    parts = chunk.chunks_for(big, max_chars=800)
    assert len(parts) > 1                       # split
    assert all("part" in p for p in parts)      # labeled


def test_candidate_pairs_flag_same_name():
    arts = artifacts.extract_file(_write(SAMPLE))
    cands = crosscheck.candidates(arts, k=10)
    # foo (function) and C.foo (method) share the name → must be a candidate
    reasons = {reason for _, _, reason, _ in cands}
    names = {(a.qualname, b.qualname) for a, b, _, _ in cands}
    assert "same_name" in reasons
    assert ("foo", "C.foo") in names or ("C.foo", "foo") in names


def test_finding_score_and_verify_effect():
    f = Finding("internal", "doc says even, code tests odd", "high", 0.9,
                locations=["m.py:3"])
    s0 = f.score
    f.verified = True
    assert f.score > s0                          # verification boosts
    f.verified = False
    assert f.score < s0                          # rejection knocks down


def test_rank_orders_by_score():
    fs = [Finding("internal", "low", "low", 0.3),
          Finding("internal", "high", "high", 0.9)]
    assert rank(fs)[0].title == "high"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print("ok", fn.__name__)
    print(f"\n{len(fns)} passed")
