"""The contradiction finding model + ranking + reporting."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict

SEV = {"high": 1.0, "medium": 0.6, "low": 0.3, "": 0.3}


@dataclass
class Finding:
    kind: str                       # internal | cross
    title: str
    severity: str = "medium"
    confidence: float = 0.5
    rationale: str = ""
    suggestion: str = ""
    locations: list = field(default_factory=list)   # ["file:line", ...]
    artifacts: list = field(default_factory=list)    # artifact ids
    verified: object = None         # None | True | False
    verify_note: str = ""
    id: str = ""

    def __post_init__(self):
        if not self.id:
            raw = f"{self.kind}|{self.title}|{'|'.join(self.locations)}"
            self.id = hashlib.sha1(raw.encode()).hexdigest()[:12]

    @property
    def score(self) -> float:
        base = SEV.get(self.severity, 0.3) * float(self.confidence or 0.0)
        if self.verified is True:
            base *= 1.25
        elif self.verified is False:
            base *= 0.2
        return round(min(1.0, base), 4)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["score"] = self.score
        return d


def rank(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: -f.score)


def to_jsonl(findings: list[Finding], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for fi in rank(findings):
            f.write(json.dumps(fi.to_dict(), ensure_ascii=False) + "\n")


def report(findings: list[Finding], *, title: str = "Contradiction audit",
           top: int = 60) -> str:
    fs = rank(findings)
    by_sev: dict[str, int] = {}
    for fi in fs:
        by_sev[fi.severity] = by_sev.get(fi.severity, 0) + 1
    ver = sum(1 for f in fs if f.verified is True)
    out = [f"# {title}", ""]
    out.append(f"- **{len(fs)} contradictions** "
               f"({'  ·  '.join(f'{k}: {v}' for k, v in sorted(by_sev.items()))})")
    if any(f.verified is not None for f in fs):
        out.append(f"- second-model **verified: {ver}** "
                   f"(unverified/rejected dropped in score)")
    out.append("")
    for fi in fs[:top]:
        tag = {"high": "🔴", "medium": "🟠", "low": "🟡"}.get(fi.severity, "·")
        vmark = " ✓verified" if fi.verified is True else (
            " ✗unconfirmed" if fi.verified is False else "")
        out.append(f"## {tag} [{fi.kind}] {fi.title}  "
                   f"_(score {fi.score}, conf {fi.confidence}{vmark})_")
        out.append(f"`{'`, `'.join(fi.locations)}`")
        if fi.rationale:
            out.append(f"\n{fi.rationale}")
        if fi.suggestion:
            out.append(f"\n→ **Fix:** {fi.suggestion}")
        out.append("")
    return "\n".join(out)
