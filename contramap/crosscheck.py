"""Cross-artifact contradictions — where two parts of the codebase disagree.

Comparing every pair is O(n²), so we generate *candidates* cheaply first:
same-named functions/methods in different places (prime suspects for divergent
implementations) and lexically-similar artifacts (likely about the same thing).
Only those candidate pairs go to the LLM, which decides whether they truly
contradict — inconsistent logic for the same job, conflicting invariants, a
docstring that contradicts another's behavior, or duplicated code that drifted.
"""

from __future__ import annotations

import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from . import engine
from .findings import Finding

_TOK = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,}")
_STOP = set("the and for that this with return self none true false def class "
            "args kwargs str int list dict value key get set not from import".split())


def _tokens(*texts) -> set:
    out = set()
    for t in texts:
        out |= {w.lower() for w in _TOK.findall(t or "") if w.lower() not in _STOP}
    return out


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def candidates(arts, *, k: int = 18, sim_threshold: float = 0.34) -> list:
    revs = [a for a in arts if a.kind in ("function", "method", "class") and a.body.strip()]
    pairs: dict[tuple, tuple] = {}

    # 1) same-name across different qualnames → strong suspects
    byname: dict[str, list] = defaultdict(list)
    for a in revs:
        byname[a.name].append(a)
    for group in byname.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                if group[i].qualname != group[j].qualname:
                    key = tuple(sorted((group[i].id, group[j].id)))
                    pairs[key] = ("same_name", 0.9)

    # 2) lexical similarity via inverted index (no O(n²))
    toks = {a.id: _tokens(a.name, a.docstring, a.signature) for a in revs}
    byid = {a.id: a for a in revs}
    inv: dict[str, list] = defaultdict(list)
    for aid, ts in toks.items():
        for t in ts:
            inv[t].append(aid)
    sims: dict[tuple, float] = {}
    for ids in inv.values():
        if len(ids) > 30:
            continue
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                key = tuple(sorted((ids[i], ids[j])))
                if key in pairs or key in sims:
                    continue
                sims[key] = _jaccard(toks[key[0]], toks[key[1]])
    for key, s in sorted(sims.items(), key=lambda kv: -kv[1]):
        if s >= sim_threshold and len(pairs) < k * 3:
            pairs[key] = ("similar", round(s, 3))

    ranked = sorted(pairs.items(),
                    key=lambda kv: (kv[1][0] != "same_name", -kv[1][1]))
    return [(byid[a], byid[b], reason, score)
            for (a, b), (reason, score) in ranked[:k]
            if a in byid and b in byid]


_SYS = (
    "You decide whether TWO code artifacts CONTRADICT each other: the same "
    "operation implemented inconsistently, conflicting assumptions/invariants, "
    "one's docstring contradicting the other's behavior, or duplicated logic "
    "that has DIVERGED. Return STRICT JSON {\"contradiction\": bool, \"title\": "
    "\"<=12 words\", \"severity\": \"high|medium|low\", \"confidence\": 0.0-1.0, "
    "\"rationale\": \"cite BOTH artifacts concretely\", \"suggestion\": \"fix\"}. "
    "contradiction=false unless there is a REAL, specific conflict — merely "
    "similar, complementary, or both-correct code is NOT a contradiction."
)


def _prompt(a, b, reason) -> str:
    return (f"Flagged because: {reason}\n\n"
            f"Artifact A — {a.kind} `{a.qualname}` ({a.loc})\n"
            f"doc: {a.docstring or '(none)'}\ncode:\n{a.body[:30000]}\n\n"
            f"Artifact B — {b.kind} `{b.qualname}` ({b.loc})\n"
            f"doc: {b.docstring or '(none)'}\ncode:\n{b.body[:30000]}\n\n"
            f"Do A and B contradict each other?")


def crosscheck(arts, *, provider: str = "kimi", k: int = 18,
               threads: int = 4) -> list[Finding]:
    cands = candidates(arts, k=k)

    def work(item):
        a, b, reason, _ = item
        return item, engine.ask(_SYS, _prompt(a, b, reason), provider=provider,
                                max_tokens=1200)

    out: list[Finding] = []
    with ThreadPoolExecutor(max_workers=max(1, threads)) as ex:
        for (a, b, reason, _), d in ex.map(work, cands):
            if d and d.get("contradiction") and d.get("title"):
                out.append(Finding(
                    "cross", str(d["title"]).strip(), d.get("severity", "medium"),
                    float(d.get("confidence", 0.5) or 0.5), d.get("rationale", ""),
                    d.get("suggestion", ""), locations=[a.loc, b.loc],
                    artifacts=[a.id, b.id]))
    return out
