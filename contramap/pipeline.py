"""The audit pipeline:

    extract artifacts → internal review (every artifact vs itself)
                      → cross-check (candidate pairs that may disagree)
                      → second-model verify → rank.

The deterministic extraction is free; the LLM passes are bounded (a per-artifact
limit and a candidate-pair cap) and parallelized. Returns the artifacts, the
ranked findings, and a small run report.
"""

from __future__ import annotations

import os

from . import artifacts, engine, review, crosscheck, verify
from .findings import rank


def audit(target: str, *, provider: str = "kimi", use_llm: bool = True,
          do_verify: bool = True, limit: int = 200, cross_k: int = 18,
          threads: int = 4) -> tuple[list, list, dict]:
    arts = artifacts.extract(target)
    rep = {"target": target, "artifacts": len(arts),
           "files": len({a.path for a in arts})}
    if not use_llm or not engine.available(provider):
        rep["llm"] = {"available": False}
        return arts, [], rep

    internal = review.review_all(arts, provider=provider, limit=limit, threads=threads)
    cross = crosscheck.crosscheck(arts, provider=provider, k=cross_k, threads=threads)
    findings = internal + cross
    verified = 0
    if do_verify and findings:
        verify.verify(findings, arts, provider=provider, threads=threads)
        verified = sum(1 for f in findings if f.verified is True)
    rep["llm"] = {"available": True, "internal": len(internal),
                  "cross": len(cross), "verified": verified,
                  "judge": "glm" if provider == "kimi" else "kimi"}
    return arts, rank(findings), rep
