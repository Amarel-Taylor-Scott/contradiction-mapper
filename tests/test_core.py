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


def test_docs_and_analog_hygiene():
    from pathlib import Path
    import re

    root = Path(__file__).resolve().parents[1]
    docs = {
        name: (root / name).read_text(encoding="utf-8")
        for name in ("README.md", "SKILL.md", "llms.txt", "ATTRIBUTION_AND_PRIOR_ART.md")
    }
    for url in (
        "https://github.com/Amarel-Taylor-Scott/org-brain-generator",
        "https://amarel-taylor-scott.github.io/playgrounds/",
        "https://teleionlabs.com/grader",
        "https://teleionlabs.com/pricing",
    ):
        assert url in docs["README.md"]

    assert docs["SKILL.md"].startswith("---\nname: contradiction-mapper\n")
    assert "70%" in docs["SKILL.md"] and "70%" in docs["README.md"]
    assert "[ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md)" in docs["llms.txt"]

    banned_re = re.compile(
        bytes.fromhex(
            "5c6272756c65626f6f5b6b745d5b612d7a5f5d2a7c5c6272756c655b2d5f205d7061636b733f5c62"
            "7c5c62283f3a706f6c6963797c636f6e74726164696374696f6e7c68796769656e657c62696e617279295c732b736869656c645c62"
            "7c5c62617070726f7665645c732b283f3a6974656d733f7c72756c65733f7c7265636f7264733f7c"
            "636f6e74726f6c733f7c706f6c6963283f3a797c696573297c736f75726365733f7c616e73776572"
            "733f7c66656564295c627c5c626163746976655c732b76657269666965645c732b72756c65733f5c62"
        ).decode("utf-8"),
        re.IGNORECASE,
    )
    for name, content in docs.items():
        assert "\u2014" not in content, f"em-dash in {name}"
        assert not banned_re.search(content), f"banned phrase in {name}"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print("ok", fn.__name__)
    print(f"\n{len(fns)} passed")
