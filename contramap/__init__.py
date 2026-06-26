"""contradiction-mapper — a codegraph harness that uses LLMs to review every
function and file for contradictions (stated intent vs. implementation, and
conflicts across the codebase), with chunking and skeptical second-model
verification.

    from contramap import audit
    arts, findings, report = audit("path/to/code", provider="kimi")
"""

from .artifacts import Artifact, extract
from .findings import Finding, report, to_jsonl, rank
from .pipeline import audit
from . import engine

__all__ = ["Artifact", "extract", "Finding", "report", "to_jsonl", "rank",
           "audit", "engine"]
__version__ = "0.1.0"
