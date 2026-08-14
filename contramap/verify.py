"""Second-model verification — precision over recall.

Contradiction detection is false-positive-prone: intended behavior, a misread,
a stylistic quibble all get flagged. So a *different* model (never the one that
raised the finding) re-checks each claim skeptically, defaulting to "not a
contradiction" when uncertain. Verified findings get a score boost; rejected
ones are knocked down (not deleted — you can still inspect them).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import engine
from .findings import Finding, SEV

_SYS = (
    "You are a SKEPTICAL senior reviewer checking a CLAIMED code contradiction. "
    "Most such claims are false positives — intended behavior, a misreading, or "
    "a style preference. Decide whether this is a REAL, specific contradiction "
    "between stated intent and implementation (or between two artifacts). Return "
    "STRICT JSON {\"real\": bool, \"confidence\": 0.0-1.0, \"note\": \"one "
    "sentence\"}. Default real=false when uncertain or vague."
)


def _other(provider: str) -> str:
    return "glm" if provider == "kimi" else "kimi"


def verify(findings: list[Finding], artifacts, *, provider: str = "kimi",
           judge: str | None = None, min_severity: str = "medium",
           threads: int = 4) -> list[Finding]:
    judge = judge or _other(provider)
    by_id = {a.id: a for a in artifacts}
    targets = [f for f in findings
               if SEV.get(f.severity, 0) >= SEV.get(min_severity, 0)]

    def work(f: Finding):
        ctx = "\n\n".join(
            f"{by_id[aid].kind} `{by_id[aid].qualname}` ({by_id[aid].loc}):\n"
            f"doc: {by_id[aid].docstring or '(none)'}\n{by_id[aid].body[:24000]}"
            for aid in f.artifacts if aid in by_id)
        prompt = (f"Claimed {f.kind} contradiction: {f.title}\n"
                  f"Rationale: {f.rationale}\n\nArtifact(s):\n{ctx}\n\n"
                  f"Is this a real contradiction?")
        return f, engine.ask(_SYS, prompt, provider=judge, max_tokens=600)

    with ThreadPoolExecutor(max_workers=max(1, threads)) as ex:
        for f, d in ex.map(work, targets):
            if d is None:
                continue
            f.verified = bool(d.get("real"))
            f.verify_note = str(d.get("note", ""))[:200]
            if "confidence" in d:    # blend the two models' confidence
                f.confidence = round((f.confidence + float(d["confidence"])) / 2, 3)
    return findings
