"""Internal contradiction review — audit each artifact against ITSELF.

For every function/method/class/module we show the model the stated intent (name,
signature, docstring) and the implementation (body, comments included) and ask
where they disagree: docstring claims vs. actual behavior, a name that lies, a
comment contradicted by the code below it, conflicting branches, asserted
invariants the code can violate. Chunked so large bodies are reviewed whole.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import engine, chunk
from .findings import Finding

REVIEWABLE = {"function", "method", "class", "module"}

_SYS = (
    "You audit ONE code artifact for INTERNAL contradictions — places where the "
    "stated intent disagrees with the implementation, or the code contradicts "
    "itself. Examples: the docstring/comment claims X but the code does Y; the "
    "name implies one thing, the body does another; a stated precondition/"
    "invariant the code can violate; two branches that can't both be right; a "
    "default documented one way but set another. Return STRICT JSON "
    "{\"contradictions\": [{\"title\": \"<=12 words\", \"severity\": "
    "\"high|medium|low\", \"confidence\": 0.0-1.0, \"rationale\": \"cite BOTH "
    "the stated intent AND the contradicting code\", \"suggestion\": \"concrete "
    "fix\"}]}. Report ONLY real, specific contradictions — empty list if none. "
    "Do NOT report style, naming taste, or missing tests."
)


def _prompt(art, chunk_text: str) -> str:
    return (f"{art.kind} `{art.qualname}`  ({art.loc})\n"
            f"signature: {art.signature}\n"
            f"docstring: {art.docstring or '(none)'}\n\n"
            f"code:\n{chunk_text}")


def review_artifact(art, *, provider: str = "kimi") -> list[Finding]:
    out: list[Finding] = []
    for ck in chunk.chunks_for(art):
        d = engine.ask(_SYS, _prompt(art, ck), provider=provider, max_tokens=1400)
        for c in (d or {}).get("contradictions", []):
            title = str(c.get("title", "")).strip()
            if not title:
                continue
            out.append(Finding(
                "internal", title, c.get("severity", "medium"),
                float(c.get("confidence", 0.5) or 0.5),
                c.get("rationale", ""), c.get("suggestion", ""),
                locations=[art.loc], artifacts=[art.id]))
    return out


def review_all(artifacts, *, provider: str = "kimi", limit: int = 200,
               threads: int = 4) -> list[Finding]:
    targets = [a for a in artifacts if a.kind in REVIEWABLE and a.body.strip()][:limit]
    out: list[Finding] = []
    with ThreadPoolExecutor(max_workers=max(1, threads)) as ex:
        for res in ex.map(lambda a: review_artifact(a, provider=provider), targets):
            out += res
    return out
